"""Базовый CRUD для моделей с UUID: get, get_list, create, update, delete, execute, create_multi."""

import uuid
from typing import Any, Generic, Optional, Sequence, Type, TypeVar

from sqlalchemy import insert, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.models import BaseModel
from src.core.schemas import BaseCreateSchema, BaseUpdateSchema

T = TypeVar("T", bound=BaseModel)
C = TypeVar("C", bound=BaseCreateSchema)
U = TypeVar("U", bound=BaseUpdateSchema)


class CRUDBase(Generic[T, C, U]):
    """Универсальный CRUD для модели с id: UUID и опциональными create/update-схемами."""

    def __init__(self, model: Type[T]) -> None:
        """Инициализирует CRUD для указанной модели.

        Args:
            model: Класс модели SQLAlchemy (наследник BaseModel).
        """
        self.model = model

    async def get(self, session: AsyncSession, id: uuid.UUID) -> Optional[T]:
        """Возвращает одну запись по id или None.

        Args:
            session: Асинхронная сессия БД.
            id: UUID сущности.

        Returns:
            Экземпляр модели или None.
        """
        query = select(self.model).where(self.model.id == id)
        result = await session.execute(query)
        return result.scalar_one_or_none()

    async def get_list(self, session: AsyncSession) -> Sequence[T]:
        """Возвращает все записи модели.

        Args:
            session: Асинхронная сессия БД.

        Returns:
            Список экземпляров модели.
        """
        query = select(self.model)
        result = await session.execute(query)
        return result.scalars().all()

    async def create(self, session: AsyncSession, obj: C) -> T:
        """Создаёт запись, коммитит и возвращает созданный объект.

        Args:
            session: Асинхронная сессия БД.
            obj: Схема создания (Pydantic).

        Returns:
            Созданная модель с заполненными id, created_at, updated_at.
        """
        obj_db = self.model(**obj.model_dump(exclude_none=True))
        session.add(obj_db)
        await session.commit()
        await session.refresh(obj_db)
        return obj_db

    async def update(
        self,
        session: AsyncSession,
        id: uuid.UUID,
        obj: U,
    ) -> Optional[T]:
        """Частично обновляет запись по id (только переданные поля).

        Args:
            session: Асинхронная сессия БД.
            id: UUID сущности.
            obj: Схема обновления (поля с None игнорируются).

        Returns:
            Обновлённая модель или None, если запись не найдена.
        """
        query = select(self.model).where(self.model.id == id)
        result = await session.execute(query)
        obj_db = result.scalar_one_or_none()
        if obj_db is None:
            return None

        for field, value in obj.model_dump(exclude_none=True).items():
            setattr(obj_db, field, value)

        await session.commit()
        await session.refresh(obj_db)
        return obj_db

    async def delete(self, session: AsyncSession, id: uuid.UUID) -> Optional[T]:
        """Удаляет запись по id.

        Args:
            session: Асинхронная сессия БД.
            id: UUID сущности.

        Returns:
            Удалённая модель до удаления или None, если не найдена.
        """
        query = select(self.model).where(self.model.id == id)
        result = await session.execute(query)
        obj = result.scalar_one_or_none()
        if obj is None:
            return None

        await session.delete(obj)
        await session.commit()
        return obj

    async def execute(
        self,
        db: AsyncSession,
        sql: str,
        params: Optional[dict[str, Any]] = None,
    ) -> Sequence[Any]:
        """Выполняет сырой SQL; для INSERT/UPDATE/DELETE делает commit.

        Args:
            db: Асинхронная сессия БД.
            sql: SQL-запрос.
            params: Параметры запроса (опционально).

        Returns:
            Список строк результата (result.all()).
        """
        result = await db.execute(text(sql), params or {})
        if sql.strip().upper().split()[0] in ("INSERT", "UPDATE", "DELETE"):
            await db.commit()
        return result.scalars().all()

    async def create_multi(
        self,
        db: AsyncSession,
        *,
        objs_in: Sequence[C],
    ) -> bool:
        """Массовое создание записей из списка схем.

        Args:
            db: Асинхронная сессия БД.
            objs_in: Список схем создания.

        Returns:
            True, если список не пустой и вставка выполнена; False при пустом списке.
        """
        if not objs_in:
            return False

        objs_data = [o.model_dump(exclude_none=True) for o in objs_in]
        query = insert(self.model).values(objs_data)
        await db.execute(query)
        await db.commit()
        return True
