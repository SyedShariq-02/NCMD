# AI Vision Studio

AI Vision Studio is a no-code/low-code platform for building, training, evaluating, testing, and deploying computer vision and AI models without requiring deep machine learning expertise. It combines dataset management, annotation, training orchestration, experiment tracking, evaluation, deployment, and collaboration in one unified product.

## Product Vision

Make AI development accessible to students, researchers, teachers, developers, and organizations by eliminating the need for complex tooling such as Python, CUDA, Docker, Conda, and command-line-heavy training pipelines.

## Core Capabilities

- No-code project creation and model setup
- Dataset ingestion from images, video, CSV, audio, and text
- Annotation workflows with bounding boxes, polygons, segmentation, OCR, pose, and classification
- Model selection from pretrained vision and multimodal architectures
- Training on CPU, GPU, multi-GPU, cloud GPU, and Colab-like environments
- Experiment tracking, evaluation, and model comparison
- One-click deployment to APIs, containers, and edge targets
- Team collaboration, permissions, and organization management

## Project Structure

```text
NCMD/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app factory, middleware, static assets, router mounting
│   │   ├── core/                  # Configuration, database engine/seeding, JWT & password security
│   │   ├── models/                # SQLModel ORM tables (users, orgs, projects, datasets, runs, models, deployments)
│   │   ├── schemas/               # Pydantic request/response contracts
│   │   ├── services/              # Domain business logic layer
│   │   ├── api/v1/                # Versioned REST API routers (/api/v1/*)
│   │   └── workers/               # AI pipeline & async background job hooks
│   ├── tests/                     # Pytest test suite and shared fixtures
│   └── requirements.txt
├── frontend/
│   ├── index.html                 # App shell entry page
│   └── assets/
│       ├── css/styles.css         # Theme tokens and layout styles
│       └── js/                    # Modular ES modules (api.js, state.js, ui.js, app.js)
├── docs/                          # Product, architecture, design, and operations specifications
├── infra/                         # Dockerfiles and local Docker Compose topology
├── .env.example                   # Environment variable template
├── pytest.ini                     # Pytest configuration
└── run.py                         # Local launcher (starts FastAPI + opens browser)
```

## Quick Start

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
python run.py
```

Run tests:

```bash
pytest -v
```

Observability & health endpoints:

- `GET /health`, `GET /health/live`, `GET /health/ready` — liveness & database readiness probes
- `GET /metrics` — Prometheus text exposition metrics
- `GET /docs` — Interactive OpenAPI / Swagger UI

## Implemented Platform Capabilities

- **Auth & RBAC**: Email registration/login, refresh token rotation, logout token revocation, organizations, team invites, and role-based access control.
- **Data Pipeline**: Real filesystem/S3-ready storage, ZIP ingestion, dataset versioning, split rebalancing, Pillow integrity validation, duplicate detection, and one-click remediation.
- **Annotation & Augmentation**: Label schemas, HTML5 Canvas bounding-box/polygon studio, auto-labeling, image augmentations (with bbox transform), and COCO/YOLO/Pascal VOC/CSV ZIP export.
- **Training & Experiment Tracking**: Curated Model Zoo, 4-step Project Wizard, sync & async background training runner with pause/resume/stop, SSE telemetry stream, SVG loss/accuracy charts, logs, and checkpoint downloads.
- **Evaluation, Registry & Live Inference**: Automated accuracy/precision/recall/F1/confusion matrix/FPS evaluation, side-by-side model comparison, ONNX/PyTorch export, deployment scaling/rollback, and live image inference via Bearer or `X-API-Key`.
- **Governance & Production Ops**: Context-aware AI Assistant, workspace notifications, audit logs, rate limiting, Admin Console, Alembic migrations, Docker Compose, Kubernetes manifests, and GitHub Actions CI.

## Documentation Suite

- [docs/PRD.md](docs/PRD.md) - Product requirements and scope
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - System architecture and services
- [docs/API_SPEC.md](docs/API_SPEC.md) - REST API contract
- [docs/DATABASE.md](docs/DATABASE.md) - Data model and schema
- [docs/UI_UX.md](docs/UI_UX.md) - Product experience and design system
- [docs/WORKFLOWS.md](docs/WORKFLOWS.md) - Core user journeys and processes
- [docs/AI_PIPELINE.md](docs/AI_PIPELINE.md) - Model training and lifecycle pipeline
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) - Infrastructure and release strategy
- [docs/SECURITY.md](docs/SECURITY.md) - Security controls and governance
- [docs/TESTING.md](docs/TESTING.md) - QA and validation strategy
- [docs/ROADMAP.md](docs/ROADMAP.md) - Product roadmap
- [docs/TASKS.md](docs/TASKS.md) - Implementation backlog
- [docs/AI_CONTEXT.md](docs/AI_CONTEXT.md) - AI agent context for future development
- [docs/WIREFRAMES.md](docs/WIREFRAMES.md) - Low-fidelity UI layout guide

## Product Goals

- Reduce the barrier to entry for applied AI development
- Enable rapid iteration from dataset to deployment
- Provide enterprise-ready collaboration and governance features
- Support both cloud-first and edge-first deployment paths

## Suggested Tech Stack

- Frontend: React, Next.js, TypeScript, Tailwind CSS
- Backend: FastAPI, Python, Celery, Redis
- Data and AI: PyTorch, TensorFlow, ONNX Runtime, Ultralytics, OpenCV
- Data Storage: PostgreSQL, MinIO/S3-compatible storage, Redis
- Infrastructure: Docker, Kubernetes, NGINX, Terraform
- Observability: Prometheus, Grafana, OpenTelemetry

## MVP Scope

1. Authentication and organization management
2. Dataset upload, validation, and basic annotation
3. Training configuration and execution
4. Evaluation, comparison, and model registry
5. Deployment to REST API and containerized endpoint

## Next Step

Begin with [docs/PRD.md](docs/PRD.md) for the complete product definition, then review [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/TASKS.md](docs/TASKS.md) for implementation planning.
