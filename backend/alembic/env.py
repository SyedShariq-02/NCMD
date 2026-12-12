"""Alembic migration environment configured for AI Vision Studio SQLModel metadata."""

from __future__ import annotations

from sqlmodel import SQLModel

from app.core.config import settings
from app.models import (  # noqa: F401
    Annotation,
    ApiKey,
    AuditLog,
    Dataset,
    DatasetItem,
    DatasetValidationRecord,
    Deployment,
    Evaluation,
    LabelSchema,
    Notification,
    Organization,
    OrganizationMember,
    Project,
    RefreshToken,
    RegisteredModel,
    RevokedAccessToken,
    RunMetric,
    TrainingLog,
    TrainingRun,
    User,
)

target_metadata = SQLModel.metadata
database_url = settings.database_url
