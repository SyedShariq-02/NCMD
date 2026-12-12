import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated, List, Optional

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlmodel import Field, Relationship, Session, SQLModel, create_engine, select

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_FILE = BASE_DIR / "backend.db"
DATABASE_URL = f"sqlite:///{DATABASE_FILE}"
FRONTEND_FILE = BASE_DIR.parent / "frontend" / "index.html"

SECRET_KEY = os.getenv("SECRET_KEY", "change_this_for_production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

app = FastAPI(title="AI Vision Studio API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, nullable=False, unique=True)
    name: str
    hashed_password: str


class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    description: str = ""
    status: str = "active"
    datasets: int = 0
    training_runs: int = 0

    datasets_rel: List["Dataset"] = Relationship(back_populates="project")
    training_runs_rel: List["TrainingRun"] = Relationship(back_populates="project")
    evaluations_rel: List["Evaluation"] = Relationship(back_populates="project")
    deployments_rel: List["Deployment"] = Relationship(back_populates="project")


class Dataset(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id")
    name: str
    source: str
    items: int = 0

    project: Optional[Project] = Relationship(back_populates="datasets_rel")


class TrainingRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id")
    name: str
    framework: str
    model: str
    status: str = "completed"

    project: Optional[Project] = Relationship(back_populates="training_runs_rel")


class Evaluation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id")
    metric: str
    score: float

    project: Optional[Project] = Relationship(back_populates="evaluations_rel")


class Deployment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int = Field(foreign_key="project.id")
    name: str
    environment: str
    status: str = "active"

    project: Optional[Project] = Relationship(back_populates="deployments_rel")


class LoginPayload(BaseModel):
    email: str
    password: str


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = ""


class DatasetCreate(BaseModel):
    name: str
    source: str


class TrainingRunCreate(BaseModel):
    name: str
    framework: str
    model: str


class EvaluationCreate(BaseModel):
    metric: str
    score: float


class DeploymentCreate(BaseModel):
    name: str
    environment: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict[str, object]


def get_session():
    with Session(engine) as session:
        yield session


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict[str, object], expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_user_by_email(session: Session, email: str) -> Optional[User]:
    return session.exec(select(User).where(User.email == email)).first()


def authenticate_user(session: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(session, email)
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: Session = Depends(get_session),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user_by_email(session, email)
    if user is None:
        raise credentials_exception
    return user


def create_db_and_seed() -> None:
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if not session.exec(select(User)).first():
            demo_user = User(
                email="demo@visionstudio.ai",
                name="Demo User",
                hashed_password=get_password_hash("password123"),
            )
            session.add(demo_user)
            session.commit()

        if not session.exec(select(Project)).first():
            project = Project(name="Defect Inspection", description="Manufacturing quality control project")
            session.add(project)
            session.commit()

            dataset_1 = Dataset(project_id=project.id, name="train-set", source="local upload", items=240)
            dataset_2 = Dataset(project_id=project.id, name="val-set", source="cloud import", items=60)
            session.add_all([dataset_1, dataset_2])
            project.datasets = 2

            training_run = TrainingRun(
                project_id=project.id,
                name="baseline",
                framework="PyTorch",
                model="ResNet50",
                status="completed",
            )
            session.add(training_run)
            project.training_runs = 1

            evaluation = Evaluation(project_id=project.id, metric="mAP", score=0.87)
            session.add(evaluation)

            deployment = Deployment(project_id=project.id, name="defect-api", environment="staging", status="active")
            session.add(deployment)

            session.add(project)
            session.commit()


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_seed()


# Seed the database on import for tests and non-ASGI startup paths.
create_db_and_seed()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def frontend() -> FileResponse:
    return FileResponse(FRONTEND_FILE)


@app.get("/api/v1/overview")
def overview() -> dict[str, object]:
    return {
        "product": "AI Vision Studio",
        "status": "ready",
        "modules": [
            "projects",
            "datasets",
            "training",
            "evaluation",
            "deployment",
        ],
    }


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginPayload, session: Session = Depends(get_session)) -> TokenResponse:
    user = authenticate_user(session, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token({"sub": user.email})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "name": user.name},
    }


@app.get("/api/v1/dashboard")
def dashboard(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict[str, object]:
    projects = session.exec(select(Project)).all()
    recent_projects = [project.dict() for project in projects]
    total_projects = len(recent_projects)
    active_training_runs = session.exec(select(TrainingRun)).all()
    storage_used_gb = round(len(session.exec(select(Dataset)).all()) * 0.1, 1)
    return {
        "total_projects": total_projects,
        "active_training_runs": len(active_training_runs),
        "storage_used_gb": storage_used_gb,
        "recent_projects": recent_projects,
    }


@app.get("/api/v1/projects")
def list_projects(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Project]:
    return session.exec(select(Project)).all()


@app.post("/api/v1/projects", response_model=Project)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Project:
    project = Project(name=payload.name, description=payload.description)
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


@app.get("/api/v1/projects/{project_id}/datasets")
def list_project_datasets(
    project_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Dataset]:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return session.exec(select(Dataset).where(Dataset.project_id == project_id)).all()


@app.post("/api/v1/projects/{project_id}/datasets", response_model=Dataset)
def create_dataset(
    project_id: int,
    payload: DatasetCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Dataset:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    dataset = Dataset(project_id=project_id, name=payload.name, source=payload.source, items=0)
    session.add(dataset)
    project.datasets += 1
    session.add(project)
    session.commit()
    session.refresh(dataset)
    return dataset


@app.post("/api/v1/projects/{project_id}/datasets/upload")
def upload_dataset(
    project_id: int,
    files: Annotated[list[UploadFile], File()],
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict[str, object]:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    uploaded_files = [f.filename or "unnamed" for f in files]
    dataset = Dataset(
        project_id=project_id,
        name="uploaded-dataset",
        source="file upload",
        items=len(uploaded_files),
    )
    session.add(dataset)
    project.datasets += 1
    session.add(project)
    session.commit()
    session.refresh(dataset)

    return {
        "status": "uploaded",
        "uploaded_count": len(uploaded_files),
        "files": uploaded_files,
        "dataset": dataset.dict(),
    }


@app.post("/api/v1/projects/{project_id}/training-runs", response_model=TrainingRun)
def create_training_run(
    project_id: int,
    payload: TrainingRunCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TrainingRun:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    training_run = TrainingRun(
        project_id=project_id,
        name=payload.name,
        framework=payload.framework,
        model=payload.model,
        status="completed",
    )
    session.add(training_run)
    project.training_runs += 1
    session.add(project)
    session.commit()
    session.refresh(training_run)
    return training_run


@app.post("/api/v1/projects/{project_id}/evaluation", response_model=Evaluation)
def create_evaluation(
    project_id: int,
    payload: EvaluationCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Evaluation:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    evaluation = Evaluation(project_id=project_id, metric=payload.metric, score=payload.score)
    session.add(evaluation)
    session.commit()
    session.refresh(evaluation)
    return evaluation


@app.post("/api/v1/projects/{project_id}/deployments", response_model=Deployment)
def create_deployment(
    project_id: int,
    payload: DeploymentCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Deployment:
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    deployment = Deployment(
        project_id=project_id,
        name=payload.name,
        environment=payload.environment,
        status="active",
    )
    session.add(deployment)
    session.commit()
    session.refresh(deployment)
    return deployment
