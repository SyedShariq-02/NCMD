# Database Design

## 1. Core Design Principles

- Relational metadata for users, organizations, projects, datasets, runs, models, deployments, and audit logs
- Object storage for binary assets such as images, videos, weights, and export artifacts
- Redis for cache and task queue coordination
- Strong indexing on identifiers, status fields, and search-friendly properties

## 2. Main Entities

| Entity | Purpose |
|---|---|
| users | User authentication, profile, preferences |
| organizations | Team and tenant boundary |
| organization_members | Membership and role assignment |
| projects | Top-level workspace container |
| datasets | Dataset definition and metadata |
| dataset_items | Individual files and assets |
| annotations | Labels and annotation records |
| label_schemas | Allowed classes and annotation structure |
| training_runs | Training session metadata and status |
| run_metrics | Metrics captured during training |
| models | Registered trained model versions |
| deployments | API or container deployment records |
| audit_logs | Security and governance events |
| notifications | User notifications and alerts |

## 3. Suggested Schema Notes

### users

- id
- email
- display_name
- password_hash
- auth_provider
- is_verified
- created_at

### organizations

- id
- name
- slug
- owner_id
- plan_type
- created_at

### projects

- id
- organization_id
- name
- description
- created_by
- created_at

### datasets

- id
- project_id
- name
- storage_uri
- format
- version
- validation_status
- created_at

### annotations

- id
- dataset_id
- item_id
- label_id
- geometry_type
- coordinates
- created_by
- created_at

### training_runs

- id
- project_id
- dataset_id
- model_id
- status
- framework
- config_json
- started_at
- completed_at
- artifact_uri

## 4. Relationships

- One organization has many users through organization_members
- One project belongs to one organization
- One project has many datasets and training runs
- One dataset has many items and annotations
- One training run produces one or many metrics and one model artifact
- One model can be deployed many times through deployments

## 5. Indexing Strategy

- Index users by email and organization membership
- Index datasets by project_id and validation_status
- Index training runs by status, project_id, and created_at
- Index models by project_id, version, and deployment status
- Index audit logs by actor, target, and created_at

## 6. Caching and Performance

- Cache recent projects and dashboard summaries in Redis
- Cache validation results and dataset statistics
- Store job state in Redis while worker execution is in progress
