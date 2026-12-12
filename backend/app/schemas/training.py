"""Training run API schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class TrainingRunCreate(BaseModel):
    name: str
    framework: str
    model: str
    dataset_id: Optional[int] = None
    config_json: str = "{}"
