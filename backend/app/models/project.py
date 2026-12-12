"""Project workspace model."""

from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.dataset import Dataset
    from app.models.deployment import Deployment
    from app.models.evaluation import Evaluation
    from app.models.training import TrainingRun


class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    organization_id: Optional[int] = Field(default=None, foreign_key="organization.id", index=True)
    name: str
    description: str = ""
    status: str = "active"
    datasets: int = 0
    training_runs: int = 0

    datasets_rel: List["Dataset"] = Relationship(back_populates="project")
    training_runs_rel: List["TrainingRun"] = Relationship(back_populates="project")
    evaluations_rel: List["Evaluation"] = Relationship(back_populates="project")
    deployments_rel: List["Deployment"] = Relationship(back_populates="project")
