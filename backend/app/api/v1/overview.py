"""Overview and dashboard endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.services import project_service

router = APIRouter(tags=["overview"])


@router.get("/overview")
def overview() -> dict[str, object]:
    return {
        "product": "AI Vision Studio",
        "status": "ready",
        "modules": [
            "projects",
            "datasets",
            "training",
            "evaluation",
            "deployment",
        ],
    }


@router.get("/dashboard")
def dashboard(
    current_user: CurrentUser,
    session: SessionDep,
    organization_id: int | None = None,
) -> dict[str, object]:
    return project_service.get_dashboard_summary(
        session,
        organization_id=organization_id,
        user=current_user,
    )
