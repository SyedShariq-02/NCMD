"""Workspace notification inbox service."""

from __future__ import annotations

from typing import Optional

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.governance import Notification
from app.models.user import User


def emit_notification(
    session: Session,
    title: str,
    message: str,
    category: str = "info",
    user_id: Optional[int] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        category=category,
        title=title,
        message=message,
    )
    session.add(notif)
    session.commit()
    session.refresh(notif)
    return notif


def list_notifications(
    session: Session,
    user: User,
    unread_only: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> list[Notification]:
    stmt = select(Notification).where(
        (Notification.user_id == user.id) | (Notification.user_id == None)  # noqa: E711
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read == False)  # noqa: E712
    items = list(session.exec(stmt).all())
    items.reverse()
    return items[offset : offset + limit]


def mark_notification_read(session: Session, notification_id: int) -> Notification:
    notif = session.get(Notification, notification_id)
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    session.add(notif)
    session.commit()
    session.refresh(notif)
    return notif
