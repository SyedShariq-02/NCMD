"""Phase 9 tests: real vision training, checkpoint artifacts, metrics, logs, and async lifecycle."""

from __future__ import annotations

import io
import json
import time
import zipfile

from PIL import Image


def _png(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(buf, format="PNG")
    return buf.getvalue()


def test_real_vision_training_saves_checkpoint_metrics_and_logs(client, auth_headers):
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("red_defect/r1.png", _png((230, 20, 20)))
        zf.writestr("red_defect/r2.png", _png((215, 35, 30)))
        zf.writestr("green_ok/g1.png", _png((20, 220, 40)))
        zf.writestr("green_ok/g2.png", _png((30, 205, 50)))

    imp = client.post(
        "/api/v1/projects/1/datasets/import?name=color-classes",
        files=[("files", ("classes.zip", zbuf.getvalue(), "application/zip"))],
        headers=auth_headers,
    )
    assert imp.status_code == 200
    ds_id = imp.json()["dataset"]["id"]

    run_res = client.post(
        "/api/v1/projects/1/trainings",
        json={
            "name": "real-vision-run",
            "framework": "PyTorch",
            "model": "ResNet-50",
            "dataset_id": ds_id,
            "epochs": 4,
            "async_execution": False,
        },
        headers=auth_headers,
    )
    assert run_res.status_code == 200
    run = run_res.json()
    assert run["status"] == "completed"
    assert run["current_epoch"] == 4
    assert run["artifact_uri"].startswith("local://runs/")

    metrics = client.get(f"/api/v1/trainings/{run['id']}/metrics", headers=auth_headers)
    assert metrics.status_code == 200
    assert len(metrics.json()) == 4
    assert metrics.json()[-1]["accuracy"] >= 0.75

    logs = client.get(f"/api/v1/trainings/{run['id']}/logs", headers=auth_headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 6

    artifact_res = client.get(f"/api/v1/trainings/{run['id']}/artifact", headers=auth_headers)
    assert artifact_res.status_code == 200
    artifact = json.loads(artifact_res.content.decode("utf-8"))
    assert set(artifact["classes"]) == {"green_ok", "red_defect"}
    assert artifact["trained_samples"] == 4


def test_async_training_pause_resume_and_stop(client, auth_headers):
    run_res = client.post(
        "/api/v1/projects/1/trainings",
        json={
            "name": "async-control-run",
            "framework": "PyTorch",
            "model": "YOLOv8 Nano",
            "epochs": 25,
            "async_execution": True,
        },
        headers=auth_headers,
    )
    assert run_res.status_code == 200
    run_id = run_res.json()["id"]

    # Pause -> Resume -> Stop
    paused = client.post(f"/api/v1/trainings/{run_id}/pause", headers=auth_headers)
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    resumed = client.post(f"/api/v1/trainings/{run_id}/resume", headers=auth_headers)
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "running"

    stopped = client.post(f"/api/v1/trainings/{run_id}/stop", headers=auth_headers)
    assert stopped.status_code == 200
    assert stopped.json()["status"] == "stopped"
    time.sleep(0.15)
