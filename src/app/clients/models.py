"""Модели клиентов: связь с RemnaWave по remna_user_id, статус, срок действия."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import UUID, DateTime, Enum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.models import Base, BaseModel
from src.core.enums import ClientStatus

if TYPE_CHECKING:
    from src.app.operations.models import Operation


class ClientBase:
    """Поля клиента: remna_user_id, status, expires_at."""

    remna_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[ClientStatus] = mapped_column(
        Enum(ClientStatus), nullable=False, default=ClientStatus.ACTIVE.value
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Client(Base, BaseModel, ClientBase):
    """Клиент: локальная сущность с привязкой к пользователю RemnaWave (uuid)."""

    __tablename__ = "clients"
    __table_args__ = (UniqueConstraint("remna_user_id", name="uq_remna_user_id"),)
    operations: Mapped[list["Operation"]] = relationship(back_populates="client")
