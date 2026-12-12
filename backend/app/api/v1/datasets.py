"""Dataset management and upload endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.dataset import Dataset
from app.schemas.dataset import DatasetCreate
from app.services import dataset_service

router = APIRouter(tags=["datasets"])


@router.get("/projects/{project_id}/datasets", response_model=list[Dataset])
def list_project_datasets(
    project_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[Dataset]:
    return dataset_service.list_project_datasets(
        session,
        project_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/projects/{project_id}/datasets", response_model=Dataset)
def create_dataset(
    project_id: int,
    payload: DatasetCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Dataset:
    return dataset_service.create_dataset(session, project_id, payload)


@router.post("/projects/{project_id}/datasets/upload")
def upload_dataset(
    project_id: int,
    files: Annotated[list[UploadFile], File()],
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return dataset_service.ingest_uploaded_dataset(session, project_id, files)
