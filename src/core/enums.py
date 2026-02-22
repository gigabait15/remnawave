"""Перечисления статусов и результатов операций."""

from enum import Enum


class ClientStatus(Enum):
    """Статус клиента в системе и в RemnaWave."""

    ACTIVE = "ACTIVE"
    LIMITED = "LIMITED"
    EXPIRED = "EXPIRED"
    DISABLED = "DISABLED"


class OperationAction(Enum):
    """Результат выполнения операции (успех или ошибка)."""

    SUCCESS = "success"
    FAILED = "failed"
