from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_token_for_registered_user():
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "demo@visionstudio.ai", "password": "password123"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["access_token"]
    assert payload["token_type"] == "bearer"
    assert payload["user"]["email"] == "demo@visionstudio.ai"
