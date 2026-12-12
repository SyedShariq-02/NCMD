"""API key management and Admin Panel governance endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.dataset import Dataset, DatasetItem
from app.models.deployment import Deployment
from app.models.governance import AuditLog
from app.models.project import Project
from app.models.training import TrainingRun
from app.models.user import Organization, User
from app.services import security_service

router = APIRouter(tags=["admin-security"])


class ApiKeyCreatePayload(BaseModel):
    name: str = Field(min_length=2, max_length=80)


def _require_admin(user: User) -> User:
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )
    return user


@router.get("/api-keys")
def list_api_keys(current_user: CurrentUser, session: SessionDep) -> list[dict[str, object]]:
    return security_service.list_api_keys(session, current_user)


@router.post("/api-keys", status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: ApiKeyCreatePayload,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return security_service.create_api_key(session, current_user, payload.name)


@router.delete("/api-keys/{key_id}")
def revoke_api_key(
    key_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return security_service.revoke_api_key(session, current_user, key_id)


@router.get("/admin/overview")
def admin_overview(current_user: CurrentUser, session: SessionDep) -> dict[str, object]:
    _require_admin(current_user)
    items = session.exec(select(DatasetItem)).all()
    return {
        "total_users": len(session.exec(select(User)).all()),
        "total_organizations": len(session.exec(select(Organization)).all()),
        "total_projects": len(session.exec(select(Project)).all()),
        "total_datasets": len(session.exec(select(Dataset)).all()),
        "total_training_runs": len(session.exec(select(TrainingRun)).all()),
        "total_deployments": len(session.exec(select(Deployment)).all()),
        "total_storage_bytes": sum(i.size_bytes for i in items),
        "total_audit_events": len(session.exec(select(AuditLog)).all()),
    }


@router.get("/admin/users")
def admin_list_users(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[dict[str, object]]:
    _require_admin(current_user)
    users = session.exec(select(User).offset(pagination.offset).limit(pagination.limit)).all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "name": u.name,
            "is_admin": u.is_admin,
            "is_verified": u.is_verified,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.get("/admin/audit-logs")
def admin_list_audit_logs(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[dict[str, object]]:
    _require_admin(current_user)
    logs = list(session.exec(select(AuditLog)).all())
    logs.reverse()
    sliced = logs[pagination.offset : pagination.offset + pagination.limit]
    return [
        {
            "id": log.id,
            "actor_email": log.actor_email,
            "action": log.action,
            "path": log.path,
            "status_code": log.status_code,
            "client_ip": log.client_ip,
            "created_at": log.created_at.isoformat(),
        }
        for log in sliced
    ]
