"""AI Assistant advisory endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import CurrentUser, SessionDep
from app.services import assistant_service

router = APIRouter(prefix="/assistant", tags=["assistant"])


class AssistantAdvisePayload(BaseModel):
    project_id: int
    question: str = ""
    task: Optional[str] = None


@router.post("/advise")
def advise_project(
    payload: AssistantAdvisePayload,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict[str, object]:
    return assistant_service.advise_on_project(
        session,
        project_id=payload.project_id,
        question=payload.question,
        task_hint=payload.task,
    )
