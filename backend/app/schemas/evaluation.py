"""Evaluation and model registry API schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class EvaluationCreate(BaseModel):
    metric: str
    score: float
    training_run_id: Optional[int] = None


class ModelRegisterCreate(BaseModel):
    project_id: int
    training_run_id: Optional[int] = None
    name: str
    version: str = "1.0.0"
    framework: str = "PyTorch"
    artifact_uri: str = ""
