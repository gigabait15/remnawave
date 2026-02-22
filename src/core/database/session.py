"""Асинхронная сессия БД: пул подключений и FastAPI-зависимость get_session."""

from typing import AsyncGenerator, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.core.settings.config import settings
from src.core.settings.logging import db_logger


class DataBaseSession:
    """Менеджер асинхронного пула подключений к PostgreSQL.

    Attributes:
        engine: AsyncEngine с пулом (pool_size=10, max_overflow=20).
        session: Фабрика async_sessionmaker для получения сессий.
    """

    def __init__(self) -> None:
        self.engine: Optional[AsyncEngine] = create_async_engine(
            settings.DB_URL,
            echo=settings.DB_ECHO,
            pool_size=10,
            max_overflow=20,
            pool_timeout=30,
            pool_pre_ping=True,
        )
        self.session: Optional[async_sessionmaker[AsyncSession]] = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def ping(self) -> bool:
        """Проверяет доступность БД (SELECT 1).

        Returns:
            True при успешном выполнении.

        Raises:
            Exception: При ошибке подключения или выполнения запроса.
        """
        async with self.engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_logger.info("ping ok")
        return True

    async def disconnect(self) -> bool:
        """Закрывает пул подключений (dispose engine).

        Returns:
            True после успешного закрытия.
        """
        await self.engine.dispose()
        db_logger.info("disconnect ok")
        return True


db_session = DataBaseSession()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI Depends: выдаёт сессию с автоматическим rollback при ошибке и close в finally.

    Yields:
        AsyncSession: Текущая сессия для запроса.

    Raises:
        Exception: Пробрасывает исключение после rollback и логирования.
    """
    async with db_session.session() as session:
        try:
            yield session
        except Exception as e:
            db_logger.error(f"Error getting session: {e}")
            await session.rollback()
            raise e
        finally:
            await session.close()
