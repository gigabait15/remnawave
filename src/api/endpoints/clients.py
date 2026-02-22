"""Эндпоинты API для клиентов: CRUD, блок/разблок, продление, конфиг подписки, ротация."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.clients.crud import client_crud
from src.app.clients.schemas import ClientReadSchema
from src.app.clients.service import client_service
from src.core.database.session import get_session
from src.core.enums import ClientStatus
from src.core.schemas import ResponseListSchema, ResponseSchema
from src.core.settings.logging import logger_decorator
from src.remnawave.client import RemnaClient, get_remna_client
from src.remnawave.schemas import RemnaUserCreateSchema, RemnaUserReadSchema

router = APIRouter(prefix="/clients", tags=["clients"])
session = Annotated[AsyncSession, Depends(get_session)]
remna_service = Annotated[RemnaClient, Depends(get_remna_client)]


@logger_decorator
@router.post("/", response_model=ResponseSchema[ClientReadSchema])
async def create_client(
    client_service: client_service,
    remna_data_create: RemnaUserCreateSchema,
) -> ResponseSchema[ClientReadSchema] | JSONResponse:
    """Создаёт клиента: пользователь в RemnaWave + запись в БД. При ошибке — 500 и message."""
    data = await client_service.create_client(remna_data_create)
    if data is None:
        body = ResponseSchema(
            message="Error creating client",
            data=None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=body.model_dump(mode="json"),
        )
    body = ResponseSchema(
        message="Client created successfully",
        data=data,
        status_code=status.HTTP_201_CREATED,
    )
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content=body.model_dump(mode="json"),
    )


@logger_decorator
@router.get("/", response_model=ResponseListSchema[ClientReadSchema])
async def get_clients(session: session) -> ResponseListSchema[ClientReadSchema]:
    """Возвращает список всех клиентов из БД. При ошибке — 500, data=[]."""
    try:
        data = await client_crud.get_list(session)
        return ResponseListSchema(
            message="Clients fetched successfully",
            data=[ClientReadSchema.model_validate(item) for item in data],
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseListSchema(
            message="Error fetching clients",
            data=[],
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.get("/{client_id}", response_model=ResponseSchema[RemnaUserReadSchema])
async def get_client(
    client_id: uuid.UUID, client_service: client_service
) -> ResponseSchema[RemnaUserReadSchema]:
    """Возвращает данные пользователя из RemnaWave по client_id. При ошибке — 500, data=None."""
    try:
        data = await client_service.get_client(client_id)
        return ResponseSchema(
            message="Client fetched successfully",
            data=RemnaUserReadSchema.model_validate(data),
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error fetching client",
            data=None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.delete("/{client_id}", response_model=ResponseSchema[bool])
async def delete_client(
    client_id: uuid.UUID, client_service: client_service
) -> ResponseSchema[bool]:
    """Удаляет клиента в RemnaWave и в БД. При ошибке — 500, data=False."""
    try:
        data = await client_service.delete_client(client_id)
        return ResponseSchema(
            message="Client deleted successfully",
            data=data,
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error deleting client",
            data=False,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.post("/{client_id}/extend", response_model=ResponseSchema[ClientReadSchema])
async def extend_client(
    client_id: uuid.UUID, days: int, client_service: client_service
) -> ResponseSchema[ClientReadSchema]:
    """Продлевает подписку на days дней и переводит в ACTIVE. При ошибке — 500, data=None."""
    try:
        data = await client_service.update_client(client_id, ClientStatus.ACTIVE, days)
        return ResponseSchema(
            message="Client updated successfully",
            data=data,
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error updating client",
            data=None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.post("/{client_id}/block", response_model=ResponseSchema[bool])
async def block_client(
    client_id: uuid.UUID, client_service: client_service
) -> ResponseSchema[bool]:
    """Блокирует клиента в RemnaWave (disable). При ошибке — 500, data=None."""
    try:
        await client_service.change_status_client(client_id, False)
        return ResponseSchema(
            message="Client blocked successfully",
            data=None,
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error blocking client",
            data=None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.post("/{client_id}/unblock", response_model=ResponseSchema[bool])
async def unblock_client(
    client_id: uuid.UUID, client_service: client_service
) -> ResponseSchema[bool]:
    """Разблокирует клиента в RemnaWave (enable). При ошибке — 500, data=None."""
    try:
        await client_service.change_status_client(client_id, True)
        return ResponseSchema(
            message="Client unblocked successfully",
            data=None,
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error unblocking client",
            data=None,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.get("/{client_id}/config", response_model=ResponseSchema[str])
async def get_client_config(
    client_id: uuid.UUID, client_service: client_service
) -> ResponseSchema[str]:
    """Возвращает URL страницы подписки (subscriptionUrl) из RemnaWave. При ошибке — 500, data=\"\"."""
    try:
        config = await client_service.get_subscription_page_config(client_id)
        return ResponseSchema(
            message="Client config fetched successfully",
            data=config,
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error fetching client config",
            data="",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@logger_decorator
@router.post("/{client_id}/config/rotate", response_model=ResponseSchema[str])
async def rotate_client_config(
    client_id: uuid.UUID, client_service: client_service
) -> ResponseSchema[str]:
    """Отзывает подписку и возвращает новый subscriptionUrl. При ошибке — 500, data=\"\"."""
    try:
        config = await client_service.rotate_subscription(client_id)
        return ResponseSchema(
            message="Client config rotated successfully",
            data=config,
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseSchema(
            message="Error rotating client config",
            data="",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
