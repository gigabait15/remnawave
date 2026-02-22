"""CRUD для клиентов + выборка по истечённому сроку подписки."""

from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.clients.models import Client
from src.app.clients.schemas import ClientCreateSchema, ClientUpdateSchema
from src.core.database.crud import CRUDBase


class ClientCrud(CRUDBase[Client, ClientCreateSchema, ClientUpdateSchema]):
    """CRUD клиентов с методом выборки по expires_at < now (для фоновой блокировки)."""

    async def get_all_user_for_expires_at(
        self, session: AsyncSession
    ) -> Sequence[Client]:
        """Возвращает клиентов с истёкшим сроком подписки (expires_at < now).

        Args:
            session: Асинхронная сессия БД.

        Returns:
            Список клиентов для последующей блокировки.
        """
        query = select(Client).where(Client.expires_at < datetime.now())
        result = await session.execute(query)
        return result.scalars().all()


client_crud = ClientCrud(Client)
