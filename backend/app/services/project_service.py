"""Project CRUD and dashboard summary service."""

from __future__ import annotations

from fastapi import HTTPException
from sqlmodel import Session, select

from app.core.database import serialize_model
from app.models.dataset import Dataset, DatasetItem
from app.models.project import Project
from app.models.training import TrainingRun
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services.organization_service import ensure_personal_organization, require_org_role
from app.services.storage_service import storage


def get_project_or_404(session: Session, project_id: int) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def list_projects(
    session: Session,
    limit: int = 50,
    offset: int = 0,
    organization_id: int | None = None,
    user: User | None = None,
) -> list[Project]:
    stmt = select(Project)
    if organization_id is not None:
        if user is not None:
            require_org_role(session, organization_id, user, min_role="viewer")
        stmt = stmt.where(Project.organization_id == organization_id)
    return list(session.exec(stmt.offset(offset).limit(limit)).all())


def create_project(
    session: Session,
    payload: ProjectCreate,
    user: User | None = None,
) -> Project:
    org_id = payload.organization_id
    if org_id is not None and user is not None:
        require_org_role(session, org_id, user, min_role="member")
    elif org_id is None and user is not None:
        org_id = ensure_personal_organization(session, user).id

    project = Project(
        organization_id=org_id,
        name=payload.name,
        description=payload.description or "",
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


def update_project(session: Session, project_id: int, payload: ProjectUpdate) -> Project:
    project = get_project_or_404(session, project_id)
    if payload.name is not None:
        project.name = payload.name
    if payload.description is not None:
        project.description = payload.description
    if payload.status is not None:
        project.status = payload.status
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


def delete_project(session: Session, project_id: int) -> None:
    project = get_project_or_404(session, project_id)
    session.delete(project)
    session.commit()


def get_dashboard_summary(
    session: Session,
    organization_id: int | None = None,
    user: User | None = None,
) -> dict[str, object]:
    stmt = select(Project)
    if organization_id is not None:
        if user is not None:
            require_org_role(session, organization_id, user, min_role="viewer")
        stmt = stmt.where(Project.organization_id == organization_id)

    projects = list(session.exec(stmt).all())
    project_ids = [p.id for p in projects if p.id is not None]
    recent_projects = [serialize_model(project) for project in projects]
    total_projects = len(recent_projects)

    if organization_id is not None:
        all_training_runs = (
            list(session.exec(select(TrainingRun).where(TrainingRun.project_id.in_(project_ids))).all())
            if project_ids
            else []
        )
        datasets_count = (
            len(session.exec(select(Dataset).where(Dataset.project_id.in_(project_ids))).all())
            if project_ids
            else 0
        )
    else:
        all_training_runs = list(session.exec(select(TrainingRun)).all())
        datasets_count = len(session.exec(select(Dataset)).all())

    active_training_runs = [
        run for run in all_training_runs if run.status in {"queued", "running"}
    ]
    stored_bytes = sum(
        item.size_bytes for item in session.exec(select(DatasetItem)).all()
    )
    storage_used_gb = (
        round(stored_bytes / (1024**3), 4)
        if stored_bytes > 0
        else round(datasets_count * 0.1, 1)
    )
    return {
        "total_projects": total_projects,
        "active_training_runs": len(active_training_runs),
        "total_training_runs": len(all_training_runs),
        "storage_used_gb": storage_used_gb,
        "storage_used_bytes": stored_bytes,
        "recent_projects": recent_projects,
    }
