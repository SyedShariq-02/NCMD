"""Phase 7 tests: image augmentation with bbox transform and multi-format ZIP exports."""

from __future__ import annotations

import io
import json
import zipfile

from PIL import Image


def _png_bytes(w: int = 100, h: int = 50) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (180, 90, 40)).save(buf, format="PNG")
    return buf.getvalue()


def test_augmentation_transforms_images_and_bboxes_and_exports_all_formats(client, auth_headers):
    up = client.post(
        "/api/v1/projects/1/datasets/upload",
        files=[("files", ("part.png", _png_bytes(100, 50), "image/png"))],
        headers=auth_headers,
    )
    assert up.status_code == 200
    ds_id = up.json()["dataset"]["id"]
    item_id = client.get(f"/api/v1/datasets/{ds_id}/items", headers=auth_headers).json()[0]["id"]

    # Add bbox at x=10, y=5, w=20, h=10 on 100x50 image
    ann = client.post(
        f"/api/v1/datasets/{ds_id}/annotations",
        json={
            "item_id": item_id,
            "label": "crack",
            "geometry_type": "bbox",
            "coordinates_json": json.dumps({"x": 10, "y": 5, "width": 20, "height": 10}),
        },
        headers=auth_headers,
    )
    assert ann.status_code == 201

    # Augment: resize to 200x100 (2x) + horizontal flip -> x becomes 200 - (20 + 40) = 140
    aug = client.post(
        f"/api/v1/datasets/{ds_id}/augment",
        json={
            "resize_width": 200,
            "resize_height": 100,
            "horizontal_flip": True,
            "brightness": 1.15,
            "contrast": 1.1,
        },
        headers=auth_headers,
    )
    assert aug.status_code == 200
    aug_ds = aug.json()
    assert aug_ds["items"] == 1
    assert aug_ds["parent_version_id"] == ds_id

    aug_items = client.get(f"/api/v1/datasets/{aug_ds['id']}/items", headers=auth_headers).json()
    assert aug_items[0]["width"] == 200
    assert aug_items[0]["height"] == 100

    aug_anns = client.get(f"/api/v1/datasets/{aug_ds['id']}/annotations", headers=auth_headers).json()
    coords = json.loads(aug_anns[0]["coordinates_json"])
    assert coords["x"] == 140.0
    assert coords["y"] == 10.0
    assert coords["width"] == 40.0
    assert coords["height"] == 20.0

    # Verify all 4 export formats produce valid ZIP archives
    expected_entries = {
        "coco": "annotations/instances.json",
        "yolo": "classes.txt",
        "voc": "annotations/aug_part.xml",
        "csv": "labels.csv",
    }
    for fmt, expected_file in expected_entries.items():
        res = client.post(f"/api/v1/datasets/{aug_ds['id']}/export?format={fmt}", headers=auth_headers)
        assert res.status_code == 200
        assert res.headers["content-type"] == "application/zip"
        with zipfile.ZipFile(io.BytesIO(res.content)) as zf:
            names = set(zf.namelist())
            assert expected_file in names
            assert "images/aug_part.png" in names
