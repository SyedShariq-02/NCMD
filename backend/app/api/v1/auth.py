"""Authentication and current-user endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Body, HTTPException, status

from app.api.deps import AccessTokenDep, CurrentUser, SessionDep
from app.schemas.auth import (
    LoginPayload,
    LogoutPayload,
    RefreshPayload,
    RegisterPayload,
    TokenResponse,
)
from app.services import auth_service

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterPayload, session: SessionDep) -> dict[str, object]:
    user = auth_service.register_user(session, payload)
    return auth_service.issue_session_tokens(session, user)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginPayload, session: SessionDep) -> dict[str, object]:
    user = auth_service.authenticate_user(session, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return auth_service.issue_session_tokens(session, user)


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshPayload, session: SessionDep) -> dict[str, object]:
    return auth_service.refresh_session_tokens(session, payload.refresh_token)


@router.post("/auth/logout")
def logout(
    current_user: CurrentUser,
    access_token: AccessTokenDep,
    session: SessionDep,
    payload: Optional[LogoutPayload] = Body(default=None),
) -> dict[str, str]:
    auth_service.revoke_session(
        session=session,
        user=current_user,
        access_token=access_token,
        raw_refresh_token=payload.refresh_token if payload else None,
    )
    return {"status": "logged_out"}


@router.get("/users/me")
def current_user_profile(current_user: CurrentUser) -> dict[str, object]:
    return {
        "id": current_user.id,
        "email": current_user.email,
        "name": current_user.name,
        "auth_provider": current_user.auth_provider,
        "is_verified": current_user.is_verified,
    }
