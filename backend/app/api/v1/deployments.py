"""Deployment endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.deployment import Deployment
from app.schemas.deployment import DeploymentCreate
from app.services import deployment_service

router = APIRouter(tags=["deployments"])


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
