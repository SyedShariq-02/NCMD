"""Organization and team membership API schemas."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

OrgRole = Literal["owner", "admin", "member", "viewer"]


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: Optional[str] = Field(default=None, min_length=2, max_length=80)
    plan_type: str = Field(default="free")


class OrganizationMemberInvite(BaseModel):
    email: str
    role: OrgRole = "member"


class OrganizationMemberRoleUpdate(BaseModel):
    role: OrgRole
