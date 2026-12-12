"""Project CRUD and dashboard summary service."""

from __future__ import annotations

from fastapi import HTTPException
from sqlmodel import Session, select

from app.core.database import serialize_model
from app.models.dataset import Dataset
from app.models.project import Project
from app.models.training import TrainingRun
from app.schemas.project import ProjectCreate, ProjectUpdate


def get_project_or_404(session: Session, project_id: int) -> Project:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def list_projects(session: Session, limit: int = 50, offset: int = 0) -> list[Project]:
    return list(session.exec(select(Project).offset(offset).limit(limit)).all())


def create_project(session: Session, payload: ProjectCreate) -> Project:
    project = Project(name=payload.name, description=payload.description or "")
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


def get_dashboard_summary(session: Session) -> dict[str, object]:
    projects = list(session.exec(select(Project)).all())
    recent_projects = [serialize_model(project) for project in projects]
    total_projects = len(recent_projects)
    all_training_runs = session.exec(select(TrainingRun)).all()
    active_training_runs = [
        run for run in all_training_runs if run.status in {"queued", "running"}
    ]
    storage_used_gb = round(len(session.exec(select(Dataset)).all()) * 0.1, 1)
    return {
        "total_projects": total_projects,
        "active_training_runs": len(active_training_runs),
        "total_training_runs": len(all_training_runs),
        "storage_used_gb": storage_used_gb,
        "recent_projects": recent_projects,
    }
