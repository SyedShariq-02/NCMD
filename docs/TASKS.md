# Implementation Backlog

## Phase 1 Deliverables (Completed)

- [x] 1. Set up authentication (JWT + refresh rotation + logout revocation) and organization/RBAC model
- [x] 2. Create project and dataset CRUD APIs with pagination and standardized error envelope
- [x] 3. Build real dataset upload/ZIP ingestion, object storage, and validation/remediation pipeline
- [x] 4. Implement label schemas, annotation CRUD, Canvas studio, COCO/YOLO export, and auto-labeling foundation
- [x] 5. Create training job runner with pause/resume/stop, logs, metrics, and checkpoint persistence
- [x] 6. Build automated evaluation, confusion matrix, latency/FPS, and side-by-side model comparison
- [x] 7. Implement model registry and artifact export flow
- [x] 8. Add deployment API, scaling, rollback, health checks, and live inference playground

## Phase 2 Deliverables (Completed)

- [x] 1. Add team collaboration, member invitations, and role-based permissions
- [x] 2. Build context-aware AI assistant recommendations
- [x] 3. Introduce image augmentation (with bounding-box transforms) and multi-format ZIP conversion (COCO/YOLO/VOC/CSV)
- [x] 4. Add workspace notifications, live SSE training telemetry, Model Zoo, and 4-step Project Wizard
- [x] 5. Expand deployment management with scaling, rollback, and API-key inference auth

## Phase 3 Deliverables (Foundation Delivered)

- [x] 1. Add audit logging, API key governance, rate limiting, security headers, and Admin Console
- [x] 2. Add structured JSON logging, request correlation IDs, Prometheus `/metrics`, and `/health/live` + `/health/ready`
- [x] 3. Add Alembic migration scaffolding, Docker Compose healthchecks, Kubernetes manifests, and GitHub Actions CI
- [ ] 4. Enterprise SSO (SAML/OIDC), billing integration, and plugin marketplace
