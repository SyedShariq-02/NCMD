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
    is_admin: bool = Field(default=False)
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


class RefreshToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    token_hash: str = Field(index=True, unique=True)
    revoked: bool = Field(default=False)
    expires_at: datetime
    created_at: datetime = Field(default_factory=_utc_now)


class RevokedAccessToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    jti: str = Field(index=True, unique=True)
    expires_at: datetime
    revoked_at: datetime = Field(default_factory=_utc_now)
