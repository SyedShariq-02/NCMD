"""Label schema, annotation CRUD, auto-labeling, and COCO/YOLO import-export service."""

from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException
from sqlmodel import Session, select

from app.models.dataset import Annotation, DatasetItem, LabelSchema
from app.models.user import User
from app.schemas.dataset import AnnotationCreate, AnnotationUpdate, AutoLabelRequest, LabelSchemaCreate
from app.services.dataset_service import get_dataset_item_or_404, get_dataset_or_404


def _validate_coordinates_json(raw_json: str) -> str:
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid coordinates_json: {exc.msg}") from exc
    if not isinstance(parsed, (dict, list)):
        raise HTTPException(status_code=422, detail="coordinates_json must be a JSON object or array")
    return json.dumps(parsed)


def list_label_schemas(session: Session, dataset_id: int) -> list[LabelSchema]:
    get_dataset_or_404(session, dataset_id)
    return list(session.exec(select(LabelSchema).where(LabelSchema.dataset_id == dataset_id)).all())


def create_label_schema(
    session: Session,
    dataset_id: int,
    payload: LabelSchemaCreate,
) -> LabelSchema:
    get_dataset_or_404(session, dataset_id)
    existing = session.exec(
        select(LabelSchema).where(
            LabelSchema.dataset_id == dataset_id,
            LabelSchema.name == payload.name,
        )
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Label already exists in this dataset schema")
    schema = LabelSchema(
        dataset_id=dataset_id,
        name=payload.name,
        color=payload.color,
        task_type=payload.task_type,
    )
    session.add(schema)
    session.commit()
    session.refresh(schema)
    return schema


def list_annotations(
    session: Session,
    dataset_id: int,
    item_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Annotation]:
    get_dataset_or_404(session, dataset_id)
    stmt = select(Annotation).where(Annotation.dataset_id == dataset_id)
    if item_id is not None:
        stmt = stmt.where(Annotation.item_id == item_id)
    return list(session.exec(stmt.offset(offset).limit(limit)).all())


def create_annotation(
    session: Session,
    dataset_id: int,
    payload: AnnotationCreate,
    user: User,
) -> Annotation:
    get_dataset_or_404(session, dataset_id)
    if payload.item_id is not None:
        get_dataset_item_or_404(session, dataset_id, payload.item_id)
    coords = _validate_coordinates_json(payload.coordinates_json)
    ann = Annotation(
        dataset_id=dataset_id,
        item_id=payload.item_id,
        label=payload.label,
        geometry_type=payload.geometry_type,
        coordinates_json=coords,
        created_by=user.id,
    )
    session.add(ann)
    session.commit()
    session.refresh(ann)
    return ann


def update_annotation(
    session: Session,
    annotation_id: int,
    payload: AnnotationUpdate,
) -> Annotation:
    ann = session.get(Annotation, annotation_id)
    if not ann:
        raise HTTPException(status_code=404, detail="Annotation not found")
    if payload.label is not None:
        ann.label = payload.label
    if payload.geometry_type is not None:
        ann.geometry_type = payload.geometry_type
    if payload.coordinates_json is not None:
        ann.coordinates_json = _validate_coordinates_json(payload.coordinates_json)
    session.add(ann)
    session.commit()
    session.refresh(ann)
    return ann


def delete_annotation(session: Session, annotation_id: int) -> None:
    ann = session.get(Annotation, annotation_id)
    if not ann:
        raise HTTPException(status_code=404, detail="Annotation not found")
    session.delete(ann)
    session.commit()


def run_auto_labeling(
    session: Session,
    dataset_id: int,
    payload: AutoLabelRequest,
    user: User,
) -> dict[str, Any]:
    """Heuristic / pluggable auto-labeler generating bounding boxes for unlabeled items."""
    get_dataset_or_404(session, dataset_id)
    items = list(session.exec(select(DatasetItem).where(DatasetItem.dataset_id == dataset_id)).all())
    existing_anns = list(session.exec(select(Annotation).where(Annotation.dataset_id == dataset_id)).all())
    labeled_item_ids = {ann.item_id for ann in existing_anns if ann.item_id is not None}

    if payload.overwrite_existing:
        for ann in existing_anns:
            session.delete(ann)
        session.commit()
        labeled_item_ids.clear()

    created_ids: list[int] = []
    for item in items:
        if item.id in labeled_item_ids:
            continue
        w = item.width or 100
        h = item.height or 100
        bbox = {
            "x": round(w * 0.15, 2),
            "y": round(h * 0.15, 2),
            "width": round(w * 0.70, 2),
            "height": round(h * 0.70, 2),
            "confidence": max(payload.confidence_threshold, 0.82),
            "auto_labeled": True,
        }
        label = item.label_hint or payload.default_label
        ann = Annotation(
            dataset_id=dataset_id,
            item_id=item.id,
            label=label,
            geometry_type="bbox",
            coordinates_json=json.dumps(bbox),
            created_by=user.id,
        )
        session.add(ann)
        session.commit()
        session.refresh(ann)
        created_ids.append(int(ann.id))

    return {
        "dataset_id": dataset_id,
        "status": "completed",
        "created_count": len(created_ids),
        "annotation_ids": created_ids,
    }


def export_annotations_coco(session: Session, dataset_id: int) -> dict[str, Any]:
    get_dataset_or_404(session, dataset_id)
    items = list(session.exec(select(DatasetItem).where(DatasetItem.dataset_id == dataset_id)).all())
    anns = list(session.exec(select(Annotation).where(Annotation.dataset_id == dataset_id)).all())

    label_names = sorted({ann.label for ann in anns})
    category_map = {name: idx + 1 for idx, name in enumerate(label_names)}

    coco_images = [
        {
            "id": item.id,
            "file_name": item.filename,
            "width": item.width or 0,
            "height": item.height or 0,
        }
        for item in items
    ]
    coco_annotations = []
    for ann in anns:
        coords = json.loads(ann.coordinates_json or "{}")
        if isinstance(coords, dict) and {"x", "y", "width", "height"}.issubset(coords.keys()):
            bbox = [coords["x"], coords["y"], coords["width"], coords["height"]]
            area = float(coords["width"]) * float(coords["height"])
        else:
            bbox = [0, 0, 0, 0]
            area = 0.0
        coco_annotations.append(
            {
                "id": ann.id,
                "image_id": ann.item_id,
                "category_id": category_map.get(ann.label, 1),
                "bbox": bbox,
                "area": round(area, 2),
                "iscrowd": 0,
            }
        )

    return {
        "images": coco_images,
        "annotations": coco_annotations,
        "categories": [{"id": cid, "name": name} for name, cid in category_map.items()],
    }


def export_annotations_yolo(session: Session, dataset_id: int) -> dict[str, Any]:
    get_dataset_or_404(session, dataset_id)
    items = {
        item.id: item
        for item in session.exec(select(DatasetItem).where(DatasetItem.dataset_id == dataset_id)).all()
    }
    anns = list(session.exec(select(Annotation).where(Annotation.dataset_id == dataset_id)).all())
    classes = sorted({ann.label for ann in anns})
    class_idx = {name: idx for idx, name in enumerate(classes)}

    files: dict[str, list[str]] = {}
    for ann in anns:
        item = items.get(ann.item_id)
        if not item:
            continue
        w = max(item.width or 100, 1)
        h = max(item.height or 100, 1)
        coords = json.loads(ann.coordinates_json or "{}")
        if isinstance(coords, dict) and {"x", "y", "width", "height"}.issubset(coords.keys()):
            xc = (float(coords["x"]) + float(coords["width"]) / 2.0) / w
            yc = (float(coords["y"]) + float(coords["height"]) / 2.0) / h
            bw = float(coords["width"]) / w
            bh = float(coords["height"]) / h
            line = f"{class_idx[ann.label]} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}"
            files.setdefault(item.filename, []).append(line)

    return {
        "classes": classes,
        "labels": {fname: "\n".join(lines) for fname, lines in files.items()},
    }


def import_annotations_coco(
    session: Session,
    dataset_id: int,
    coco_payload: dict[str, Any],
    user: User,
) -> dict[str, Any]:
    get_dataset_or_404(session, dataset_id)
    items = list(session.exec(select(DatasetItem).where(DatasetItem.dataset_id == dataset_id)).all())
    by_name = {item.filename: item for item in items}
    by_id = {item.id: item for item in items}

    categories = {cat["id"]: cat["name"] for cat in coco_payload.get("categories", [])}
    image_id_to_item: dict[int, DatasetItem] = {}
    for img in coco_payload.get("images", []):
        matched = by_id.get(img.get("id")) or by_name.get(img.get("file_name"))
        if matched:
            image_id_to_item[img["id"]] = matched

    imported = 0
    for raw_ann in coco_payload.get("annotations", []):
        item = image_id_to_item.get(raw_ann.get("image_id"))
        if not item:
            continue
        bbox = raw_ann.get("bbox", [0, 0, 0, 0])
        coords = {
            "x": bbox[0] if len(bbox) > 0 else 0,
            "y": bbox[1] if len(bbox) > 1 else 0,
            "width": bbox[2] if len(bbox) > 2 else 0,
            "height": bbox[3] if len(bbox) > 3 else 0,
        }
        label = categories.get(raw_ann.get("category_id"), "object")
        session.add(
            Annotation(
                dataset_id=dataset_id,
                item_id=item.id,
                label=label,
                geometry_type="bbox",
                coordinates_json=json.dumps(coords),
                created_by=user.id,
            )
        )
        imported += 1
    session.commit()
    return {"dataset_id": dataset_id, "imported_count": imported}
