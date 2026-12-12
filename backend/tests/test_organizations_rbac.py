"""Phase 2 tests: Organizations, team memberships, org-scoped projects, and RBAC."""

from __future__ import annotations

from uuid import uuid4


def _register(client, name: str) -> tuple[dict, dict[str, str]]:
    email = f"{name.lower().replace(' ', '-')}-{uuid4().hex[:6]}@visionstudio.ai"
    res = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    payload = res.json()
    return payload["user"], {"Authorization": f"Bearer {payload['access_token']}"}


def test_organization_lifecycle_and_rbac_enforcement(client):
    owner, owner_headers = _register(client, "Org Owner")
    teammate, teammate_headers = _register(client, "Team Viewer")
    outsider, outsider_headers = _register(client, "Outsider")

    # Owner creates a new organization
    created = client.post(
        "/api/v1/organizations",
        json={"name": "Robotics Lab"},
        headers=owner_headers,
    )
    assert created.status_code == 201
    org = created.json()
    assert org["role"] == "owner"
    org_id = org["id"]

    # Outsider cannot list members or scope projects to this org
    denied_members = client.get(f"/api/v1/organizations/{org_id}/members", headers=outsider_headers)
    assert denied_members.status_code == 403
    assert denied_members.json()["code"] == "FORBIDDEN"

    # Owner invites teammate as viewer
    invited = client.post(
        f"/api/v1/organizations/{org_id}/members",
        json={"email": teammate["email"], "role": "viewer"},
        headers=owner_headers,
    )
    assert invited.status_code == 201
    assert invited.json()["role"] == "viewer"

    # Viewer can read members, but cannot create a project in that org
    members = client.get(f"/api/v1/organizations/{org_id}/members", headers=teammate_headers)
    assert members.status_code == 200
    assert len(members.json()) == 2

    viewer_create = client.post(
        "/api/v1/projects",
        json={"name": "Blocked Project", "organization_id": org_id},
        headers=teammate_headers,
    )
    assert viewer_create.status_code == 403

    # Owner promotes viewer -> member; now member can create a project
    promoted = client.put(
        f"/api/v1/organizations/{org_id}/members/{teammate['id']}",
        json={"role": "member"},
        headers=owner_headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "member"

    allowed_create = client.post(
        "/api/v1/projects",
        json={"name": "Lab Vision", "organization_id": org_id},
        headers=teammate_headers,
    )
    assert allowed_create.status_code == 200
    assert allowed_create.json()["organization_id"] == org_id

    # Sole owner cannot be demoted
    demote_owner = client.put(
        f"/api/v1/organizations/{org_id}/members/{owner['id']}",
        json={"role": "admin"},
        headers=owner_headers,
    )
    assert demote_owner.status_code == 400
    assert demote_owner.json()["code"] == "BAD_REQUEST"
