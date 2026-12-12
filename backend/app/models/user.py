"""User and organization relational models."""

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, nullable=False, unique=True)
    name: str
    hashed_password: str
    auth_provider: str = Field(default="email")
    is_verified: bool = Field(default=True)
    created_at: datetime = Field(default_factory=_utc_now)


class Organization(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    slug: str = Field(index=True, unique=True)
    owner_id: Optional[int] = Field(default=None, foreign_key="user.id")
    plan_type: str = Field(default="free")
    created_at: datetime = Field(default_factory=_utc_now)


class OrganizationMember(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    organization_id: int = Field(foreign_key="organization.id", index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    role: str = Field(default="member")
    created_at: datetime = Field(default_factory=_utc_now)
