"""Model deployment and inference service."""

from __future__ import annotations

from sqlmodel import Session, select

from app.models.deployment import Deployment
from app.schemas.deployment import DeploymentCreate
from app.services.project_service import get_project_or_404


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
    deployment = Deployment(
        project_id=project_id,
        model_id=payload.model_id,
        name=payload.name,
        environment=payload.environment,
        replicas=payload.replicas,
        status="active",
    )
    session.add(deployment)
    session.commit()
    session.refresh(deployment)
    return deployment
