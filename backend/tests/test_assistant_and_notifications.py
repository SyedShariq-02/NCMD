"""Phase 13 tests: context-aware AI Assistant and workspace notifications."""

from __future__ import annotations


def test_assistant_recommendations_and_notifications_inbox(client, auth_headers):
    # Trigger a training run -> automatically emits a notification
    run = client.post(
        "/api/v1/projects/1/trainings",
        json={"name": "notif-run", "framework": "PyTorch", "model": "ResNet-50", "epochs": 2},
        headers=auth_headers,
    )
    assert run.status_code == 200

    advice = client.post(
        "/api/v1/assistant/advise",
        json={"project_id": 1, "question": "Which object detection model fits best?"},
        headers=auth_headers,
    )
    assert advice.status_code == 200
    payload = advice.json()
    assert payload["recommended_model"] in {"YOLOv8 Nano", "RT-DETR Large"}
    assert len(payload["recommendations"]) >= 2

    notifs = client.get("/api/v1/notifications", headers=auth_headers)
    assert notifs.status_code == 200
    items = notifs.json()
    assert len(items) >= 1
    first_id = items[0]["id"]

    marked = client.post(f"/api/v1/notifications/{first_id}/read", headers=auth_headers)
    assert marked.status_code == 200
    assert marked.json()["is_read"] is True
