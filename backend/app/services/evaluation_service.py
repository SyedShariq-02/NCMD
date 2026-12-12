"""Evaluation metrics and model registry service."""

from __future__ import annotations

from sqlmodel import Session, select

from app.models.evaluation import Evaluation, RegisteredModel
from app.schemas.evaluation import EvaluationCreate, ModelRegisterCreate
from app.services.project_service import get_project_or_404


def create_evaluation(
    session: Session,
    project_id: int,
    payload: EvaluationCreate,
) -> Evaluation:
    get_project_or_404(session, project_id)
    evaluation = Evaluation(
        project_id=project_id,
        training_run_id=payload.training_run_id,
        metric=payload.metric,
        score=payload.score,
    )
    session.add(evaluation)
    session.commit()
    session.refresh(evaluation)
    return evaluation


def list_evaluations(session: Session, project_id: int) -> list[Evaluation]:
    get_project_or_404(session, project_id)
    return list(session.exec(select(Evaluation).where(Evaluation.project_id == project_id)).all())


def list_registered_models(session: Session) -> list[RegisteredModel]:
    return list(session.exec(select(RegisteredModel)).all())


def register_model(session: Session, payload: ModelRegisterCreate) -> RegisteredModel:
    get_project_or_404(session, payload.project_id)
    model = RegisteredModel(
        project_id=payload.project_id,
        training_run_id=payload.training_run_id,
        name=payload.name,
        version=payload.version,
        framework=payload.framework,
        artifact_uri=payload.artifact_uri,
    )
    session.add(model)
    session.commit()
    session.refresh(model)
    return model
