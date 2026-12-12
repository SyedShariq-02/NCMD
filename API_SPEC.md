# API Specification

## 1. Conventions

- Base URL: /api/v1
- Authentication: JWT bearer token
- Request/response format: JSON
- Pagination: limit and offset query parameters
- Errors: standardized error envelope with code, message, and details

## 2. Authentication Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /auth/register | Create a new account |
| POST | /auth/login | Authenticate user |
| POST | /auth/oauth/{provider} | OAuth login |
| POST | /auth/refresh | Refresh access token |
| POST | /auth/logout | Revoke current session |

## 3. Organization and User Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /users/me | Current user profile |
| GET | /organizations | List organizations |
| POST | /organizations | Create organization |
| GET | /organizations/{id}/members | List members |
| POST | /organizations/{id}/members | Invite member |
| PUT | /organizations/{id}/members/{userId} | Update role |

## 4. Project Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /projects | List projects |
| POST | /projects | Create project |
| GET | /projects/{id} | Project details |
| PUT | /projects/{id} | Update project |
| DELETE | /projects/{id} | Delete project |

## 5. Dataset Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /projects/{id}/datasets | Create dataset |
| GET | /projects/{id}/datasets | List datasets |
| POST | /projects/{id}/datasets/import | Import from cloud or local |
| POST | /datasets/{id}/upload | Upload files |
| GET | /datasets/{id}/items | List dataset items |
| POST | /datasets/{id}/validate | Trigger validation |
| GET | /datasets/{id}/validation | Validation results |

## 6. Annotation Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /datasets/{id}/annotations | Create annotation |
| PUT | /annotations/{id} | Update annotation |
| DELETE | /annotations/{id} | Delete annotation |
| POST | /datasets/{id}/auto-label | Start auto-labeling |

## 7. Training Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /projects/{id}/trainings | Start training run |
| GET | /trainings | List runs |
| GET | /trainings/{id} | Run details |
| POST | /trainings/{id}/pause | Pause run |
| POST | /trainings/{id}/resume | Resume run |
| POST | /trainings/{id}/stop | Stop run |
| GET | /trainings/{id}/logs | Retrieve logs |

## 8. Model and Evaluation Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /models | List registered models |
| POST | /models | Register a model |
| GET | /models/{id}/metrics | Retrieve metrics |
| POST | /models/{id}/compare | Compare with another model |
| POST | /models/{id}/export | Export model artifact |

## 9. Inference and Deployment Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /deployments | Create deployment |
| GET | /deployments | List deployments |
| GET | /deployments/{id} | Deployment status |
| POST | /deployments/{id}/scale | Scale deployment |
| POST | /deployments/{id}/rollback | Rollback version |
| POST | /inference | Run a single prediction |

## 10. Example Payload

```json
{
  "projectName": "Defect Inspection",
  "datasetId": "ds_123",
  "modelType": "yolo",
  "framework": "ultralytics",
  "trainingConfig": {
    "epochs": 50,
    "batchSize": 16,
    "learningRate": 0.001,
    "mixedPrecision": true
  }
}
```
