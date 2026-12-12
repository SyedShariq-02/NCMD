"""Dataset and annotation API schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class DatasetCreate(BaseModel):
    name: str
    source: str
    format: str = "image"


class AnnotationCreate(BaseModel):
    item_id: Optional[int] = None
    label: str
    geometry_type: str = "bbox"
    coordinates_json: str = "{}"
