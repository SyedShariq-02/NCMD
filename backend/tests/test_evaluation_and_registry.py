"""Phase 11 tests: automated evaluation, confusion matrix, model registry, comparison, and export."""

from __future__ import annotations

import io
import zipfile

from PIL import Image


def _png(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color).save(buf, format="PNG")
    return buf.getvalue()


def test_auto_evaluation_confusion_matrix_model_comparison_and_export(client, auth_headers):
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as zf:
        zf.writestr("class_a/a1.png", _png((240, 20, 20)))
        zf.writestr("class_a/a2.png", _png((230, 30, 25)))
        zf.writestr("class_b/b1.png", _png((20, 30, 240)))
        zf.writestr("class_b/b2.png", _png((25, 40, 230)))

    ds_id = client.post(
        "/api/v1/projects/1/datasets/import?name=eval-ds",
        files=[("files", ("eval.zip", zbuf.getvalue(), "application/zip"))],
        headers=auth_headers,
    ).json()["dataset"]["id"]

    run_1 = client.post(
        "/api/v1/projects/1/trainings",
        json={"name": "eval-run-1", "framework": "PyTorch", "model": "ResNet-50", "dataset_id": ds_id, "epochs": 3},
        headers=auth_headers,
    ).json()
    run_2 = client.post(
        "/api/v1/projects/1/trainings",
        json={"name": "eval-run-2", "framework": "PyTorch", "model": "MobileNetV3", "dataset_id": ds_id, "epochs": 2},
        headers=auth_headers,
    ).json()

    ev = client.post(f"/api/v1/trainings/{run_1['id']}/evaluate", headers=auth_headers)
    assert ev.status_code == 200
    report = ev.json()
    assert report["evaluated_samples"] == 4
    assert report["accuracy"] == 1.0
    assert report["f1_score"] == 1.0
    assert report["fps"] > 0
    assert set(report["classes"]) == {"class_a", "class_b"}

    m1 = client.post(
        "/api/v1/models",
        json={"project_id": 1, "training_run_id": run_1["id"], "name": "detector-a", "version": "1.0.0"},
        headers=auth_headers,
    ).json()
    m2 = client.post(
        "/api/v1/models",
        json={"project_id": 1, "training_run_id": run_2["id"], "name": "detector-b", "version": "1.1.0"},
        headers=auth_headers,
    ).json()

    cmp_res = client.post(
        f"/api/v1/models/{m1['id']}/compare",
        json={"compare_with_model_id": m2["id"]},
        headers=auth_headers,
    )
    assert cmp_res.status_code == 200
    assert cmp_res.json()["recommended_model_id"] in {m1["id"], m2["id"]}

    exp = client.post(
        f"/api/v1/models/{m1['id']}/export",
        json={"format": "onnx"},
        headers=auth_headers,
    )
    assert exp.status_code == 200
    assert exp.json()["status"] == "exported"
    assert exp.json()["export_uri"].startswith("local://exports/")
