"""Background task queue hooks ready for Celery + Redis integration."""

from __future__ import annotations

from app.workers.pipeline import TrainingJobSpec, ValidationReport, validate_dataset_stub


def enqueue_dataset_validation(dataset_id: int, item_count: int) -> ValidationReport:
    """Execute dataset validation synchronously in MVP; swap for Celery task in Phase 2."""
    return validate_dataset_stub(dataset_id=dataset_id, item_count=item_count)


def enqueue_training_job(spec: TrainingJobSpec) -> dict[str, object]:
    """Queue a training run; returns deterministic metadata in local starter mode."""
    return {
        "queued": True,
        "framework": spec.framework,
        "model": spec.model,
        "epochs": spec.epochs,
        "batch_size": spec.batch_size,
    }
