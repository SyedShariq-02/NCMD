"""Training run, epoch metrics, and log models."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.project import Project


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TrainingRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    dataset_id: Optional[int] = Field(default=None, foreign_key="dataset.id")
    name: str
    framework: str
    model: str
    status: str = "completed"
    epochs: int = Field(default=5)
    current_epoch: int = Field(default=0)
    config_json: str = Field(default="{}")
    artifact_uri: str = Field(default="")
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)

    project: Optional["Project"] = Relationship(back_populates="training_runs_rel")


class RunMetric(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    training_run_id: int = Field(foreign_key="trainingrun.id", index=True)
    epoch: int
    loss: float
    accuracy: float
    map_score: float = Field(default=0.0)
    eta_seconds: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=_utc_now)


class TrainingLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    training_run_id: int = Field(foreign_key="trainingrun.id", index=True)
    level: str = Field(default="INFO")
    message: str
    created_at: datetime = Field(default_factory=_utc_now)
