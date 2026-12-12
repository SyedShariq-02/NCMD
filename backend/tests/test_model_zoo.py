"""Phase 8 tests: Model Zoo catalog, task filtering, presets, and wizard asset serving."""

from __future__ import annotations


def test_model_zoo_catalog_filtering_and_presets(client):
    full = client.get("/api/v1/model-zoo")
    assert full.status_code == 200
    payload = full.json()
    assert payload["count"] >= 8
    assert {"basic", "advanced", "expert"}.issubset(payload["presets"].keys())

    det = client.get("/api/v1/model-zoo?task=detection")
    assert det.status_code == 200
    assert det.json()["count"] >= 2
    assert all(m["task"] == "detection" for m in det.json()["models"])

    presets = client.get("/api/v1/model-zoo/presets")
    assert presets.status_code == 200
    assert presets.json()["expert"]["epochs"] > presets.json()["basic"]["epochs"]

    wizard_asset = client.get("/assets/js/wizard.js")
    assert wizard_asset.status_code == 200
    assert "initWizard" in wizard_asset.text
