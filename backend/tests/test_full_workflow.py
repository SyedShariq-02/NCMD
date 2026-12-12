from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def login_token():
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "demo@visionstudio.ai", "password": "password123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_full_workflow_for_project_training_evaluation_and_deployment():
    token = login_token()

    project = client.post(
        "/api/v1/projects",
        json={"name": "Warehouse Vision", "description": "Inventory monitoring"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert project.status_code == 200
    project_id = project.json()["id"]

    upload = client.post(
        f"/api/v1/projects/{project_id}/datasets/upload",
        files={"files": ("sample.jpg", b"image-data", "image/jpeg")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert upload.status_code == 200

    train = client.post(
        f"/api/v1/projects/{project_id}/training-runs",
        json={"name": "run-001", "framework": "PyTorch", "model": "YOLOv8"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert train.status_code == 200
    assert train.json()["status"] == "completed"

    evaluation = client.post(
        f"/api/v1/projects/{project_id}/evaluation",
        json={"metric": "mAP", "score": 0.91},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert evaluation.status_code == 200
    assert evaluation.json()["score"] >= 0.9

    deployment = client.post(
        f"/api/v1/projects/{project_id}/deployments",
        json={"name": "warehouse-api", "environment": "production"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert deployment.status_code == 200
    assert deployment.json()["status"] == "active"
