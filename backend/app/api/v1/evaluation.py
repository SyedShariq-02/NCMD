"""Evaluation and model registry endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.evaluation import Evaluation, RegisteredModel
from app.schemas.evaluation import EvaluationCreate, ModelRegisterCreate
from app.services import evaluation_service

router = APIRouter(tags=["evaluation"])


@router.get("/projects/{project_id}/evaluation", response_model=list[Evaluation])
def list_project_evaluations(
    project_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[Evaluation]:
    return evaluation_service.list_evaluations(
        session,
        project_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/projects/{project_id}/evaluation", response_model=Evaluation)
def create_evaluation(
    project_id: int,
    payload: EvaluationCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Evaluation:
    return evaluation_service.create_evaluation(session, project_id, payload)


@router.get("/models", response_model=list[RegisteredModel])
def list_models(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[RegisteredModel]:
    return evaluation_service.list_registered_models(
        session,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/models", response_model=RegisteredModel)
def register_model(
    payload: ModelRegisterCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> RegisteredModel:
    return evaluation_service.register_model(session, payload)
