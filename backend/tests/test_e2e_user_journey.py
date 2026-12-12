"""Phase 15 end-to-end test covering the complete 12-step AI Vision Studio user journey + observability."""

from __future__ import annotations

import io
import json
import zipfile
from uuid import uuid4

from PIL import Image


def _png(color: tuple[int, int, int], size: tuple[int, int] = (48, 48)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


def test_complete_12_step_user_journey_and_observability(client):
    # 0. Observability probes & Prometheus metrics
    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.headers.get("X-Request-ID")

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "connected"

    # 1. Register user & create organization
    email = f"e2e-{uuid4().hex[:8]}@visionstudio.ai"
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "E2E Engineer", "email": email, "password": "password123"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    org = client.post("/api/v1/organizations", json={"name": "E2E Factory"}, headers=headers)
    assert org.status_code == 201
    org_id = org.json()["id"]

    # 2. Create project scoped to org
    proj = client.post(
        "/api/v1/projects",
        json={"name": "E2E Solar Inspector", "description": "Full pipeline test", "organization_id": org_id},
        headers=headers,
    )
    assert proj.status_code == 200
    project_id = proj.json()["id"]

    # 3. Import ZIP dataset containing 2 classes + 1 corrupt file + 1 duplicate
    red_img = _png((235, 30, 30))
    blue_img = _png((30, 40, 235))
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("hot_spot/h1.png", red_img)
        zf.writestr("hot_spot/h1_dup.png", red_img)
        zf.writestr("hot_spot/h2.png", _png((220, 40, 25)))
        zf.writestr("normal/n1.png", blue_img)
        zf.writestr("normal/n2.png", _png((25, 50, 220)))
        zf.writestr("normal/corrupt.png", b"broken-bytes")

    imp = client.post(
        f"/api/v1/projects/{project_id}/datasets/import?name=solar-v1",
        files=[("files", ("solar.zip", zbuf.getvalue(), "application/zip"))],
        headers=headers,
    )
    assert imp.status_code == 200
    ds_id = imp.json()["dataset"]["id"]

    # 4. Validate & auto-remediate dataset
    val = client.post(f"/api/v1/datasets/{ds_id}/validate", headers=headers)
    assert val.status_code == 200
    assert val.json()["corrupt_count"] == 1
    assert val.json()["duplicate_count"] == 1

    rem = client.post(
        f"/api/v1/datasets/{ds_id}/remediate",
        json={"remove_corrupt": True, "remove_duplicates": True, "rebalance_splits": True},
        headers=headers,
    )
    assert rem.status_code == 200
    assert rem.json()["removed_items"] == 2
    assert rem.json()["validation"]["corrupt_count"] == 0

    # 5. Auto-label dataset
    auto = client.post(
        f"/api/v1/datasets/{ds_id}/auto-label",
        json={"default_label": "panel", "confidence_threshold": 0.5},
        headers=headers,
    )
    assert auto.status_code == 200
    assert auto.json()["created_count"] == 4

    # 6. Augment dataset into v2
    aug = client.post(
        f"/api/v1/datasets/{ds_id}/augment",
        json={"resize_width": 64, "resize_height": 64, "horizontal_flip": True},
        headers=headers,
    )
    assert aug.status_code == 200
    aug_ds_id = aug.json()["id"]

    # 7. Pick model from Model Zoo & train
    zoo = client.get("/api/v1/model-zoo?task=classification")
    assert zoo.status_code == 200
    chosen = zoo.json()["models"][0]

    run = client.post(
        f"/api/v1/projects/{project_id}/trainings",
        json={
            "name": "e2e-train-run",
            "framework": chosen["framework"],
            "model": chosen["name"],
            "dataset_id": aug_ds_id,
            "epochs": 3,
        },
        headers=headers,
    )
    assert run.status_code == 200
    run_id = run.json()["id"]
    assert run.json()["status"] == "completed"

    # 8. Evaluate run automatically
    ev = client.post(f"/api/v1/trainings/{run_id}/evaluate", headers=headers)
    assert ev.status_code == 200
    assert ev.json()["accuracy"] == 1.0

    # 9. Register & export model
    model = client.post(
        "/api/v1/models",
        json={
            "project_id": project_id,
            "training_run_id": run_id,
            "name": "solar-classifier",
            "version": "1.0.0",
            "framework": chosen["framework"],
        },
        headers=headers,
    )
    assert model.status_code == 200
    model_id = model.json()["id"]

    exp = client.post(f"/api/v1/models/{model_id}/export", json={"format": "onnx"}, headers=headers)
    assert exp.status_code == 200

    # 10. Deploy & test live inference with an API key
    dep = client.post(
        "/api/v1/deployments",
        json={"project_id": project_id, "model_id": model_id, "name": "solar-prod", "environment": "production"},
        headers=headers,
    )
    assert dep.status_code == 200
    dep_id = dep.json()["id"]

    api_key = client.post("/api/v1/api-keys", json={"name": "solar-cam"}, headers=headers).json()["api_key"]
    infer = client.post(
        "/api/v1/inference",
        data={"deployment_id": str(dep_id)},
        files={"file": ("check.png", _png((240, 20, 20)), "image/png")},
        headers={"X-API-Key": api_key},
    )
    assert infer.status_code == 200
    assert infer.json()["predicted_label"] == "hot_spot"

    # 11. Consult AI Assistant
    advice = client.post(
        "/api/v1/assistant/advise",
        json={"project_id": project_id, "question": "Ready for production?"},
        headers=headers,
    )
    assert advice.status_code == 200
    assert len(advice.json()["recommendations"]) >= 1

    # 12. Verify Prometheus metrics output
    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    assert "vision_studio_http_requests_total" in metrics_res.text
