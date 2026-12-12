# Architecture

## 1. High-Level Overview

AI Vision Studio is organized as a modular platform with a React-based frontend, a Python backend, worker services for training and data processing, object storage for datasets and artifacts, and a relational database for metadata.

## 2. System Layers

### Presentation Layer

- Web application for dashboards, dataset explorer, training pages, evaluation views, deployment pages, and admin console
- Responsive UI on desktop and tablet
- Real-time progress updates via WebSocket or server-sent events

### Application Layer

- API gateway and auth services
- Project orchestration services
- Dataset service
- Training service
- Inference and deployment service
- Notification service
- Admin and billing service

### Data Layer

- PostgreSQL for relational entities
- Redis for caching, queues, and ephemeral state
- Object storage for images, videos, annotations, model weights, and deployment artifacts

### Compute Layer

- CPU workers for validation and preprocessing
- GPU workers for training and inference
- Cloud GPU support via providers and self-hosted nodes

## 3. Service Responsibilities

| Service | Responsibility |
|---|---|
| Auth Service | Login, token issuance, OAuth integration, RBAC |
| Project Service | Project lifecycle, workspace membership, settings |
| Dataset Service | Imports, metadata, validation, versioning |
| Annotation Service | Annotation CRUD, label schema, auto-labeling jobs |
| Training Service | Queueing runs, model config, checkpointing, resume |
| Evaluation Service | Metric aggregation and result comparisons |
| Model Registry | Model versioning, metadata, rollback, deployment status |
| Deployment Service | API deployment, scaling, health monitoring |
| Notification Service | Email, Slack, Discord, or in-app alerts |

## 4. Request Flow

1. User uploads a dataset through the frontend
2. Dataset Service validates files and stores artifacts in object storage
3. Annotation jobs or validation workers process the assets
4. Training Service creates a run with selected configuration
5. A worker executes the model training job and writes checkpoints and metrics
6. Evaluation and comparison services read run results
7. Model Registry stores the best version
8. Deployment Service exposes the model through an API or container endpoint

## 5. Deployment Topology

- Public web application behind NGINX or a CDN
- API gateway fronting multiple internal services
- Worker nodes connected to a queue and shared storage
- Optionally deploy on Kubernetes for high availability and autoscaling

## 6. Scalability Considerations

- Queue-based background processing for long-running tasks
- Horizontal scaling for worker pools
- Sharded object storage buckets for large dataset assets
- Partitioned and indexed database tables for projects, datasets, and runs
- Caching of frequently accessed metadata and model lists

## 7. Reliability and Observability

- Health checks for each service
- Structured logging and trace correlation
- Metrics for queue depth, training runtime, GPU utilization, and API latency
- Automated retries and recovery for transient failures
