"""Curated Model Zoo catalog and Basic/Advanced/Expert training presets."""

from __future__ import annotations

from typing import Any

MODEL_ZOO_CATALOG: list[dict[str, Any]] = [
    {
        "id": "yolov8n",
        "name": "YOLOv8 Nano",
        "family": "YOLO",
        "framework": "Ultralytics",
        "task": "detection",
        "speed": "very_fast",
        "accuracy": "high",
        "recommended_hardware": "CPU or GPU",
        "params_m": 3.2,
        "summary": "Fast real-time object detector ideal for edge devices and quick iterations.",
    },
    {
        "id": "rtdetr-l",
        "name": "RT-DETR Large",
        "family": "RT-DETR",
        "framework": "PyTorch",
        "task": "detection",
        "speed": "fast",
        "accuracy": "very_high",
        "recommended_hardware": "GPU",
        "params_m": 32.0,
        "summary": "Transformer-based real-time detector without NMS post-processing.",
    },
    {
        "id": "resnet50",
        "name": "ResNet-50",
        "family": "ResNet",
        "framework": "PyTorch",
        "task": "classification",
        "speed": "fast",
        "accuracy": "high",
        "recommended_hardware": "CPU or GPU",
        "params_m": 25.6,
        "summary": "Reliable industry-standard image classification backbone.",
    },
    {
        "id": "mobilenetv3",
        "name": "MobileNetV3 Small",
        "family": "MobileNet",
        "framework": "PyTorch",
        "task": "classification",
        "speed": "very_fast",
        "accuracy": "medium_high",
        "recommended_hardware": "CPU / Mobile / Edge",
        "params_m": 2.5,
        "summary": "Ultra-lightweight classifier built for mobile, browser, and edge inference.",
    },
    {
        "id": "efficientnet-b0",
        "name": "EfficientNet-B0",
        "family": "EfficientNet",
        "framework": "PyTorch",
        "task": "classification",
        "speed": "fast",
        "accuracy": "very_high",
        "recommended_hardware": "CPU or GPU",
        "params_m": 5.3,
        "summary": "High accuracy-per-FLOP image classifier for production workloads.",
    },
    {
        "id": "vit-base",
        "name": "ViT-Base Patch16",
        "family": "ViT",
        "framework": "PyTorch",
        "task": "classification",
        "speed": "medium",
        "accuracy": "very_high",
        "recommended_hardware": "GPU",
        "params_m": 86.0,
        "summary": "Vision Transformer excelling on large diverse datasets.",
    },
    {
        "id": "unet-r34",
        "name": "UNet (ResNet-34)",
        "family": "UNet",
        "framework": "PyTorch",
        "task": "segmentation",
        "speed": "fast",
        "accuracy": "very_high",
        "recommended_hardware": "GPU",
        "params_m": 24.4,
        "summary": "Pixel-level segmentation architecture widely used in medical and industrial imaging.",
    },
    {
        "id": "mask-rcnn",
        "name": "Mask R-CNN",
        "family": "Mask R-CNN",
        "framework": "PyTorch",
        "task": "segmentation",
        "speed": "medium",
        "accuracy": "very_high",
        "recommended_hardware": "GPU",
        "params_m": 44.0,
        "summary": "Instance segmentation model producing both boxes and object masks.",
    },
    {
        "id": "clip-vit-b32",
        "name": "CLIP ViT-B/32",
        "family": "CLIP",
        "framework": "PyTorch",
        "task": "multimodal",
        "speed": "fast",
        "accuracy": "very_high",
        "recommended_hardware": "GPU",
        "params_m": 151.0,
        "summary": "Zero-shot vision-language model for image-text search and classification.",
    },
    {
        "id": "sam-vit-b",
        "name": "Segment Anything (SAM)",
        "family": "SAM",
        "framework": "PyTorch",
        "task": "segmentation",
        "speed": "medium",
        "accuracy": "very_high",
        "recommended_hardware": "GPU",
        "params_m": 93.7,
        "summary": "Promptable segmentation foundation model ideal for AI-assisted auto-labeling.",
    },
]

TRAINING_PRESETS: dict[str, dict[str, Any]] = {
    "basic": {
        "mode": "basic",
        "description": "Fast beginner-friendly defaults for quick validation runs.",
        "epochs": 10,
        "batch_size": 16,
        "learning_rate": 0.001,
        "optimizer": "adamw",
        "mixed_precision": True,
        "early_stopping_patience": 3,
    },
    "advanced": {
        "mode": "advanced",
        "description": "Balanced training schedule with cosine annealing and checkpointing.",
        "epochs": 30,
        "batch_size": 16,
        "learning_rate": 0.0005,
        "optimizer": "adamw",
        "scheduler": "cosine",
        "mixed_precision": True,
        "early_stopping_patience": 6,
    },
    "expert": {
        "mode": "expert",
        "description": "Full fine-tuning recipe with gradient accumulation and warmup.",
        "epochs": 100,
        "batch_size": 32,
        "learning_rate": 0.0003,
        "optimizer": "sgd",
        "scheduler": "cosine_warmup",
        "weight_decay": 0.0005,
        "gradient_accumulation_steps": 2,
        "mixed_precision": True,
        "early_stopping_patience": 12,
    },
}


def list_models(task: str | None = None, framework: str | None = None) -> list[dict[str, Any]]:
    results = MODEL_ZOO_CATALOG
    if task:
        results = [m for m in results if m["task"].lower() == task.lower()]
    if framework:
        results = [m for m in results if m["framework"].lower() == framework.lower()]
    return results


def list_presets() -> dict[str, dict[str, Any]]:
    return TRAINING_PRESETS
