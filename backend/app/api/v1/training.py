"""Training run endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.training import TrainingRun
from app.schemas.training import TrainingRunCreate
from app.services import training_service

router = APIRouter(tags=["training"])


@router.get("/trainings", response_model=list[TrainingRun])
def list_trainings(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[TrainingRun]:
    return training_service.list_training_runs(
        session,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/projects/{project_id}/training-runs", response_model=list[TrainingRun])
def list_project_training_runs(
    project_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[TrainingRun]:
    return training_service.list_training_runs(
        session,
        project_id=project_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/projects/{project_id}/training-runs", response_model=TrainingRun)
def create_training_run(
    project_id: int,
    payload: TrainingRunCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> TrainingRun:
    return training_service.create_training_run(session, project_id, payload)
