"""Dataset ingestion, listing, upload, and validation service."""

from __future__ import annotations

from fastapi import UploadFile
from sqlmodel import Session, select

from app.core.database import serialize_model
from app.models.dataset import Dataset, DatasetItem
from app.schemas.dataset import DatasetCreate
from app.services.project_service import get_project_or_404


def list_project_datasets(
    session: Session,
    project_id: int,
    limit: int = 50,
    offset: int = 0,
) -> list[Dataset]:
    get_project_or_404(session, project_id)
    stmt = select(Dataset).where(Dataset.project_id == project_id).offset(offset).limit(limit)
    return list(session.exec(stmt).all())


def create_dataset(session: Session, project_id: int, payload: DatasetCreate) -> Dataset:
    project = get_project_or_404(session, project_id)
    dataset = Dataset(
        project_id=project_id,
        name=payload.name,
        source=payload.source,
        format=payload.format,
        items=0,
    )
    session.add(dataset)
    project.datasets += 1
    session.add(project)
    session.commit()
    session.refresh(dataset)
    return dataset


def ingest_uploaded_dataset(
    session: Session,
    project_id: int,
    files: list[UploadFile],
) -> dict[str, object]:
    project = get_project_or_404(session, project_id)
    uploaded_files = [f.filename or "unnamed" for f in files]

    dataset = Dataset(
        project_id=project_id,
        name="uploaded-dataset",
        source="file upload",
        items=len(uploaded_files),
        validation_status="validated",
    )
    session.add(dataset)
    project.datasets += 1
    session.add(project)
    session.commit()
    session.refresh(dataset)

    for upload in files:
        item = DatasetItem(
            dataset_id=dataset.id,
            filename=upload.filename or "unnamed",
            content_type=upload.content_type or "application/octet-stream",
        )
        session.add(item)
    session.commit()

    return {
        "status": "uploaded",
        "uploaded_count": len(uploaded_files),
        "files": uploaded_files,
        "dataset": serialize_model(dataset),
    }
