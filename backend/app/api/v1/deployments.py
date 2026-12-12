"""Deployment management, scaling, rollback, and live inference endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.deployment import Deployment
from app.schemas.deployment import DeploymentCreate
from app.services import deployment_service

router = APIRouter(tags=["deployments"])


class StandaloneDeploymentCreate(DeploymentCreate):
    project_id: int


class ScalePayload(BaseModel):
    replicas: int = Field(ge=1, le=20)


class RollbackPayload(BaseModel):
    target_model_id: Optional[int] = None


@router.get("/deployments", response_model=list[Deployment])
def list_deployments(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[Deployment]:
    return deployment_service.list_deployments(
        session,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/deployments", response_model=Deployment)
def create_standalone_deployment(
    payload: StandaloneDeploymentCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Deployment:
    return deployment_service.create_deployment(session, payload.project_id, payload)


@router.get("/deployments/{deployment_id}")
def get_deployment_status(
    deployment_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    dep = deployment_service.get_deployment_or_404(session, deployment_id)
    return {
        "id": dep.id,
        "project_id": dep.project_id,
        "model_id": dep.model_id,
        "name": dep.name,
        "environment": dep.environment,
        "version": dep.version,
        "status": dep.status,
        "replicas": dep.replicas,
        "request_count": dep.request_count,
        "avg_latency_ms": dep.avg_latency_ms,
        "healthy": dep.status in {"active", "rolled_back"} and dep.replicas >= 1,
    }


@router.post("/deployments/{deployment_id}/scale", response_model=Deployment)
def scale_deployment(
    deployment_id: int,
    payload: ScalePayload,
    current_user: CurrentUser,
    session: SessionDep,
) -> Deployment:
    return deployment_service.scale_deployment(session, deployment_id, payload.replicas)


@router.post("/deployments/{deployment_id}/rollback", response_model=Deployment)
def rollback_deployment(
    deployment_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    payload: Optional[RollbackPayload] = None,
) -> Deployment:
    return deployment_service.rollback_deployment(
        session,
        deployment_id,
        target_model_id=payload.target_model_id if payload else None,
    )


@router.get("/projects/{project_id}/deployments", response_model=list[Deployment])
def list_project_deployments(
    project_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[Deployment]:
    return deployment_service.list_deployments(
        session,
        project_id=project_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/projects/{project_id}/deployments", response_model=Deployment)
def create_deployment(
    project_id: int,
    payload: DeploymentCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Deployment:
    return deployment_service.create_deployment(session, project_id, payload)


@router.post("/inference")
def run_inference(
    current_user: CurrentUser,
    session: SessionDep,
    deployment_id: int = Form(...),
    file: UploadFile = File(...),
) -> dict[str, object]:
    raw = file.file.read()
    return deployment_service.run_live_inference(session, deployment_id, raw)
