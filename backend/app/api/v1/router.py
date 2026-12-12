"""Aggregated v1 API router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    annotations,
    assistant,
    auth,
    datasets,
    deployments,
    evaluation,
    model_zoo,
    notifications,
    organizations,
    overview,
    projects,
    training,
)

api_router = APIRouter()
api_router.include_router(overview.router)
api_router.include_router(auth.router)
api_router.include_router(organizations.router)
api_router.include_router(projects.router)
api_router.include_router(datasets.router)
api_router.include_router(annotations.router)
api_router.include_router(model_zoo.router)
api_router.include_router(training.router)
api_router.include_router(evaluation.router)
api_router.include_router(deployments.router)
api_router.include_router(assistant.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
