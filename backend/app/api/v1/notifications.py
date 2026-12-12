"""Notification inbox endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.governance import Notification
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[Notification])
def list_notifications(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
    unread_only: bool = False,
) -> list[Notification]:
    return notification_service.list_notifications(
        session,
        current_user,
        unread_only=unread_only,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/{notification_id}/read", response_model=Notification)
def mark_read(
    notification_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> Notification:
    return notification_service.mark_notification_read(session, notification_id)
