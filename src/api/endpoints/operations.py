"""Эндпоинт для получения списка операций по client_id."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.operations.crud import operation_crud
from src.app.operations.schemas import OperationReadSchema
from src.core.database.session import get_session
from src.core.schemas import ResponseListSchema

router = APIRouter(prefix="/operations", tags=["operations"])
session = Annotated[AsyncSession, Depends(get_session)]


@router.get(
    "client_id={client_id}", response_model=ResponseListSchema[OperationReadSchema]
)
async def get_operations(
    client_id: uuid.UUID, session: session
) -> ResponseListSchema[OperationReadSchema]:
    """Возвращает все операции по указанному client_id. При ошибке — 500, data=[]."""
    try:
        data = await operation_crud.get_all_operations_for_client(session, client_id)
        return ResponseListSchema(
            message="Operations fetched successfully",
            data=[OperationReadSchema.model_validate(item) for item in data],
            status_code=status.HTTP_200_OK,
        )
    except Exception:
        return ResponseListSchema(
            message="Error fetching operations",
            data=[],
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
