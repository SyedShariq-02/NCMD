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


def test_dashboard_returns_project_summary():
    token = login_token()
    response = client.get("/api/v1/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total_projects"] >= 1
    assert payload["active_training_runs"] >= 0
    assert len(payload["recent_projects"]) >= 1


def test_projects_and_datasets_crud_flow():
    token = login_token()
    create_project = client.post(
        "/api/v1/projects",
        json={"name": "Factory Inspection", "description": "Quality control vision project"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert create_project.status_code == 200
    project = create_project.json()
    assert project["name"] == "Factory Inspection"

    create_dataset = client.post(
        f"/api/v1/projects/{project['id']}/datasets",
        json={"name": "train-set", "source": "local upload"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert create_dataset.status_code == 200
    dataset = create_dataset.json()
    assert dataset["project_id"] == project["id"]

    list_datasets = client.get(
        f"/api/v1/projects/{project['id']}/datasets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_datasets.status_code == 200
    payload = list_datasets.json()
    assert len(payload) >= 1
