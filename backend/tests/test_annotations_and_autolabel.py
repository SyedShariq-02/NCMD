"""Phase 5 tests: label schemas, annotation CRUD, auto-labeling, and COCO/YOLO import-export."""

from __future__ import annotations

import io
import json

from PIL import Image


def _png_bytes(w: int = 100, h: int = 80) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (100, 150, 200)).save(buf, format="PNG")
    return buf.getvalue()


def test_label_schemas_annotation_crud_autolabel_and_coco_yolo_roundtrip(client, auth_headers):
    up = client.post(
        "/api/v1/projects/1/datasets/upload",
        files=[
            ("files", ("box_1.png", _png_bytes(100, 80), "image/png")),
            ("files", ("box_2.png", _png_bytes(100, 80), "image/png")),
        ],
        headers=auth_headers,
    )
    assert up.status_code == 200
    ds_id = up.json()["dataset"]["id"]
    items = client.get(f"/api/v1/datasets/{ds_id}/items", headers=auth_headers).json()
    item_1 = items[0]

    # Create label schema
    schema = client.post(
        f"/api/v1/datasets/{ds_id}/label-schemas",
        json={"name": "scratch", "color": "#ef4444", "task_type": "detection"},
        headers=auth_headers,
    )
    assert schema.status_code == 201
    assert schema.json()["name"] == "scratch"

    # Create annotation on item_1
    ann = client.post(
        f"/api/v1/datasets/{ds_id}/annotations",
        json={
            "item_id": item_1["id"],
            "label": "scratch",
            "geometry_type": "bbox",
            "coordinates_json": json.dumps({"x": 10, "y": 10, "width": 30, "height": 20}),
        },
        headers=auth_headers,
    )
    assert ann.status_code == 201
    ann_id = ann.json()["id"]

    # Update annotation
    updated = client.put(
        f"/api/v1/annotations/{ann_id}",
        json={"label": "dent"},
        headers=auth_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["label"] == "dent"

    # Auto-label remaining unlabeled item
    auto = client.post(
        f"/api/v1/datasets/{ds_id}/auto-label",
        json={"default_label": "defect", "confidence_threshold": 0.6},
        headers=auth_headers,
    )
    assert auto.status_code == 200
    assert auto.json()["created_count"] == 1

    # Export COCO & YOLO
    coco = client.get(f"/api/v1/datasets/{ds_id}/annotations/export?format=coco", headers=auth_headers)
    assert coco.status_code == 200
    coco_data = coco.json()
    assert len(coco_data["annotations"]) == 2
    assert len(coco_data["categories"]) == 2

    yolo = client.get(f"/api/v1/datasets/{ds_id}/annotations/export?format=yolo", headers=auth_headers)
    assert yolo.status_code == 200
    assert "dent" in yolo.json()["classes"]
    assert len(yolo.json()["labels"]) == 2

    # Delete annotation & re-import from COCO
    deleted = client.delete(f"/api/v1/annotations/{ann_id}", headers=auth_headers)
    assert deleted.status_code == 204

    reimport = client.post(
        f"/api/v1/datasets/{ds_id}/annotations/import",
        json=coco_data,
        headers=auth_headers,
    )
    assert reimport.status_code == 200
    assert reimport.json()["imported_count"] == 2
