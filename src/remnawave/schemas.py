"""Схемы для API RemnaWave: трафик, создание пользователя, полное чтение пользователя."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class RemnaUserTrafficSchema(BaseModel):
    """Трафик пользователя (used, lifetime, даты подключения)."""

    model_config = ConfigDict(extra="ignore", alias_generator=to_camel)

    used_traffic_bytes: int = 0
    lifetime_used_traffic_bytes: int = 0
    online_at: Optional[datetime] = None
    last_connected_node_uuid: Optional[str] = None
    first_connected_at: Optional[datetime] = None


class RemnaUserCreateSchema(BaseModel):
    """Тело запроса на создание пользователя в RemnaWave (username + срок в днях)."""

    username: str
    days: int


class RemnaUserReadSchema(BaseModel):
    """Полные данные пользователя из RemnaWave (uuid, статус, подписка, трафик и т.д.)."""

    model_config = ConfigDict(extra="ignore", alias_generator=to_camel)

    uuid: str
    id: int
    short_uuid: str
    username: str
    status: str
    traffic_limit_bytes: int
    traffic_limit_strategy: str
    expire_at: datetime
    telegram_id: Optional[str] = None
    email: Optional[str] = None
    description: Optional[str] = None
    tag: Optional[str] = None
    hwid_device_limit: Optional[int] = None
    external_squad_uuid: Optional[str] = None
    trojan_password: str
    vless_uuid: str
    ss_password: str
    last_triggered_threshold: int = 0
    sub_revoked_at: Optional[datetime] = None
    sub_last_user_agent: Optional[str] = None
    sub_last_opened_at: Optional[datetime] = None
    last_traffic_reset_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    subscription_url: str
    active_internal_squads: list[Any] = []
    user_traffic: RemnaUserTrafficSchema
