"""Label schema, annotation CRUD, auto-labeling, and export endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.dataset import Annotation, LabelSchema
from app.schemas.dataset import (
    AnnotationCreate,
    AnnotationUpdate,
    AutoLabelRequest,
    LabelSchemaCreate,
)
from app.services import annotation_service

router = APIRouter(tags=["annotations"])


@router.get("/datasets/{dataset_id}/label-schemas", response_model=list[LabelSchema])
def list_label_schemas(
    dataset_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> list[LabelSchema]:
    return annotation_service.list_label_schemas(session, dataset_id)


@router.post(
    "/datasets/{dataset_id}/label-schemas",
    response_model=LabelSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_label_schema(
    dataset_id: int,
    payload: LabelSchemaCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> LabelSchema:
    return annotation_service.create_label_schema(session, dataset_id, payload)


@router.get("/datasets/{dataset_id}/annotations", response_model=list[Annotation])
def list_annotations(
    dataset_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
    item_id: Optional[int] = None,
) -> list[Annotation]:
    return annotation_service.list_annotations(
        session,
        dataset_id,
        item_id=item_id,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post(
    "/datasets/{dataset_id}/annotations",
    response_model=Annotation,
    status_code=status.HTTP_201_CREATED,
)
def create_annotation(
    dataset_id: int,
    payload: AnnotationCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Annotation:
    return annotation_service.create_annotation(session, dataset_id, payload, current_user)


@router.put("/annotations/{annotation_id}", response_model=Annotation)
def update_annotation(
    annotation_id: int,
    payload: AnnotationUpdate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Annotation:
    return annotation_service.update_annotation(session, annotation_id, payload)


@router.delete("/annotations/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_annotation(
    annotation_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> Response:
    annotation_service.delete_annotation(session, annotation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/datasets/{dataset_id}/auto-label")
def auto_label_dataset(
    dataset_id: int,
    payload: AutoLabelRequest,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return annotation_service.run_auto_labeling(session, dataset_id, payload, current_user)


@router.get("/datasets/{dataset_id}/annotations/export")
def export_annotations(
    dataset_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    format: str = "coco",
) -> dict[str, object]:
    if format.lower() == "yolo":
        return annotation_service.export_annotations_yolo(session, dataset_id)
    return annotation_service.export_annotations_coco(session, dataset_id)


@router.post("/datasets/{dataset_id}/annotations/import")
def import_annotations(
    dataset_id: int,
    payload: dict[str, object],
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return annotation_service.import_annotations_coco(session, dataset_id, payload, current_user)
