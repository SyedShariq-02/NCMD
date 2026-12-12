"""Phase 12 tests: live inference predictions, deployment scaling, health, and rollback."""

from __future__ import annotations

import io
import zipfile

from PIL import Image


def _png(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(buf, format="PNG")
    return buf.getvalue()


def test_live_inference_scaling_health_and_rollback(client, auth_headers):
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("fire/f1.png", _png((250, 20, 10)))
        zf.writestr("fire/f2.png", _png((240, 30, 15)))
        zf.writestr("ocean/o1.png", _png((10, 40, 250)))
        zf.writestr("ocean/o2.png", _png((15, 50, 240)))

    ds_id = client.post(
        "/api/v1/projects/1/datasets/import?name=infer-ds",
        files=[("files", ("infer.zip", zbuf.getvalue(), "application/zip"))],
        headers=auth_headers,
    ).json()["dataset"]["id"]

    run = client.post(
        "/api/v1/projects/1/trainings",
        json={"name": "infer-run", "framework": "PyTorch", "model": "ResNet-50", "dataset_id": ds_id, "epochs": 3},
        headers=auth_headers,
    ).json()

    model_v1 = client.post(
        "/api/v1/models",
        json={"project_id": 1, "training_run_id": run["id"], "name": "scene-clf", "version": "1.0.0"},
        headers=auth_headers,
    ).json()
    model_v2 = client.post(
        "/api/v1/models",
        json={"project_id": 1, "training_run_id": run["id"], "name": "scene-clf", "version": "2.0.0"},
        headers=auth_headers,
    ).json()

    dep = client.post(
        "/api/v1/deployments",
        json={"project_id": 1, "model_id": model_v2["id"], "name": "scene-api", "environment": "production", "replicas": 2},
        headers=auth_headers,
    )
    assert dep.status_code == 200
    dep_id = dep.json()["id"]

    # Run live inference with a bright red image -> should predict "fire"
    pred = client.post(
        "/api/v1/inference",
        data={"deployment_id": str(dep_id)},
        files={"file": ("test_red.png", _png((245, 25, 15)), "image/png")},
        headers=auth_headers,
    )
    assert pred.status_code == 200
    assert pred.json()["predicted_label"] == "fire"
    assert pred.json()["confidence"] > 0.5
    assert pred.json()["latency_ms"] >= 0

    # Check status reflects request_count == 1
    status_res = client.get(f"/api/v1/deployments/{dep_id}", headers=auth_headers)
    assert status_res.status_code == 200
    assert status_res.json()["request_count"] == 1
    assert status_res.json()["healthy"] is True

    # Scale to 4 replicas
    scaled = client.post(f"/api/v1/deployments/{dep_id}/scale", json={"replicas": 4}, headers=auth_headers)
    assert scaled.status_code == 200
    assert scaled.json()["replicas"] == 4

    # Rollback to model_v1
    rb = client.post(
        f"/api/v1/deployments/{dep_id}/rollback",
        json={"target_model_id": model_v1["id"]},
        headers=auth_headers,
    )
    assert rb.status_code == 200
    assert rb.json()["version"] == "1.0.0"
    assert rb.json()["status"] == "rolled_back"
