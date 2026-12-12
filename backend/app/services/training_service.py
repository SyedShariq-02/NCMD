"""Training run orchestration service."""

from __future__ import annotations

from sqlmodel import Session, select

from app.models.training import TrainingRun
from app.schemas.training import TrainingRunCreate
from app.services.project_service import get_project_or_404


def list_training_runs(
    session: Session,
    project_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[TrainingRun]:
    stmt = select(TrainingRun)
    if project_id is not None:
        get_project_or_404(session, project_id)
        stmt = stmt.where(TrainingRun.project_id == project_id)
    return list(session.exec(stmt.offset(offset).limit(limit)).all())


def create_training_run(
    session: Session,
    project_id: int,
    payload: TrainingRunCreate,
) -> TrainingRun:
    project = get_project_or_404(session, project_id)
    training_run = TrainingRun(
        project_id=project_id,
        dataset_id=payload.dataset_id,
        name=payload.name,
        framework=payload.framework,
        model=payload.model,
        config_json=payload.config_json,
        status="completed",
    )
    session.add(training_run)
    project.training_runs += 1
    session.add(project)
    session.commit()
    session.refresh(training_run)
    return training_run
