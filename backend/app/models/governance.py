"""Notification, audit log, and API key governance models."""

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Notification(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    category: str = Field(default="info")
    title: str
    message: str
    is_read: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=_utc_now)


class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    actor_email: str = Field(default="anonymous", index=True)
    action: str
    path: str = Field(index=True)
    status_code: int = Field(default=200)
    client_ip: str = Field(default="")
    created_at: datetime = Field(default_factory=_utc_now)


class ApiKey(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    name: str
    key_prefix: str
    key_hash: str = Field(index=True, unique=True)
    revoked: bool = Field(default=False)
    created_at: datetime = Field(default_factory=_utc_now)
