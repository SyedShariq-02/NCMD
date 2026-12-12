"""Model deployment model."""

from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.project import Project


class Deployment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    model_id: Optional[int] = Field(default=None, foreign_key="registeredmodel.id")
    name: str
    environment: str
    status: str = "active"
    replicas: int = Field(default=1)

    project: Optional["Project"] = Relationship(back_populates="deployments_rel")
