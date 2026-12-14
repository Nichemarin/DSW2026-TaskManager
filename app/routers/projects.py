from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.annotates import ProjectIdPath
from app.dependencies import ProjectDep
from app.mock_db import PROJECTS, TASKS
from app.schemas import ProjectCreate, ProjectPublic, TaskPublic

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
    responses={404: {"description": "Project not found"}},
)


@router.get("", response_model=list[ProjectPublic])
async def get_projects() -> list[dict]:
    """Retrieve all registered projects."""
    return PROJECTS


@router.post(
    "",
    response_model=ProjectPublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(project_in: ProjectCreate) -> dict:
    """Create a new project and assign a server-generated ID."""
    if any(p["code"] == project_in.code for p in PROJECTS):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Project code already exists",
        )

    new_id = max((p["id"] for p in PROJECTS), default=0) + 1

    # Convertimos el DTO de entrada a diccionario y añadimos los campos del servidor
    new_project = {
        **project_in.model_dump(),
        "id": new_id,
        "created_at": datetime.now(UTC),
        "is_active": True,
    }
    PROJECTS.append(new_project)
    return new_project


@router.get("/{project_id}/tasks", response_model=list[TaskPublic])
async def get_tasks_by_project(project: ProjectDep) -> list[dict]:
    """Retrieve tasks belonging to a specific project."""
    return [task for task in TASKS if task["project_id"] == project["id"]]

@router.get("/projects/{project_id}", response_model=ProjectPublic)
async def get_project_by_id(project: ProjectDep):
    return project