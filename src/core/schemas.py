"""Базовые Pydantic-схемы для API и CRUD."""

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ResponseSchema(BaseModel, Generic[T]):
    """Универсальный ответ API с одним объектом в data.

    Attributes:
        message: Текстовое сообщение.
        data: Тело ответа или None.
        status_code: HTTP-код ответа.
    """

    message: str
    data: T | None = None
    status_code: int


class ResponseListSchema(BaseModel, Generic[T]):
    """Универсальный ответ API со списком в data.

    Attributes:
        message: Текстовое сообщение.
        data: Список объектов.
        status_code: HTTP-код ответа.
    """

    message: str
    data: list[T]
    status_code: int


class BaseReadSchema(BaseModel):
    """Базовая схема для чтения сущности из БД.

    Attributes:
        id: Идентификатор (в наследниках переопределяется на uuid.UUID).
        created_at: Время создания.
        updated_at: Время обновления.
    """

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BaseCreateSchema(BaseModel):
    """Базовая схема для создания сущности (без полей по умолчанию)."""

    pass


class BaseUpdateSchema(BaseModel):
    """Базовая схема для частичного обновления (все поля опциональны в наследниках)."""

    pass
