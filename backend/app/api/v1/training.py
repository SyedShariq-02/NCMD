"""Training run orchestration, lifecycle control, logs, and metrics endpoints."""

from __future__ import annotations

import json
import os
import platform
import time

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from sqlmodel import Session, select

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.core.database import engine
from app.models.training import RunMetric, TrainingLog, TrainingRun
from app.schemas.training import TrainingRunCreate
from app.services import training_service
from app.services.storage_service import storage

router = APIRouter(tags=["training"])


def get_hardware_snapshot() -> dict[str, object]:
    return {
        "device": "cpu",
        "gpu_available": False,
        "cpu_count": os.cpu_count() or 1,
        "platform": platform.system(),
        "python_version": platform.python_version(),
    }


@router.get("/system/hardware")
def system_hardware(current_user: CurrentUser) -> dict[str, object]:
    return get_hardware_snapshot()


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


@router.get("/trainings/{run_id}/stream")
def stream_training_telemetry(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> StreamingResponse:
    training_service.get_training_run_or_404(session, run_id)

    def event_generator():
        max_ticks = 20
        for _ in range(max_ticks):
            with Session(engine) as s:
                run = s.get(TrainingRun, run_id)
                if not run:
                    break
                metrics = [
                    {
                        "epoch": m.epoch,
                        "loss": m.loss,
                        "accuracy": m.accuracy,
                        "map_score": m.map_score,
                        "eta_seconds": m.eta_seconds,
                    }
                    for m in s.exec(select(RunMetric).where(RunMetric.training_run_id == run_id)).all()
                ]
                logs = [
                    {"level": lg.level, "message": lg.message}
                    for lg in s.exec(select(TrainingLog).where(TrainingLog.training_run_id == run_id)).all()
                ]
                payload = {
                    "run_id": run.id,
                    "name": run.name,
                    "status": run.status,
                    "current_epoch": run.current_epoch,
                    "epochs": run.epochs,
                    "metrics": metrics,
                    "logs": logs[-25:],
                    "hardware": get_hardware_snapshot(),
                }
                yield f"event: telemetry\ndata: {json.dumps(payload)}\n\n"
                if run.status in {"completed", "failed", "stopped"}:
                    break
            time.sleep(0.1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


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
