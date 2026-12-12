"""Phase 10 tests: SSE training telemetry stream, hardware endpoint, and monitor UI asset."""

from __future__ import annotations

import json


def test_sse_training_telemetry_stream_and_hardware_snapshot(client, auth_headers):
    hw = client.get("/api/v1/system/hardware", headers=auth_headers)
    assert hw.status_code == 200
    assert hw.json()["cpu_count"] >= 1
    assert hw.json()["device"] in {"cpu", "cuda", "mps"}

    run = client.post(
        "/api/v1/projects/1/trainings",
        json={"name": "telemetry-run", "framework": "PyTorch", "model": "MobileNetV3 Small", "epochs": 3},
        headers=auth_headers,
    ).json()

    stream = client.get(f"/api/v1/trainings/{run['id']}/stream", headers=auth_headers)
    assert stream.status_code == 200
    assert "text/event-stream" in stream.headers["content-type"]
    data_lines = [line[len("data: ") :] for line in stream.text.splitlines() if line.startswith("data: ")]
    assert len(data_lines) >= 1
    payload = json.loads(data_lines[-1])
    assert payload["run_id"] == run["id"]
    assert payload["status"] == "completed"
    assert len(payload["metrics"]) == 3
    assert payload["hardware"]["cpu_count"] >= 1

    asset = client.get("/assets/js/training_monitor.js")
    assert asset.status_code == 200
    assert "refreshTrainingMonitor" in asset.text
