"""Background training job runner supporting pause, resume, stop, and real artifact persistence."""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Session, select

from app.core.database import engine
from app.models.dataset import Annotation, DatasetItem
from app.models.training import RunMetric, TrainingLog, TrainingRun
from app.services.storage_service import storage
from app.workers.trainer import (
    extract_image_features,
    fit_centroid_vision_model,
    serialize_artifact,
)


class _RunControl:
    def __init__(self) -> None:
        self.pause_event = threading.Event()
        self.pause_event.set()  # set = running, cleared = paused
        self.stop_event = threading.Event()


_ACTIVE_CONTROLS: dict[int, _RunControl] = {}
_LOCK = threading.Lock()


def _collect_dataset_samples(session: Session, dataset_id: Optional[int]) -> list[tuple[list[float], str]]:
    if not dataset_id:
        return []
    items = list(session.exec(select(DatasetItem).where(DatasetItem.dataset_id == dataset_id)).all())
    anns = list(session.exec(select(Annotation).where(Annotation.dataset_id == dataset_id)).all())
    ann_label_by_item: dict[int, str] = {}
    for ann in anns:
        if ann.item_id is not None and ann.item_id not in ann_label_by_item:
            ann_label_by_item[ann.item_id] = ann.label

    samples: list[tuple[list[float], str]] = []
    for item in items:
        label = ann_label_by_item.get(item.id) or item.label_hint
        if not label or not item.storage_uri:
            continue
        try:
            raw = storage.read_bytes(item.storage_uri)
            samples.append((extract_image_features(raw), label))
        except OSError:
            continue
    return samples


def execute_training_run(run_id: int, step_delay_seconds: float = 0.0) -> None:
    """Execute a training run (synchronously or inside a background worker thread)."""
    control = _RunControl()
    with _LOCK:
        _ACTIVE_CONTROLS[run_id] = control

    try:
        with Session(engine) as session:
            run = session.get(TrainingRun, run_id)
            if not run:
                return
            run.status = "running"
            run.started_at = datetime.now(timezone.utc)
            session.add(run)
            session.add(
                TrainingLog(
                    training_run_id=run_id,
                    level="INFO",
                    message=f"Starting training run '{run.name}' ({run.framework} / {run.model}) for {run.epochs} epoch(s).",
                )
            )
            session.commit()

            samples = _collect_dataset_samples(session, run.dataset_id)
            session.add(
                TrainingLog(
                    training_run_id=run_id,
                    level="INFO",
                    message=f"Loaded {len(samples)} labeled sample(s) from dataset #{run.dataset_id or 'default'}.",
                )
            )
            session.commit()

            artifact, epoch_metrics = fit_centroid_vision_model(
                samples=samples,
                model_name=run.model,
                framework=run.framework,
                epochs=run.epochs,
            )

            for metric in epoch_metrics:
                while not control.pause_event.is_set() and not control.stop_event.is_set():
                    time.sleep(0.05)

                if control.stop_event.is_set():
                    run.status = "stopped"
                    run.completed_at = datetime.now(timezone.utc)
                    session.add(run)
                    session.add(
                        TrainingLog(
                            training_run_id=run_id,
                            level="WARNING",
                            message=f"Training run stopped by user at epoch {run.current_epoch}.",
                        )
                    )
                    session.commit()
                    return

                if step_delay_seconds > 0:
                    time.sleep(step_delay_seconds)

                run.current_epoch = int(metric["epoch"])
                session.add(run)
                session.add(
                    RunMetric(
                        training_run_id=run_id,
                        epoch=int(metric["epoch"]),
                        loss=float(metric["loss"]),
                        accuracy=float(metric["accuracy"]),
                        map_score=float(metric["map_score"]),
                        eta_seconds=float(metric["eta_seconds"]),
                    )
                )
                session.add(
                    TrainingLog(
                        training_run_id=run_id,
                        level="INFO",
                        message=(
                            f"Epoch {int(metric['epoch'])}/{run.epochs} — "
                            f"loss={metric['loss']:.4f}, acc={metric['accuracy']:.4f}, mAP={metric['map_score']:.4f}"
                        ),
                    )
                )
                session.commit()

            artifact_uri = storage.save_bytes(
                f"runs/{run_id}/checkpoint.json",
                serialize_artifact(artifact),
            )
            run.artifact_uri = artifact_uri
            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            session.add(run)
            session.add(
                TrainingLog(
                    training_run_id=run_id,
                    level="INFO",
                    message=f"Training completed cleanly. Checkpoint saved to {artifact_uri}.",
                )
            )
            session.commit()
    except Exception as exc:
        with Session(engine) as session:
            run = session.get(TrainingRun, run_id)
            if run:
                run.status = "failed"
                run.completed_at = datetime.now(timezone.utc)
                session.add(run)
                session.add(
                    TrainingLog(
                        training_run_id=run_id,
                        level="ERROR",
                        message=f"Training failed: {exc}",
                    )
                )
                session.commit()
    finally:
        with _LOCK:
            _ACTIVE_CONTROLS.pop(run_id, None)


def start_background_training_run(run_id: int, step_delay_seconds: float = 0.08) -> None:
    worker = threading.Thread(
        target=execute_training_run,
        args=(run_id, step_delay_seconds),
        daemon=True,
    )
    worker.start()


def pause_run(run_id: int) -> bool:
    with _LOCK:
        ctrl = _ACTIVE_CONTROLS.get(run_id)
        if ctrl:
            ctrl.pause_event.clear()
            return True
    return False


def resume_run(run_id: int) -> bool:
    with _LOCK:
        ctrl = _ACTIVE_CONTROLS.get(run_id)
        if ctrl:
            ctrl.pause_event.set()
            return True
    return False


def stop_run(run_id: int) -> bool:
    with _LOCK:
        ctrl = _ACTIVE_CONTROLS.get(run_id)
        if ctrl:
            ctrl.stop_event.set()
            ctrl.pause_event.set()
            return True
    return False
