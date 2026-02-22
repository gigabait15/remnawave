"""CRUD для операций + выборка по client_id."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.operations.models import Operation
from src.app.operations.schemas import OperationCreateSchema, OperationUpdateSchema
from src.core.database.crud import CRUDBase


class OperationCrud(CRUDBase[Operation, OperationCreateSchema, OperationUpdateSchema]):
    """CRUD операций с методом выборки всех операций по client_id."""

    async def get_all_operations_for_client(
        self,
        session: AsyncSession,
        client_id: uuid.UUID,
    ) -> list[Operation]:
        """Возвращает все операции для указанного клиента.

        Args:
            session: Асинхронная сессия БД.
            client_id: UUID клиента.

        Returns:
            Список операций (обычно в порядке создания).
        """
        query = select(Operation).where(Operation.client_id == client_id)
        result = await session.execute(query)
        return result.scalars().all()


operation_crud = OperationCrud(Operation)
