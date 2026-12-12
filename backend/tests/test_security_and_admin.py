"""Phase 14 tests: security headers, API keys, audit logs, admin RBAC, and rate limiting."""

from __future__ import annotations

import io
from uuid import uuid4

from PIL import Image

from app.core.middleware import rate_limiter


def _png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), (200, 30, 30)).save(buf, format="PNG")
    return buf.getvalue()


def test_security_headers_api_key_inference_and_admin_console(client, auth_headers):
    # Security headers present on API responses
    ov = client.get("/api/v1/overview")
    assert ov.status_code == 200
    assert ov.headers["X-Content-Type-Options"] == "nosniff"
    assert ov.headers["X-Frame-Options"] == "DENY"

    # Admin overview accessible by seeded admin demo user
    admin_ov = client.get("/api/v1/admin/overview", headers=auth_headers)
    assert admin_ov.status_code == 200
    assert admin_ov.json()["total_users"] >= 1

    # Non-admin newly registered user is blocked with 403
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Regular User",
            "email": f"reg-{uuid4().hex[:6]}@visionstudio.ai",
            "password": "password123",
        },
    )
    user_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    denied = client.get("/api/v1/admin/overview", headers=user_headers)
    assert denied.status_code == 403
    assert denied.json()["code"] == "FORBIDDEN"

    # Create API key and call /inference using X-API-Key (no Bearer token!)
    key_res = client.post("/api/v1/api-keys", json={"name": "edge-device"}, headers=auth_headers)
    assert key_res.status_code == 201
    raw_key = key_res.json()["api_key"]
    key_id = key_res.json()["id"]

    dep_id = client.get("/api/v1/deployments", headers=auth_headers).json()[0]["id"]
    infer = client.post(
        "/api/v1/inference",
        data={"deployment_id": str(dep_id)},
        files={"file": ("sample.png", _png(), "image/png")},
        headers={"X-API-Key": raw_key},
    )
    assert infer.status_code == 200
    assert "predicted_label" in infer.json()

    # Revoke API key -> rejected with 401
    revoked = client.delete(f"/api/v1/api-keys/{key_id}", headers=auth_headers)
    assert revoked.status_code == 200
    infer_revoked = client.post(
        "/api/v1/inference",
        data={"deployment_id": str(dep_id)},
        files={"file": ("sample.png", _png(), "image/png")},
        headers={"X-API-Key": raw_key},
    )
    assert infer_revoked.status_code == 401

    # Audit log recorded mutations
    audits = client.get("/api/v1/admin/audit-logs", headers=auth_headers)
    assert audits.status_code == 200
    assert len(audits.json()) >= 1


def test_rate_limiter_returns_429_when_exceeded(client):
    prev_limit = rate_limiter.limit_per_minute
    try:
        rate_limiter.reset()
        rate_limiter.limit_per_minute = 2
        assert client.get("/api/v1/overview").status_code == 200
        assert client.get("/api/v1/overview").status_code == 200
        blocked = client.get("/api/v1/overview")
        assert blocked.status_code == 429
        assert blocked.json()["code"] == "RATE_LIMITED"
    finally:
        rate_limiter.limit_per_minute = prev_limit
        rate_limiter.reset()
