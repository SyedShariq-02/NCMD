"""Authentication, session token rotation, and revocation service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException, status
from jose import JWTError
from sqlmodel import Session, select

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    get_password_hash,
    hash_token,
    verify_password,
)
from app.models.user import RefreshToken, RevokedAccessToken, User
from app.schemas.auth import RegisterPayload


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def get_user_by_email(session: Session, email: str) -> Optional[User]:
    return session.exec(select(User).where(User.email == email)).first()


def authenticate_user(session: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(session, email)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def register_user(session: Session, payload: RegisterPayload) -> User:
    if get_user_by_email(session, payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )
    user = User(
        email=payload.email,
        name=payload.name,
        hashed_password=get_password_hash(payload.password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    from app.services.organization_service import ensure_personal_organization

    ensure_personal_organization(session, user)
    return user


def issue_session_tokens(session: Session, user: User) -> dict[str, object]:
    access_token = create_access_token({"sub": user.email})
    raw_refresh = generate_refresh_token()
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    )
    session.add(refresh_record)
    session.commit()

    return {
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "name": user.name},
    }


def refresh_session_tokens(session: Session, raw_refresh_token: str) -> dict[str, object]:
    token_hash = hash_token(raw_refresh_token)
    record = session.exec(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).first()

    if not record or record.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked refresh token",
        )

    if _ensure_utc(record.expires_at) <= datetime.now(timezone.utc):
        record.revoked = True
        session.add(record)
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired",
        )

    user = session.get(User, record.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists",
        )

    # Rotate: revoke the consumed refresh token before issuing a fresh pair.
    record.revoked = True
    session.add(record)
    session.commit()
    return issue_session_tokens(session, user)


def revoke_session(
    session: Session,
    user: User,
    access_token: str,
    raw_refresh_token: Optional[str] = None,
) -> None:
    try:
        payload = decode_access_token(access_token)
        jti = payload.get("jti")
        exp = payload.get("exp")
        if isinstance(jti, str):
            existing = session.exec(
                select(RevokedAccessToken).where(RevokedAccessToken.jti == jti)
            ).first()
            if not existing:
                expires_at = (
                    datetime.fromtimestamp(float(exp), tz=timezone.utc)
                    if exp is not None
                    else datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
                )
                session.add(RevokedAccessToken(jti=jti, expires_at=expires_at))
    except JWTError:
        pass

    if raw_refresh_token:
        record = session.exec(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_token(raw_refresh_token),
                RefreshToken.user_id == user.id,
            )
        ).first()
        if record:
            record.revoked = True
            session.add(record)
    else:
        active_tokens = session.exec(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked == False,  # noqa: E712
            )
        ).all()
        for record in active_tokens:
            record.revoked = True
            session.add(record)

    session.commit()
