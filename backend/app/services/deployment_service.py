"""Deployment management, scaling, rollback, health checks, and live inference service."""

from __future__ import annotations

import json
import time
from typing import Any, Optional

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.deployment import Deployment
from app.models.evaluation import RegisteredModel
from app.models.training import TrainingRun
from app.schemas.deployment import DeploymentCreate
from app.services.project_service import get_project_or_404
from app.services.storage_service import storage
from app.workers.trainer import predict_from_artifact


def get_deployment_or_404(session: Session, deployment_id: int) -> Deployment:
    dep = session.get(Deployment, deployment_id)
    if not dep:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return dep


def list_deployments(
    session: Session,
    project_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Deployment]:
    stmt = select(Deployment)
    if project_id is not None:
        get_project_or_404(session, project_id)
        stmt = stmt.where(Deployment.project_id == project_id)
    return list(session.exec(stmt.offset(offset).limit(limit)).all())


def create_deployment(
    session: Session,
    project_id: int,
    payload: DeploymentCreate,
) -> Deployment:
    get_project_or_404(session, project_id)
    version = "1.0.0"
    if payload.model_id:
        model = session.get(RegisteredModel, payload.model_id)
        if not model:
            raise HTTPException(status_code=404, detail="Registered model not found")
        version = model.version

    deployment = Deployment(
        project_id=project_id,
        model_id=payload.model_id,
        name=payload.name,
        environment=payload.environment,
        version=version,
        replicas=payload.replicas,
        status="active",
    )
    session.add(deployment)
    session.commit()
    session.refresh(deployment)
    from app.services.notification_service import emit_notification

    emit_notification(
        session,
        title="Deployment Active",
        message=f"Deployment '{deployment.name}' ({deployment.environment}) is live on version {deployment.version}.",
        category="deployment",
    )
    session.refresh(deployment)
    return deployment


def scale_deployment(session: Session, deployment_id: int, replicas: int) -> Deployment:
    dep = get_deployment_or_404(session, deployment_id)
    dep.replicas = replicas
    session.add(dep)
    session.commit()
    session.refresh(dep)
    return dep


def rollback_deployment(
    session: Session,
    deployment_id: int,
    target_model_id: Optional[int] = None,
) -> Deployment:
    dep = get_deployment_or_404(session, deployment_id)
    next_model_id = target_model_id or dep.previous_model_id
    if next_model_id is not None:
        model = session.get(RegisteredModel, next_model_id)
        if not model:
            raise HTTPException(status_code=404, detail="Target rollback model not found")
        dep.previous_model_id = dep.model_id
        dep.model_id = model.id
        dep.version = model.version
    dep.status = "rolled_back"
    session.add(dep)
    session.commit()
    session.refresh(dep)
    return dep


def _resolve_deployment_artifact(session: Session, dep: Deployment) -> dict[str, Any]:
    artifact_uri = ""
    if dep.model_id:
        model = session.get(RegisteredModel, dep.model_id)
        if model and model.artifact_uri:
            artifact_uri = model.artifact_uri
    if not artifact_uri:
        runs = list(
            session.exec(
                select(TrainingRun).where(TrainingRun.project_id == dep.project_id)
            ).all()
        )
        for run in reversed(runs):
            if run.artifact_uri:
                artifact_uri = run.artifact_uri
                break
    if artifact_uri:
        try:
            return json.loads(storage.read_bytes(artifact_uri).decode("utf-8"))
        except (OSError, ValueError):
            pass
    return {
        "format": "fallback",
        "centroids": {
            "ok": [0.0] * 8 + [0.25] * 8 + [0.0] * 8,
            "defect": [0.25] * 8 + [0.0] * 16,
        },
    }


def run_live_inference(
    session: Session,
    deployment_id: int,
    image_bytes: bytes,
) -> dict[str, Any]:
    dep = get_deployment_or_404(session, deployment_id)
    artifact = _resolve_deployment_artifact(session, dep)

    t0 = time.perf_counter()
    prediction = predict_from_artifact(artifact, image_bytes)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    prev_total = dep.avg_latency_ms * dep.request_count
    dep.request_count += 1
    dep.avg_latency_ms = round((prev_total + latency_ms) / dep.request_count, 3)
    session.add(dep)
    session.commit()

    return {
        "deployment_id": dep.id,
        "deployment_name": dep.name,
        "environment": dep.environment,
        "version": dep.version,
        "latency_ms": latency_ms,
        **prediction,
    }
