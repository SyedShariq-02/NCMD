"""Evaluation metric and model registry models."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.project import Project


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Evaluation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    training_run_id: Optional[int] = Field(default=None, foreign_key="trainingrun.id")
    metric: str
    score: float

    project: Optional["Project"] = Relationship(back_populates="evaluations_rel")


class RegisteredModel(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    training_run_id: Optional[int] = Field(default=None, foreign_key="trainingrun.id")
    name: str
    version: str = Field(default="1.0.0")
    framework: str = Field(default="PyTorch")
    artifact_uri: str = Field(default="")
    status: str = Field(default="registered")
    created_at: datetime = Field(default_factory=_utc_now)
