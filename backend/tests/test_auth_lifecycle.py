"""Phase 1 tests: auth lifecycle, error envelope, pagination, and dashboard active-run counts."""

from __future__ import annotations

from uuid import uuid4


def test_register_duplicate_conflict_and_error_envelope(client):
    email = f"user-{uuid4().hex[:8]}@visionstudio.ai"
    created = client.post(
        "/api/v1/auth/register",
        json={"name": "New Builder", "email": email, "password": "password123"},
    )
    assert created.status_code == 201
    payload = created.json()
    assert payload["access_token"]
    assert payload["refresh_token"]
    assert payload["user"]["email"] == email

    duplicate = client.post(
        "/api/v1/auth/register",
        json={"name": "New Builder", "email": email, "password": "password123"},
    )
    assert duplicate.status_code == 409
    err = duplicate.json()
    assert err["code"] == "CONFLICT"
    assert "already registered" in err["message"].lower()
    assert err["detail"] == err["message"]


def test_refresh_token_rotation_and_reuse_rejection(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "demo@visionstudio.ai", "password": "password123"},
    )
    assert login.status_code == 200
    original_refresh = login.json()["refresh_token"]
    assert original_refresh

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_refresh},
    )
    assert refreshed.status_code == 200
    new_payload = refreshed.json()
    assert new_payload["access_token"]
    assert new_payload["refresh_token"]
    assert new_payload["refresh_token"] != original_refresh

    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": original_refresh},
    )
    assert reused.status_code == 401
    assert reused.json()["code"] == "UNAUTHORIZED"


def test_logout_revokes_access_and_refresh_tokens(client):
    email = f"logout-{uuid4().hex[:8]}@visionstudio.ai"
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Logout Tester", "email": email, "password": "password123"},
    )
    assert reg.status_code == 201
    access_token = reg.json()["access_token"]
    refresh_token = reg.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    me_before = client.get("/api/v1/users/me", headers=headers)
    assert me_before.status_code == 200

    logged_out = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
        headers=headers,
    )
    assert logged_out.status_code == 200
    assert logged_out.json()["status"] == "logged_out"

    me_after = client.get("/api/v1/users/me", headers=headers)
    assert me_after.status_code == 401
    assert me_after.json()["code"] == "UNAUTHORIZED"

    refresh_after = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_after.status_code == 401


def test_validation_error_uses_standardized_envelope(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Short Pass", "email": "short@visionstudio.ai", "password": "123"},
    )
    assert response.status_code == 422
    err = response.json()
    assert err["code"] == "VALIDATION_ERROR"
    assert err["message"] == "Validation error"
    assert isinstance(err["details"], list) and len(err["details"]) >= 1


def test_projects_pagination_and_dashboard_active_runs_count(client, auth_headers):
    for idx in range(2):
        res = client.post(
            "/api/v1/projects",
            json={"name": f"Paginated Project {idx}", "description": "Testing pagination"},
            headers=auth_headers,
        )
        assert res.status_code == 200

    page_1 = client.get("/api/v1/projects?limit=2&offset=0", headers=auth_headers)
    assert page_1.status_code == 200
    assert len(page_1.json()) == 2

    page_2 = client.get("/api/v1/projects?limit=1&offset=1", headers=auth_headers)
    assert page_2.status_code == 200
    assert len(page_2.json()) == 1
    assert page_2.json()[0]["id"] == page_1.json()[1]["id"]

    dashboard = client.get("/api/v1/dashboard", headers=auth_headers)
    assert dashboard.status_code == 200
    summary = dashboard.json()
    # Seeded & starter runs have status="completed", so active_training_runs must be 0.
    assert summary["active_training_runs"] == 0
    assert summary["total_training_runs"] >= 1
