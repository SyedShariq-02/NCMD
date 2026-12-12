"""Image preprocessing, augmentation, and multi-format dataset export service."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from typing import Literal, Optional
from xml.etree import ElementTree as ET

from PIL import Image, ImageEnhance, ImageFilter, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field
from sqlmodel import Session, select

from app.models.dataset import Annotation, Dataset, DatasetItem
from app.services.annotation_service import export_annotations_coco, export_annotations_yolo
from app.services.dataset_service import get_dataset_or_404
from app.services.project_service import get_project_or_404
from app.services.storage_service import build_dataset_item_key, sha256_bytes, storage

ExportFormat = Literal["yolo", "coco", "voc", "csv"]


class AugmentationRequest(BaseModel):
    name: Optional[str] = None
    resize_width: Optional[int] = Field(default=None, ge=16, le=4096)
    resize_height: Optional[int] = Field(default=None, ge=16, le=4096)
    horizontal_flip: bool = False
    vertical_flip: bool = False
    rotate_degrees: int = Field(default=0, ge=0, le=360)
    brightness: float = Field(default=1.0, ge=0.2, le=3.0)
    contrast: float = Field(default=1.0, ge=0.2, le=3.0)
    blur_radius: float = Field(default=0.0, ge=0.0, le=10.0)


def _transform_bbox(
    coords: dict[str, object],
    orig_w: int,
    orig_h: int,
    new_w: int,
    new_h: int,
    hflip: bool,
    vflip: bool,
) -> dict[str, object]:
    if not {"x", "y", "width", "height"}.issubset(coords.keys()):
        return coords
    sx = new_w / max(orig_w, 1)
    sy = new_h / max(orig_h, 1)
    x = float(coords["x"]) * sx
    y = float(coords["y"]) * sy
    w = float(coords["width"]) * sx
    h = float(coords["height"]) * sy
    if hflip:
        x = max(0.0, new_w - (x + w))
    if vflip:
        y = max(0.0, new_h - (y + h))
    updated = dict(coords)
    updated.update({"x": round(x, 2), "y": round(y, 2), "width": round(w, 2), "height": round(h, 2)})
    return updated


def apply_dataset_augmentation(
    session: Session,
    dataset_id: int,
    config: AugmentationRequest,
) -> Dataset:
    source_ds = get_dataset_or_404(session, dataset_id)
    project = get_project_or_404(session, source_ds.project_id)

    new_name = config.name or f"{source_ds.name}-aug"
    existing_versions = session.exec(
        select(Dataset).where(Dataset.project_id == source_ds.project_id, Dataset.name == new_name)
    ).all()
    next_version = max((d.version for d in existing_versions), default=source_ds.version) + 1

    aug_ds = Dataset(
        project_id=source_ds.project_id,
        name=new_name,
        source=f"augmented:ds_{source_ds.id}",
        format=source_ds.format,
        version=next_version,
        validation_status="pending",
        parent_version_id=source_ds.id,
        items=0,
    )
    session.add(aug_ds)
    project.datasets += 1
    session.add(project)
    session.commit()
    session.refresh(aug_ds)
    aug_ds.storage_uri = f"local://projects/{aug_ds.project_id}/datasets/{aug_ds.id}"

    src_items = list(session.exec(select(DatasetItem).where(DatasetItem.dataset_id == source_ds.id)).all())
    src_anns = list(session.exec(select(Annotation).where(Annotation.dataset_id == source_ds.id)).all())
    anns_by_item: dict[int, list[Annotation]] = {}
    for ann in src_anns:
        if ann.item_id is not None:
            anns_by_item.setdefault(ann.item_id, []).append(ann)

    created_count = 0
    for item in src_items:
        if not item.storage_uri:
            continue
        try:
            raw = storage.read_bytes(item.storage_uri)
            with Image.open(io.BytesIO(raw)) as img:
                orig_w, orig_h = img.width, img.height
                work = img.convert("RGB")
                if config.resize_width and config.resize_height:
                    work = work.resize((config.resize_width, config.resize_height))
                if config.horizontal_flip:
                    work = ImageOps.mirror(work)
                if config.vertical_flip:
                    work = ImageOps.flip(work)
                if config.rotate_degrees % 360 != 0:
                    work = work.rotate(-config.rotate_degrees, expand=True)
                if config.brightness != 1.0:
                    work = ImageEnhance.Brightness(work).enhance(config.brightness)
                if config.contrast != 1.0:
                    work = ImageEnhance.Contrast(work).enhance(config.contrast)
                if config.blur_radius > 0:
                    work = work.filter(ImageFilter.GaussianBlur(radius=config.blur_radius))

                out_buf = io.BytesIO()
                work.save(out_buf, format="PNG")
                out_bytes = out_buf.getvalue()
                new_w, new_h = work.width, work.height
        except (UnidentifiedImageError, OSError, ValueError):
            continue

        new_filename = f"aug_{item.filename}"
        new_key = build_dataset_item_key(aug_ds.project_id, aug_ds.id, new_filename)
        new_uri = storage.save_bytes(new_key, out_bytes)
        new_item = DatasetItem(
            dataset_id=aug_ds.id,
            filename=new_filename,
            storage_uri=new_uri,
            content_type="image/png",
            size_bytes=len(out_bytes),
            sha256=sha256_bytes(out_bytes),
            width=new_w,
            height=new_h,
            label_hint=item.label_hint,
            split=item.split,
        )
        session.add(new_item)
        session.commit()
        session.refresh(new_item)
        created_count += 1

        for ann in anns_by_item.get(item.id, []):
            coords = json.loads(ann.coordinates_json or "{}")
            if ann.geometry_type == "bbox" and isinstance(coords, dict):
                coords = _transform_bbox(
                    coords,
                    orig_w,
                    orig_h,
                    new_w,
                    new_h,
                    config.horizontal_flip,
                    config.vertical_flip,
                )
            session.add(
                Annotation(
                    dataset_id=aug_ds.id,
                    item_id=new_item.id,
                    label=ann.label,
                    geometry_type=ann.geometry_type,
                    coordinates_json=json.dumps(coords),
                    created_by=ann.created_by,
                )
            )
        session.commit()

    aug_ds.items = created_count
    session.add(aug_ds)
    session.commit()
    session.refresh(aug_ds)
    return aug_ds


def _build_voc_xml(item: DatasetItem, item_anns: list[Annotation]) -> str:
    root = ET.Element("annotation")
    ET.SubElement(root, "filename").text = item.filename
    size = ET.SubElement(root, "size")
    ET.SubElement(size, "width").text = str(item.width or 0)
    ET.SubElement(size, "height").text = str(item.height or 0)
    ET.SubElement(size, "depth").text = "3"
    for ann in item_anns:
        coords = json.loads(ann.coordinates_json or "{}")
        if not isinstance(coords, dict) or not {"x", "y", "width", "height"}.issubset(coords.keys()):
            continue
        obj = ET.SubElement(root, "object")
        ET.SubElement(obj, "name").text = ann.label
        bnd = ET.SubElement(obj, "bndbox")
        x = float(coords["x"])
        y = float(coords["y"])
        ET.SubElement(bnd, "xmin").text = str(int(round(x)))
        ET.SubElement(bnd, "ymin").text = str(int(round(y)))
        ET.SubElement(bnd, "xmax").text = str(int(round(x + float(coords["width"]))))
        ET.SubElement(bnd, "ymax").text = str(int(round(y + float(coords["height"]))))
    return ET.tostring(root, encoding="unicode")


def export_dataset_archive(
    session: Session,
    dataset_id: int,
    export_format: ExportFormat = "coco",
) -> bytes:
    get_dataset_or_404(session, dataset_id)
    items = list(session.exec(select(DatasetItem).where(DatasetItem.dataset_id == dataset_id)).all())
    anns = list(session.exec(select(Annotation).where(Annotation.dataset_id == dataset_id)).all())
    anns_by_item: dict[int, list[Annotation]] = {}
    for ann in anns:
        if ann.item_id is not None:
            anns_by_item.setdefault(ann.item_id, []).append(ann)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for item in items:
            if item.storage_uri:
                try:
                    zf.writestr(f"images/{item.filename}", storage.read_bytes(item.storage_uri))
                except OSError:
                    pass

        if export_format == "coco":
            coco = export_annotations_coco(session, dataset_id)
            zf.writestr("annotations/instances.json", json.dumps(coco, indent=2))
        elif export_format == "yolo":
            yolo = export_annotations_yolo(session, dataset_id)
            zf.writestr("classes.txt", "\n".join(yolo["classes"]))
            for fname, txt in yolo["labels"].items():
                stem = fname.rsplit(".", 1)[0]
                zf.writestr(f"labels/{stem}.txt", txt)
        elif export_format == "voc":
            for item in items:
                stem = item.filename.rsplit(".", 1)[0]
                zf.writestr(
                    f"annotations/{stem}.xml",
                    _build_voc_xml(item, anns_by_item.get(item.id, [])),
                )
        elif export_format == "csv":
            csv_buf = io.StringIO()
            writer = csv.writer(csv_buf)
            writer.writerow(["filename", "split", "label"])
            for item in items:
                item_anns = anns_by_item.get(item.id, [])
                label = item_anns[0].label if item_anns else (item.label_hint or "unlabeled")
                writer.writerow([item.filename, item.split, label])
            zf.writestr("labels.csv", csv_buf.getvalue())

    return buf.getvalue()
