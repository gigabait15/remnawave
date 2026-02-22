"""Логирование: loguru, разделение app/db, декоратор для логирования вызовов."""

import asyncio
import functools
import sys
from typing import Any, Callable, TypeVar

from loguru import logger

_LOG_FORMAT = "[{level}]: {time:YYYY-MM-DD HH:mm:ss} - {message}"

logger.remove()
logger.add(
    "logs/app.log",
    rotation="10 MB",
    level="ERROR",
    compression="zip",
    format=_LOG_FORMAT,
    filter=lambda record: record["extra"].get("db") is not True,
)
logger.add(
    "logs/db.log",
    rotation="10 MB",
    level="DEBUG",
    compression="zip",
    format=_LOG_FORMAT,
    filter=lambda record: record["extra"].get("db") is True,
)
logger.add(
    sys.stdout,
    level="INFO",
    format=_LOG_FORMAT,
    filter=lambda record: (
        record["level"].name == "INFO" and record["extra"].get("db") is not True
    ),
)

db_logger = logger.bind(db=True)

F = TypeVar("F", bound=Callable[..., Any])


def logger_decorator(func: F) -> F:
    """Логирует вызов функции, результат и исключения (sync/async).

    Args:
        func: Декорируемая функция (корутина или обычная).

    Returns:
        Обёртка с тем же типом, что и func.

    Raises:
        Exception: Пробрасывает исключение после логирования.

    Example:
        >>> @logger_decorator
        ... async def create_user(name: str): ...
    """
    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                result = await func(*args, **kwargs)
                logger.info(str(result))
                return result
            except Exception as e:
                logger.error(str(e))
                raise

        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(func)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            result = func(*args, **kwargs)
            logger.info(str(result))
            return result
        except Exception as e:
            logger.error(str(e))
            raise

    return sync_wrapper  # type: ignore[return-value]
