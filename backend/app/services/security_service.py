"""API key management and inference credential verification service."""

from __future__ import annotations

import secrets
from typing import Optional

from fastapi import HTTPException
from sqlmodel import Session, select

from app.core.security import hash_token
from app.models.governance import ApiKey
from app.models.user import User


def create_api_key(session: Session, user: User, name: str) -> dict[str, object]:
    raw_key = f"vs_{secrets.token_urlsafe(32)}"
    record = ApiKey(
        user_id=user.id,
        name=name,
        key_prefix=raw_key[:10],
        key_hash=hash_token(raw_key),
    )
    session.add(record)
    session.commit()
    session.refresh(record)
    return {
        "id": record.id,
        "name": record.name,
        "key_prefix": record.key_prefix,
        "api_key": raw_key,
        "created_at": record.created_at.isoformat(),
    }


def list_api_keys(session: Session, user: User) -> list[dict[str, object]]:
    keys = list(session.exec(select(ApiKey).where(ApiKey.user_id == user.id)).all())
    return [
        {
            "id": k.id,
            "name": k.name,
            "key_prefix": k.key_prefix,
            "revoked": k.revoked,
            "created_at": k.created_at.isoformat(),
        }
        for k in keys
    ]


def revoke_api_key(session: Session, user: User, key_id: int) -> dict[str, object]:
    record = session.get(ApiKey, key_id)
    if not record or record.user_id != user.id:
        raise HTTPException(status_code=404, detail="API key not found")
    record.revoked = True
    session.add(record)
    session.commit()
    return {"id": record.id, "revoked": True}


def resolve_user_from_api_key(session: Session, raw_key: str) -> Optional[User]:
    record = session.exec(
        select(ApiKey).where(
            ApiKey.key_hash == hash_token(raw_key),
            ApiKey.revoked == False,  # noqa: E712
        )
    ).first()
    if not record:
        return None
    return session.get(User, record.user_id)
