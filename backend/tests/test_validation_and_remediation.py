"""Phase 4 tests: dataset integrity validation and guided remediation."""

from __future__ import annotations

import io

from PIL import Image


def _make_png(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (48, 48), color).save(buf, format="PNG")
    return buf.getvalue()


def test_validation_detects_corrupt_and_duplicate_files_and_remediation_fixes_them(client, auth_headers):
    good_img = _make_png((20, 180, 90))
    res = client.post(
        "/api/v1/projects/1/datasets/upload",
        files=[
            ("files", ("good_1.png", good_img, "image/png")),
            ("files", ("good_dup.png", good_img, "image/png")),
            ("files", ("broken.png", b"not-a-valid-png", "image/png")),
        ],
        headers=auth_headers,
    )
    assert res.status_code == 200
    ds_id = res.json()["dataset"]["id"]

    val = client.post(f"/api/v1/datasets/{ds_id}/validate", headers=auth_headers)
    assert val.status_code == 200
    report = val.json()
    assert report["status"] == "failed"
    assert report["corrupt_count"] == 1
    assert report["duplicate_count"] == 1
    assert report["health_score"] < 80
    assert len(report["suggestions"]) >= 2

    latest = client.get(f"/api/v1/datasets/{ds_id}/validation", headers=auth_headers)
    assert latest.status_code == 200
    assert latest.json()["validation_id"] == report["validation_id"]

    rem = client.post(
        f"/api/v1/datasets/{ds_id}/remediate",
        json={"remove_corrupt": True, "remove_duplicates": True, "rebalance_splits": True},
        headers=auth_headers,
    )
    assert rem.status_code == 200
    rem_data = rem.json()
    assert rem_data["removed_items"] == 2
    assert rem_data["validation"]["corrupt_count"] == 0
    assert rem_data["validation"]["duplicate_count"] == 0
    assert rem_data["validation"]["total_items"] == 1
    assert rem_data["validation"]["health_score"] > report["health_score"]
