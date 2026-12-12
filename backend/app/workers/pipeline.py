"""AI pipeline stage abstractions aligned with AI_PIPELINE.md.

Provides clean extension points for:
- Data ingestion & split partitioning
- Dataset validation (missing labels, duplicates, corrupt files, class balance)
- Annotation & auto-labeling (SAM / GroundingDINO)
- Model training execution (PyTorch, Ultralytics, ONNX, etc.)
- Artifact export (PyTorch, ONNX, TensorRT, TFLite, CoreML, OpenVINO)
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ValidationReport:
    dataset_id: int
    total_items: int
    issues: list[str] = field(default_factory=list)
    passed: bool = True


@dataclass
class TrainingJobSpec:
    project_id: int
    dataset_id: int | None
    framework: str
    model: str
    epochs: int = 50
    batch_size: int = 16
    learning_rate: float = 0.001
    mixed_precision: bool = True


def validate_dataset_stub(dataset_id: int, item_count: int) -> ValidationReport:
    """Placeholder validator ready to be backed by OpenCV/Pillow integrity checks."""
    issues = [] if item_count > 0 else ["Dataset has no items yet."]
    return ValidationReport(dataset_id=dataset_id, total_items=item_count, issues=issues, passed=not issues)
