"""Evaluation, automated metrics, model comparison, and model registry endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.evaluation import Evaluation, RegisteredModel
from app.schemas.evaluation import EvaluationCreate, ModelRegisterCreate
from app.services import evaluation_service

router = APIRouter(tags=["evaluation"])


class CompareModelsPayload(BaseModel):
    compare_with_model_id: int


class ExportModelPayload(BaseModel):
    format: str = "onnx"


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


@router.post("/trainings/{run_id}/evaluate")
def evaluate_training_run(
    run_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return evaluation_service.compute_run_evaluation_report(session, run_id)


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


@router.get("/models/{model_id}/metrics")
def get_model_metrics(
    model_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return evaluation_service.get_model_metrics(session, model_id)


@router.post("/models/{model_id}/compare")
def compare_models(
    model_id: int,
    payload: CompareModelsPayload,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return evaluation_service.compare_models(session, model_id, payload.compare_with_model_id)


@router.post("/models/{model_id}/export")
def export_model(
    model_id: int,
    payload: ExportModelPayload,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return evaluation_service.export_model_artifact(session, model_id, export_format=payload.format)
