"""Training run model."""

from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.project import Project


class TrainingRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    dataset_id: Optional[int] = Field(default=None, foreign_key="dataset.id")
    name: str
    framework: str
    model: str
    status: str = "completed"
    config_json: str = Field(default="{}")
    artifact_uri: str = Field(default="")

    project: Optional["Project"] = Relationship(back_populates="training_runs_rel")
