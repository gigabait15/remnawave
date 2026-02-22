"""Точка входа: FastAPI-приложение, CORS, lifespan (ping БД, фоновая блокировка по expires_at)."""

import asyncio

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.router import router
from src.app.clients.service import ClientService
from src.core.database.session import db_session
from src.remnawave.client import get_remna_client


async def lifespan(app: FastAPI) -> None:
    """При старте: проверка БД (ping), запуск фоновой задачи блокировки по expires_at. При остановке: отключение пула БД."""
    await db_session.ping()
    asyncio.create_task(task_block_users())
    yield
    await db_session.disconnect()


app = FastAPI(
    title="Remna Back",
    description="API for Remna Back",
    version="0.1.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


async def task_block_users() -> None:
    """Один раз блокирует клиентов с истёкшим expires_at (disable в RemnaWave), затем пауза 60 сек."""
    async with db_session.session() as session:
        remna_client = get_remna_client()
        client_service = ClientService(session, remna_client)
        await client_service.task_block_users_for_expires_at()
    await asyncio.sleep(60)


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
