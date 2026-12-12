"""Training run orchestration, lifecycle control, logs, and metrics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.training import RunMetric, TrainingLog, TrainingRun
from app.schemas.training import TrainingRunCreate
from app.services import training_service
from app.services.storage_service import storage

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


@router.get("/trainings/{run_id}", response_model=TrainingRun)
def get_training_run(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> TrainingRun:
    return training_service.get_training_run_or_404(session, run_id)


@router.post("/trainings/{run_id}/pause", response_model=TrainingRun)
def pause_training_run(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> TrainingRun:
    return training_service.pause_training_run(session, run_id)


@router.post("/trainings/{run_id}/resume", response_model=TrainingRun)
def resume_training_run(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> TrainingRun:
    return training_service.resume_training_run(session, run_id)


@router.post("/trainings/{run_id}/stop", response_model=TrainingRun)
def stop_training_run(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> TrainingRun:
    return training_service.stop_training_run(session, run_id)


@router.get("/trainings/{run_id}/logs", response_model=list[TrainingLog])
def get_training_logs(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> list[TrainingLog]:
    return training_service.get_training_logs(session, run_id)


@router.get("/trainings/{run_id}/metrics", response_model=list[RunMetric])
def get_training_metrics(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> list[RunMetric]:
    return training_service.get_training_metrics(session, run_id)


@router.get("/trainings/{run_id}/artifact")
def download_training_artifact(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> FileResponse:
    run = training_service.get_training_run_or_404(session, run_id)
    if not run.artifact_uri:
        raise HTTPException(status_code=404, detail="Training run has no saved checkpoint artifact")
    path = storage.resolve_local_path(run.artifact_uri)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Checkpoint artifact file not found on disk")
    return FileResponse(path, media_type="application/json", filename=f"run_{run_id}_checkpoint.json")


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


@router.post("/projects/{project_id}/trainings", response_model=TrainingRun)
def start_project_training(
    project_id: int,
    payload: TrainingRunCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> TrainingRun:
    return training_service.create_training_run(session, project_id, payload)
