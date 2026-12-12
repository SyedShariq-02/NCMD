"""Project CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, PaginationDep, SessionDep
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[Project])
def list_projects(
    current_user: CurrentUser,
    session: SessionDep,
    pagination: PaginationDep,
    organization_id: int | None = None,
) -> list[Project]:
    return project_service.list_projects(
        session,
        limit=pagination.limit,
        offset=pagination.offset,
        organization_id=organization_id,
        user=current_user,
    )


@router.post("", response_model=Project)
def create_project(
    payload: ProjectCreate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Project:
    return project_service.create_project(session, payload, user=current_user)


@router.get("/{project_id}", response_model=Project)
def get_project(
    project_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> Project:
    return project_service.get_project_or_404(session, project_id)


@router.put("/{project_id}", response_model=Project)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: CurrentUser,
    session: SessionDep,
) -> Project:
    return project_service.update_project(session, project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    current_user: CurrentUser,
    session: SessionDep,
) -> Response:
    project_service.delete_project(session, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
