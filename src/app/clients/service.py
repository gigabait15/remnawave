"""Сервис клиентов: создание/удаление/обновление через RemnaWave API и локальная БД + операции."""

import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.clients.crud import client_crud
from src.app.clients.schemas import (
    ClientCreateSchema,
    ClientReadSchema,
    ClientUpdateSchema,
)
from src.app.operations.crud import operation_crud
from src.app.operations.schemas import OperationCreateSchema
from src.core.database.session import get_session
from src.core.enums import ClientStatus, OperationAction
from src.core.settings.logging import logger, logger_decorator
from src.remnawave.client import RemnaClient, get_remna_client
from src.remnawave.schemas import RemnaUserCreateSchema, RemnaUserReadSchema


def iso_to_naive_utc(value: str | None) -> datetime:
    """Парсит ISO-дату из API в наивный UTC для TIMESTAMP WITHOUT TIME ZONE.

    Args:
        value: Строка даты в ISO (например с Z или +00:00) или None.

    Returns:
        datetime без tzinfo в UTC; при value is None — текущее время UTC.

    Example:
        >>> iso_to_naive_utc("2025-02-22T12:00:00Z")
        datetime(2025, 2, 22, 12, 0, 0)
    """
    if not value:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    return dt.replace(tzinfo=None)


class ClientService:
    """Оркестрация операций с клиентами: RemnaWave API + локальный CRUD + запись операций."""

    def __init__(self, session: AsyncSession, remna_service: RemnaClient) -> None:
        """Инициализирует сервис сессией БД и клиентом RemnaWave.

        Args:
            session: Асинхронная сессия SQLAlchemy.
            remna_service: Клиент API RemnaWave (создание/удаление/обновление пользователей).
        """
        self.session = session
        self.remna_service = remna_service
        self.crud = client_crud
        self.operation_crud = operation_crud

    @logger_decorator
    async def create_client(
        self, remna_data_create: RemnaUserCreateSchema
    ) -> Optional[ClientReadSchema]:
        """Создаёт пользователя в RemnaWave и локальную запись клиента; пишет операцию create_client.

        Args:
            remna_data_create: username и days для создания в RemnaWave.

        Returns:
            ClientReadSchema созданного клиента при status_code 200/201; иначе None.
        """
        try:
            remna_user, status_code = await self.remna_service.create_user(
                remna_data_create.username, remna_data_create.days
            )
            data = remna_user.get("response")
            if data is None:
                return None
            if status_code in (200, 201):
                client_data = ClientCreateSchema(
                    remna_user_id=data.get("uuid"),
                    status=data.get("status"),
                    expires_at=iso_to_naive_utc(data.get("expireAt")),
                )
                created_client = await self.crud.create(self.session, client_data)
                await self.operation_crud.create(
                    self.session,
                    OperationCreateSchema(
                        client_id=created_client.id,
                        action="create_client",
                        payload=client_data.model_dump(mode="json"),
                        result=OperationAction.SUCCESS,
                        error_message="",
                    ),
                )
                return ClientReadSchema.model_validate(created_client)
            return None

        except Exception as e:
            logger.exception("create_client failed: {!r}", e)
            return None

    @logger_decorator
    async def delete_client(self, client_id: uuid.UUID) -> bool:
        """Удаляет клиента в RemnaWave и локально; пишет операцию delete_client.

        Args:
            client_id: UUID клиента в нашей БД.

        Returns:
            True, если удаление в API прошло с кодом 200; False при отсутствии клиента или ошибке.
        """
        try:
            client = await self.crud.delete(self.session, client_id)
            if client is None:
                return False
            remna_user_id = client.remna_user_id
            data, status_code = await self.remna_service.delete_user(remna_user_id)
            await self.operation_crud.create(
                self.session,
                OperationCreateSchema(
                    client_id=client_id,
                    action="delete_client",
                    payload=ClientReadSchema.model_validate(client).model_dump(
                        mode="json"
                    ),
                    result=OperationAction.SUCCESS if status_code == 200 else OperationAction.FAILED,
                    error_message="" if status_code == 200 else (data.get("error") or str(data)),
                    created_at=datetime.now(),
                ),
            )
            return status_code == 200
        except Exception:
            return False

    @logger_decorator
    async def get_client(
        self, client_id: uuid.UUID
    ) -> Optional[RemnaUserReadSchema]:
        """Возвращает данные пользователя из RemnaWave по локальному client_id.

        Args:
            client_id: UUID клиента в нашей БД.

        Returns:
            Схема RemnaUserReadSchema из ответа API или None при ошибке/отсутствии клиента.
        """
        try:
            client = await self.crud.get(self.session, client_id)
            if client is None:
                return None
            remna_user, _ = await self.remna_service.get_user(client.remna_user_id)
            return RemnaUserReadSchema.model_validate(remna_user.get("response"))
        except Exception:
            return None

    @logger_decorator
    async def update_client(
        self, client_id: uuid.UUID, status: ClientStatus, days: int = 7
    ) -> Optional[ClientReadSchema]:
        """Обновляет пользователя в RemnaWave (статус, срок) и локальную запись клиента.

        Args:
            client_id: UUID клиента в нашей БД.
            status: Новый статус (например ACTIVE).
            days: На сколько дней продлить подписку от текущего момента (по умолчанию 7).

        Returns:
            ClientReadSchema обновлённого клиента при status_code 200; иначе None.
        """
        try:
            client = await self.crud.get(self.session, client_id)
            if client is None:
                return None
            remna_user, status_code = await self.remna_service.update_user(
                client.remna_user_id, status.value, days
            )
            data = remna_user.get("response")
            if status_code == 200:
                await self.operation_crud.create(
                    self.session,
                    OperationCreateSchema(
                        client_id=client_id,
                        action="update_client",
                        payload=ClientReadSchema.model_validate(client).model_dump(
                            mode="json"
                        ),
                        result=OperationAction.SUCCESS,
                        error_message="",
                        created_at=datetime.now(),
                    ),
                )
                return ClientReadSchema.model_validate(
                    await self.crud.update(
                        self.session,
                        client_id,
                        ClientUpdateSchema(
                            status=data.get("status"),
                            expires_at=iso_to_naive_utc(data.get("expireAt")),
                        ),
                    )
                )
            else:
                await self.operation_crud.create(
                    self.session,
                    OperationCreateSchema(
                        client_id=client_id,
                        action="update_client",
                        payload=ClientReadSchema.model_validate(client).model_dump(
                            mode="json"
                        ),
                        result=OperationAction.FAILED,
                        error_message=data.get("error"),
                        created_at=datetime.now(),
                    ),
                )
                return None
        except Exception:
            return None

    @logger_decorator
    async def change_status_client(
        self, client_id: uuid.UUID, is_active: bool
    ) -> Optional[bool]:
        """Включает или отключает пользователя в RemnaWave и обновляет статус локально.

        Args:
            client_id: UUID клиента в нашей БД.
            is_active: True — enable, False — disable.

        Returns:
            True при успешном вызове API (200); False при ошибке API; None при отсутствии клиента или исключении.
        """
        try:
            client = await self.crud.get(self.session, client_id)
            if client is None:
                return None
            if not is_active:
                data, status_code = await self.remna_service.disable_user(
                    client.remna_user_id
                )
                if status_code == 200:
                    await self.crud.update(
                        self.session,
                        client_id,
                        ClientUpdateSchema(status=ClientStatus.DISABLED),
                    )
                    await self.operation_crud.create(
                        self.session,
                        OperationCreateSchema(
                            client_id=client_id,
                            action="disable_client",
                            payload=ClientReadSchema.model_validate(client).model_dump(
                                mode="json"
                            ),
                            result=OperationAction.SUCCESS,
                            error_message="",
                            created_at=datetime.now(),
                        ),
                    )
                    return True
                else:
                    await self.operation_crud.create(
                        self.session,
                        OperationCreateSchema(
                            client_id=client_id,
                            action="disable_client",
                            payload=ClientReadSchema.model_validate(client).model_dump(
                                mode="json"
                            ),
                            result=OperationAction.FAILED,
                            error_message=data.get("error"),
                            created_at=datetime.now(),
                        ),
                    )
                    return False
            else:
                data, status_code = await self.remna_service.enable_user(
                    client.remna_user_id
                )
                if status_code == 200:
                    await self.crud.update(
                        self.session,
                        client_id,
                        ClientUpdateSchema(status=ClientStatus.ACTIVE),
                    )
                    await self.operation_crud.create(
                        self.session,
                        OperationCreateSchema(
                            client_id=client_id,
                            action="enable_client",
                            payload=ClientReadSchema.model_validate(client).model_dump(
                                mode="json"
                            ),
                            result=OperationAction.SUCCESS,
                            error_message="",
                            created_at=datetime.now(),
                        ),
                    )
                    return True
                else:
                    await self.operation_crud.create(
                        self.session,
                        OperationCreateSchema(
                            client_id=client_id,
                            action="enable_client",
                            payload=ClientReadSchema.model_validate(client).model_dump(
                                mode="json"
                            ),
                            result=OperationAction.FAILED,
                            error_message=data.get("error"),
                            created_at=datetime.now(),
                        ),
                    )
                    return False
        except Exception:
            return None

    @logger_decorator
    async def get_subscription_page_config(self, client_id: uuid.UUID) -> str:
        """Возвращает URL страницы подписки из RemnaWave для клиента.

        Args:
            client_id: UUID клиента в нашей БД.

        Returns:
            subscriptionUrl из ответа API или пустая строка при ошибке.
        """
        try:
            client = await self.crud.get(self.session, client_id)
            if client is None:
                return ""
            remna_user, _ = await self.remna_service.get_user(client.remna_user_id)
            return remna_user.get("response").get("subscriptionUrl")
        except Exception:
            return ""

    @logger_decorator
    async def rotate_subscription(self, client_id: uuid.UUID) -> str:
        """Отзывает текущую подписку в RemnaWave и возвращает новый subscriptionUrl.

        Args:
            client_id: UUID клиента в нашей БД.

        Returns:
            Новый subscriptionUrl при успехе (200); иначе пустая строка.
        """
        try:
            client = await self.crud.get(self.session, client_id)
            if client is None:
                return ""
            data, status_code = await self.remna_service.revoke_subscription(
                client.remna_user_id
            )
            if status_code == 200:
                await self.operation_crud.create(
                    self.session,
                    OperationCreateSchema(
                        client_id=client_id,
                        action="rotate_subscription",
                        payload=ClientReadSchema.model_validate(client).model_dump(
                            mode="json"
                        ),
                        result=OperationAction.SUCCESS,
                        error_message="",
                        created_at=datetime.now(),
                    ),
                )
                return data.get("response").get("subscriptionUrl")
            else:
                await self.operation_crud.create(
                    self.session,
                    OperationCreateSchema(
                        client_id=client_id,
                        action="rotate_subscription",
                        payload=ClientReadSchema.model_validate(client).model_dump(
                            mode="json"
                        ),
                        result=OperationAction.FAILED,
                        error_message=data.get("error"),
                        created_at=datetime.now(),
                    ),
                )
                return ""
        except Exception:
            return ""

    @logger_decorator
    async def task_block_users_for_expires_at(self) -> bool:
        """Находит клиентов с истёкшим expires_at и для каждого вызывает disable (change_status_client False).

        Returns:
            True по завершении без исключения; False при исключении.
        """
        try:
            clients = await self.crud.get_all_user_for_expires_at(self.session)
            for client in clients:
                await self.change_status_client(client.id, False)
            return True
        except Exception:
            return False


async def get_client_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    remna_service: Annotated[RemnaClient, Depends(get_remna_client)],
) -> ClientService:
    """FastAPI Depends: создаёт ClientService с текущей сессией и RemnaClient."""
    return ClientService(session, remna_service)


client_service = Annotated[ClientService, Depends(get_client_service)]
