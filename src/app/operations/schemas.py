"""Pydantic-схемы для операций: чтение, создание, обновление."""

import uuid
from datetime import datetime
from typing import Optional

from src.core.enums import OperationAction
from src.core.schemas import BaseCreateSchema, BaseReadSchema, BaseUpdateSchema


class OperationReadSchema(BaseReadSchema):
    """Схема ответа при чтении операции (client_id, action, payload, result, error_message)."""

    client_id: uuid.UUID
    action: OperationAction
    payload: dict
    result: OperationAction
    error_message: Optional[str] = None
    created_at: datetime


class OperationCreateSchema(BaseCreateSchema):
    """Схема для записи новой операции (логирование действия над клиентом)."""

    client_id: uuid.UUID
    action: str
    result: OperationAction
    payload: dict
    error_message: Optional[str] = None


class OperationUpdateSchema(BaseUpdateSchema):
    """Схема для частичного обновления операции (редко используется)."""

    payload: Optional[dict] = None
    result: Optional[OperationAction] = None
    error_message: Optional[str] = None
