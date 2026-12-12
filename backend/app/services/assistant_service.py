"""Context-aware AI Assistant service for dataset, model, hyperparameter, and debugging guidance."""

from __future__ import annotations

from typing import Any, Optional

from sqlmodel import Session, select

from app.models.dataset import Dataset, DatasetValidationRecord
from app.models.evaluation import Evaluation
from app.models.training import TrainingRun
from app.services.project_service import get_project_or_404


def advise_on_project(
    session: Session,
    project_id: int,
    question: str = "",
    task_hint: Optional[str] = None,
) -> dict[str, Any]:
    project = get_project_or_404(session, project_id)
    datasets = list(session.exec(select(Dataset).where(Dataset.project_id == project_id)).all())
    runs = list(session.exec(select(TrainingRun).where(TrainingRun.project_id == project_id)).all())
    evals = list(session.exec(select(Evaluation).where(Evaluation.project_id == project_id)).all())

    recommendations: list[dict[str, str]] = []
    total_items = sum(d.items for d in datasets)

    # 1. Dataset & validation diagnostics
    if not datasets or total_items == 0:
        recommendations.append(
            {
                "category": "dataset",
                "priority": "high",
                "advice": "Upload or import at least 20-50 labeled images per class before starting production training.",
            }
        )
    else:
        for ds in datasets:
            val_records = list(
                session.exec(
                    select(DatasetValidationRecord).where(DatasetValidationRecord.dataset_id == ds.id)
                ).all()
            )
            if val_records:
                latest = val_records[-1]
                if latest.corrupt_count > 0 or latest.duplicate_count > 0:
                    recommendations.append(
                        {
                            "category": "validation",
                            "priority": "high",
                            "advice": f"Dataset '{ds.name}' has {latest.corrupt_count} corrupt and {latest.duplicate_count} duplicate file(s). Run Auto-Fix remediation before training.",
                        }
                    )
                if latest.unlabeled_count > 0:
                    recommendations.append(
                        {
                            "category": "annotation",
                            "priority": "medium",
                            "advice": f"Dataset '{ds.name}' has {latest.unlabeled_count} unlabeled item(s). Use Auto-Label or the Canvas Studio.",
                        }
                    )

        if total_items < 100:
            recommendations.append(
                {
                    "category": "augmentation",
                    "priority": "medium",
                    "advice": f"Your project currently has {total_items} items. Apply horizontal flip, brightness, and contrast augmentations to reduce overfitting.",
                }
            )

    # 2. Model selection recommendation
    q_lower = (question or "").lower()
    task = (task_hint or ("detection" if "detect" in q_lower or "box" in q_lower else "classification")).lower()
    if task == "detection":
        recommended_model = "YOLOv8 Nano" if total_items < 500 else "RT-DETR Large"
    elif task == "segmentation":
        recommended_model = "UNet (ResNet-34)"
    else:
        recommended_model = "MobileNetV3 Small" if total_items < 200 else "EfficientNet-B0"

    recommendations.append(
        {
            "category": "model_selection",
            "priority": "medium",
            "advice": f"Recommended architecture for '{task}' with {total_items} samples: {recommended_model}.",
        }
    )

    # 3. Training & evaluation diagnostics
    failed_runs = [r for r in runs if r.status == "failed"]
    if failed_runs:
        recommendations.append(
            {
                "category": "debugging",
                "priority": "high",
                "advice": f"{len(failed_runs)} run(s) failed. Check dataset integrity, lower batch size to 8, and verify label schemas.",
            }
        )

    if evals:
        best_eval = max(evals, key=lambda e: e.score)
        if best_eval.score < 0.8:
            recommendations.append(
                {
                    "category": "hyperparameters",
                    "priority": "high",
                    "advice": f"Best recorded {best_eval.metric} is {best_eval.score:.2f}. Try the Advanced preset (30 epochs, cosine LR=0.0005) and add augmentations.",
                }
            )
        else:
            recommendations.append(
                {
                    "category": "deployment",
                    "priority": "low",
                    "advice": f"Strong {best_eval.metric} ({best_eval.score:.2f}) achieved. Register this version and promote to staging/production.",
                }
            )

    summary = (
        f"Analyzed project '{project.name}' ({len(datasets)} dataset(s), {len(runs)} run(s), {len(evals)} evaluation(s)). "
        f"Top suggestion: {recommendations[0]['advice']}"
    )
    return {
        "project_id": project.id,
        "question": question,
        "recommended_model": recommended_model,
        "summary": summary,
        "recommendations": recommendations,
    }
