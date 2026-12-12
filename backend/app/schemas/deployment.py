"""Deployment and inference API schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class DeploymentCreate(BaseModel):
    name: str
    environment: str
    model_id: Optional[int] = None
    replicas: int = 1


class InferencePayload(BaseModel):
    deployment_id: int
    input_uri: str
