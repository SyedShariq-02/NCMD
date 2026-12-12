"""Authentication and user API schemas."""

from __future__ import annotations

from pydantic import BaseModel


class LoginPayload(BaseModel):
    email: str
    password: str


class RegisterPayload(BaseModel):
    email: str
    name: str
    password: str


class UserSummary(BaseModel):
    id: int
    email: str
    name: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict[str, object]
