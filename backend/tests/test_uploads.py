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


def test_upload_dataset_returns_ingestion_summary():
    token = login_token()
    files = {"files": ("sample.jpg", b"fake-image-data", "image/jpeg")}
    response = client.post(
        "/api/v1/projects/1/datasets/upload",
        files=files,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["uploaded_count"] == 1
    assert payload["status"] == "uploaded"
