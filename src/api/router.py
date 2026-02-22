"""Главный роутер API: префикс /api, подключены клиенты и операции."""

from fastapi import APIRouter

from src.api.endpoints.clients import router as clients_router
from src.api.endpoints.operations import router as operations_router

router = APIRouter(prefix="/api")
router.include_router(clients_router)
router.include_router(operations_router)
