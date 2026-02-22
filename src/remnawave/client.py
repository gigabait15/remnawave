"""HTTP-клиент к API RemnaWave: пользователи, enable/disable, отзыв подписки."""

import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx

from src.core.settings.config import settings
from src.core.settings.logging import logger_decorator


class RemnaClient:
    """Клиент к внешнему API RemnaWave (Bearer, JSON)."""

    def __init__(self) -> None:
        self.base_url: str = settings.REMNAWAVE_BASE_URL
        self.token: str = settings.REMNAWAVE_TOKEN
        self.headers: dict[str, str] = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.token}",
        }

    @logger_decorator
    async def _request(
        self, method: str, url: str, json: Optional[dict[str, Any]] = None
    ) -> tuple[Any, int]:
        """Выполняет HTTP-запрос к API и возвращает (response.json(), status_code).

        Args:
            method: HTTP-метод (GET, POST, PATCH, DELETE).
            url: Путь относительно base_url (например /users).
            json: Тело запроса (опционально).

        Returns:
            Кортеж (dict/список из response.json(), response.status_code).
        """
        async with httpx.AsyncClient() as client:
            method = method.upper()
            response = await client.request(
                method, self.base_url + url, json=json, headers=self.headers
            )
            return response.json(), response.status_code

    async def create_user(
        self, username: str, days: int = 7
    ) -> tuple[dict[str, Any], int]:
        """Создаёт пользователя в RemnaWave с подпиской на days дней.

        Args:
            username: Имя пользователя.
            days: Срок действия подписки в днях от текущего момента (по умолчанию 7).

        Returns:
            Кортеж (тело ответа JSON, HTTP status code).
        """
        response = await self._request(
            "POST",
            "/users",
            json={
                "username": username,
                "expireAt": (datetime.now() + timedelta(days=days)).isoformat(),
            },
        )
        return response[0], response[1]

    @logger_decorator
    async def delete_user(self, remna_id: str) -> tuple[dict[str, Any], int]:
        """Удаляет пользователя в RemnaWave по uuid.

        Args:
            remna_id: UUID пользователя в RemnaWave.

        Returns:
            Кортеж (тело ответа, HTTP status code).
        """
        response = await self._request("DELETE", f"/users/{remna_id}")
        return response[0], response[1]

    @logger_decorator
    async def get_user(self, remna_id: str) -> tuple[dict[str, Any], int]:
        """Получает данные пользователя из RemnaWave.

        Args:
            remna_id: UUID пользователя в RemnaWave.

        Returns:
            Кортеж (тело ответа с ключом response, HTTP status code).
        """
        response = await self._request("GET", f"/users/{remna_id}")
        return response[0], response[1]

    @logger_decorator
    async def update_user(
        self, remna_id: str, status: str, days: int = 7
    ) -> tuple[dict[str, Any], int]:
        """Обновляет пользователя: статус и срок действия (PATCH /users).

        Args:
            remna_id: UUID пользователя в RemnaWave.
            status: Новый статус (например ACTIVE, DISABLED).
            days: Срок подписки в днях от текущего момента (по умолчанию 7).

        Returns:
            Кортеж (тело ответа, HTTP status code).
        """
        response = await self._request(
            "PATCH",
            "/users",
            json={
                "uuid": str(remna_id),
                "status": status,
                "expireAt": (datetime.now() + timedelta(days=days)).isoformat(),
            },
        )
        return response[0], response[1]

    @logger_decorator
    async def disable_user(self, remna_id: str) -> tuple[dict[str, Any], int]:
        """Блокирует пользователя (POST .../actions/disable).

        Args:
            remna_id: UUID пользователя в RemnaWave.

        Returns:
            Кортеж (тело ответа, HTTP status code).
        """
        response = await self._request("POST", f"/users/{remna_id}/actions/disable")
        return response[0], response[1]

    @logger_decorator
    async def enable_user(self, remna_id: str) -> tuple[dict[str, Any], int]:
        """Разблокирует пользователя (POST .../actions/enable).

        Args:
            remna_id: UUID пользователя в RemnaWave.

        Returns:
            Кортеж (тело ответа, HTTP status code).
        """
        response = await self._request("POST", f"/users/{remna_id}/actions/enable")
        return response[0], response[1]

    @logger_decorator
    async def revoke_subscription(self, remna_id: str) -> tuple[dict[str, Any], int]:
        """Отзывает текущую подписку и выдаёт новую (POST .../actions/revoke).

        Args:
            remna_id: UUID пользователя в RemnaWave.

        Returns:
            Кортеж (тело ответа, в т.ч. response.subscriptionUrl, HTTP status code).
        """
        response = await self._request(
            "POST",
            f"/users/{remna_id}/actions/revoke",
            json={
                "revokeOnlyPasswords": False,
                "shortUuid": str(uuid.uuid4())[:6],
            },
        )
        return response[0], response[1]


remna_client = RemnaClient()


def get_remna_client() -> RemnaClient:
    """Фабрика для FastAPI Depends: возвращает один и тот же инстанс RemnaClient.

    Returns:
        Глобальный экземпляр RemnaClient.
    """
    return remna_client


if __name__ == "__main__":
    import asyncio

    async def main():
        client = get_remna_client()
        user, status_code = await client.create_user(username="test123", days=7)
        print(user)
        print(status_code)

    asyncio.run(main())
