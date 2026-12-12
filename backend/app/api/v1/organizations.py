"""Organization and team member endpoints."""

from __future__ import annotations

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationMemberInvite,
    OrganizationMemberRoleUpdate,
)
from app.services import organization_service

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("")
def list_organizations(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[dict[str, object]]:
    return organization_service.list_user_organizations(
        session,
        current_user,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return organization_service.create_organization(session, current_user, payload)


@router.get("/{organization_id}/members")
def list_members(
    organization_id: int,
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
) -> list[dict[str, object]]:
    return organization_service.list_organization_members(
        session,
        organization_id,
        current_user,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post("/{organization_id}/members", status_code=status.HTTP_201_CREATED)
def invite_member(
    organization_id: int,
    payload: OrganizationMemberInvite,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return organization_service.invite_member(session, organization_id, current_user, payload)


@router.put("/{organization_id}/members/{user_id}")
def update_member_role(
    organization_id: int,
    user_id: int,
    payload: OrganizationMemberRoleUpdate,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return organization_service.update_member_role(
        session,
        organization_id,
        user_id,
        current_user,
        payload,
    )
