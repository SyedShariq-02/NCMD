"""Model deployment model."""

from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.project import Project


class Deployment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id", index=True)
    model_id: Optional[int] = Field(default=None, foreign_key="registeredmodel.id")
    previous_model_id: Optional[int] = Field(default=None)
    name: str
    environment: str
    version: str = Field(default="1.0.0")
    status: str = "active"
    replicas: int = Field(default=1)
    request_count: int = Field(default=0)
    avg_latency_ms: float = Field(default=0.0)

    project: Optional["Project"] = Relationship(back_populates="deployments_rel")
