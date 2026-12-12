"""Organization, workspace membership, and RBAC service."""

from __future__ import annotations

import re
from typing import Optional

from fastapi import HTTPException, status
from sqlmodel import Session, select

from app.models.user import Organization, OrganizationMember, User
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationMemberInvite,
    OrganizationMemberRoleUpdate,
)

ROLE_HIERARCHY: dict[str, int] = {
    "viewer": 1,
    "member": 2,
    "admin": 3,
    "owner": 4,
}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "workspace"


def _unique_slug(session: Session, desired: str) -> str:
    base = _slugify(desired)
    candidate = base
    suffix = 1
    while session.exec(select(Organization).where(Organization.slug == candidate)).first():
        suffix += 1
        candidate = f"{base}-{suffix}"
    return candidate


def get_organization_or_404(session: Session, org_id: int) -> Organization:
    org = session.get(Organization, org_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return org


def get_membership(session: Session, org_id: int, user_id: int) -> Optional[OrganizationMember]:
    return session.exec(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id,
        )
    ).first()


def require_org_role(
    session: Session,
    org_id: int,
    user: User,
    min_role: str = "viewer",
) -> OrganizationMember:
    get_organization_or_404(session, org_id)
    membership = get_membership(session, org_id, user.id)
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization",
        )
    if ROLE_HIERARCHY.get(membership.role, 0) < ROLE_HIERARCHY.get(min_role, 0):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Requires at least '{min_role}' role in this organization",
        )
    return membership


def ensure_personal_organization(session: Session, user: User) -> Organization:
    existing_member = session.exec(
        select(OrganizationMember).where(OrganizationMember.user_id == user.id)
    ).first()
    if existing_member:
        org = session.get(Organization, existing_member.organization_id)
        if org:
            return org

    org = Organization(
        name=f"{user.name}'s Workspace",
        slug=_unique_slug(session, f"{user.name}-workspace"),
        owner_id=user.id,
        plan_type="free",
    )
    session.add(org)
    session.commit()
    session.refresh(org)

    session.add(OrganizationMember(organization_id=org.id, user_id=user.id, role="owner"))
    session.commit()
    return org


def list_user_organizations(
    session: Session,
    user: User,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, object]]:
    memberships = session.exec(
        select(OrganizationMember)
        .where(OrganizationMember.user_id == user.id)
        .offset(offset)
        .limit(limit)
    ).all()
    results: list[dict[str, object]] = []
    for membership in memberships:
        org = session.get(Organization, membership.organization_id)
        if not org:
            continue
        member_count = len(
            session.exec(
                select(OrganizationMember).where(
                    OrganizationMember.organization_id == org.id
                )
            ).all()
        )
        results.append(
            {
                "id": org.id,
                "name": org.name,
                "slug": org.slug,
                "owner_id": org.owner_id,
                "plan_type": org.plan_type,
                "role": membership.role,
                "member_count": member_count,
                "created_at": org.created_at.isoformat(),
            }
        )
    return results


def create_organization(
    session: Session,
    user: User,
    payload: OrganizationCreate,
) -> dict[str, object]:
    slug = _unique_slug(session, payload.slug or payload.name)
    org = Organization(
        name=payload.name,
        slug=slug,
        owner_id=user.id,
        plan_type=payload.plan_type,
    )
    session.add(org)
    session.commit()
    session.refresh(org)

    session.add(OrganizationMember(organization_id=org.id, user_id=user.id, role="owner"))
    session.commit()
    return {
        "id": org.id,
        "name": org.name,
        "slug": org.slug,
        "owner_id": org.owner_id,
        "plan_type": org.plan_type,
        "role": "owner",
        "member_count": 1,
        "created_at": org.created_at.isoformat(),
    }


def list_organization_members(
    session: Session,
    org_id: int,
    actor: User,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, object]]:
    require_org_role(session, org_id, actor, min_role="viewer")
    memberships = session.exec(
        select(OrganizationMember)
        .where(OrganizationMember.organization_id == org_id)
        .offset(offset)
        .limit(limit)
    ).all()
    items: list[dict[str, object]] = []
    for membership in memberships:
        user = session.get(User, membership.user_id)
        if not user:
            continue
        items.append(
            {
                "user_id": user.id,
                "email": user.email,
                "name": user.name,
                "role": membership.role,
                "joined_at": membership.created_at.isoformat(),
            }
        )
    return items


def invite_member(
    session: Session,
    org_id: int,
    actor: User,
    payload: OrganizationMemberInvite,
) -> dict[str, object]:
    require_org_role(session, org_id, actor, min_role="admin")
    target = session.exec(select(User).where(User.email == payload.email)).first()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invited user email is not registered",
        )
    existing = get_membership(session, org_id, target.id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this organization",
        )

    membership = OrganizationMember(
        organization_id=org_id,
        user_id=target.id,
        role=payload.role,
    )
    session.add(membership)
    session.commit()
    session.refresh(membership)
    return {
        "user_id": target.id,
        "email": target.email,
        "name": target.name,
        "role": membership.role,
        "joined_at": membership.created_at.isoformat(),
    }


def update_member_role(
    session: Session,
    org_id: int,
    target_user_id: int,
    actor: User,
    payload: OrganizationMemberRoleUpdate,
) -> dict[str, object]:
    require_org_role(session, org_id, actor, min_role="admin")
    membership = get_membership(session, org_id, target_user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="Organization member not found")

    if membership.role == "owner" and payload.role != "owner":
        owners = session.exec(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.role == "owner",
            )
        ).all()
        if len(owners) <= 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot demote the sole owner of an organization",
            )

    membership.role = payload.role
    session.add(membership)
    session.commit()
    session.refresh(membership)

    target = session.get(User, target_user_id)
    return {
        "user_id": target_user_id,
        "email": target.email if target else "",
        "name": target.name if target else "",
        "role": membership.role,
        "joined_at": membership.created_at.isoformat(),
    }
