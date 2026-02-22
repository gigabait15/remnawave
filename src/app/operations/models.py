"""Модель операции: действие над клиентом, payload, результат (success/failed), error_message."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.models import Base, BaseModel
from src.core.enums import OperationAction

if TYPE_CHECKING:
    from src.app.clients.models import Client


class OperationBase:
    """Поля операции: client_id, action, payload, result, error_message."""

    client_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clients.id"), nullable=False
    )
    action: Mapped[str] = mapped_column(String, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    result: Mapped[OperationAction] = mapped_column(
        Enum(OperationAction), nullable=False
    )
    error_message: Mapped[str] = mapped_column(String, nullable=True)


class Operation(Base, BaseModel, OperationBase):
    """Запись о действии над клиентом (create_client, delete_client, disable_client и т.д.)."""

    __tablename__ = "operations"

    client: Mapped["Client"] = relationship(back_populates="operations")
