"""Training run orchestration, lifecycle control, logs, and metrics service."""

from __future__ import annotations

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.training import RunMetric, TrainingLog, TrainingRun
from app.schemas.training import TrainingRunCreate
from app.services.project_service import get_project_or_404
from app.workers import runner


def get_training_run_or_404(session: Session, run_id: int) -> TrainingRun:
    run = session.get(TrainingRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Training run not found")
    return run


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
        epochs=payload.epochs,
        config_json=payload.config_json,
        status="queued",
    )
    session.add(training_run)
    project.training_runs += 1
    session.add(project)
    session.commit()
    session.refresh(training_run)

    if payload.async_execution:
        runner.start_background_training_run(training_run.id)
    else:
        runner.execute_training_run(training_run.id, step_delay_seconds=0.0)
        session.refresh(training_run)
        from app.services.notification_service import emit_notification

        emit_notification(
            session,
            title="Training Run Completed",
            message=f"Run '{training_run.name}' ({training_run.model}) finished with status '{training_run.status}'.",
            category="training",
        )
        session.refresh(training_run)

    return training_run


def pause_training_run(session: Session, run_id: int) -> TrainingRun:
    run = get_training_run_or_404(session, run_id)
    if run.status not in {"queued", "running"}:
        raise HTTPException(status_code=400, detail=f"Cannot pause run in status '{run.status}'")
    runner.pause_run(run_id)
    run.status = "paused"
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def resume_training_run(session: Session, run_id: int) -> TrainingRun:
    run = get_training_run_or_404(session, run_id)
    if run.status != "paused":
        raise HTTPException(status_code=400, detail=f"Cannot resume run in status '{run.status}'")
    runner.resume_run(run_id)
    run.status = "running"
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def stop_training_run(session: Session, run_id: int) -> TrainingRun:
    run = get_training_run_or_404(session, run_id)
    if run.status in {"completed", "failed", "stopped"}:
        return run
    runner.stop_run(run_id)
    run.status = "stopped"
    session.add(run)
    session.commit()
    session.refresh(run)
    return run


def get_training_logs(session: Session, run_id: int) -> list[TrainingLog]:
    get_training_run_or_404(session, run_id)
    return list(
        session.exec(select(TrainingLog).where(TrainingLog.training_run_id == run_id)).all()
    )


def get_training_metrics(session: Session, run_id: int) -> list[RunMetric]:
    get_training_run_or_404(session, run_id)
    return list(
        session.exec(select(RunMetric).where(RunMetric.training_run_id == run_id)).all()
    )
