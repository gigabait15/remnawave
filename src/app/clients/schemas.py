"""Pydantic-схемы для клиентов: чтение, создание, обновление."""

import uuid
from datetime import datetime
from typing import Optional

from src.core.enums import ClientStatus
from src.core.schemas import BaseCreateSchema, BaseReadSchema, BaseUpdateSchema


class ClientReadSchema(BaseReadSchema):
    """Схема ответа при чтении клиента (включая id, remna_user_id, статус, даты)."""

    id: uuid.UUID
    remna_user_id: uuid.UUID
    status: ClientStatus
    expires_at: datetime
    created_at: datetime
    updated_at: datetime


class ClientCreateSchema(BaseCreateSchema):
    """Схема для создания клиента (после ответа RemnaWave)."""

    remna_user_id: uuid.UUID
    status: ClientStatus
    expires_at: datetime


class ClientUpdateSchema(BaseUpdateSchema):
    """Схема для частичного обновления клиента (срок действия, статус)."""

    expires_at: Optional[datetime] = None
    status: Optional[ClientStatus] = None
