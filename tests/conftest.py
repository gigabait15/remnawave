"""Фикстуры pytest: моки сессии и RemnaClient, примеры client_id и Client."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.clients.models import Client
from src.core.enums import ClientStatus


@pytest.fixture
def mock_session() -> AsyncMock:
    """Мок AsyncSession для тестов сервиса."""
    return AsyncMock(spec=AsyncSession)


@pytest.fixture
def mock_remna_client() -> AsyncMock:
    """Мок RemnaClient для тестов сервиса."""
    return AsyncMock()


@pytest.fixture
def sample_client_id() -> uuid.UUID:
    """Пример UUID клиента."""
    return uuid.uuid4()


@pytest.fixture
def sample_remna_user_id() -> uuid.UUID:
    """Пример UUID пользователя в RemnaWave."""
    return uuid.uuid4()


@pytest.fixture
def sample_client(
    sample_client_id: uuid.UUID, sample_remna_user_id: uuid.UUID
) -> Client:
    """Пример модели Client (ACTIVE, текущие даты)."""
    return Client(
        id=sample_client_id,
        remna_user_id=sample_remna_user_id,
        status=ClientStatus.ACTIVE,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None),
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
        updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
