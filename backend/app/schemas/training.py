"""Training run API schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class TrainingRunCreate(BaseModel):
    name: str
    framework: str
    model: str
    dataset_id: Optional[int] = None
    epochs: int = Field(default=5, ge=1, le=200)
    config_json: str = "{}"
    async_execution: bool = False
