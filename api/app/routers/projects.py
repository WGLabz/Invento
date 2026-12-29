from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import PaginatedResponse
from app.schemas.project import (
    ProjectComponentAdd,
    ProjectComponentOut,
    ProjectCreate,
    ProjectMeta,
    ProjectOut,
    ProjectUpdate,
    VideoOut,
    VideoStatusCreate,
    VideoStatusOut,
    VideoUpdate,
)
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=PaginatedResponse[ProjectOut])
def list_projects(
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    sort_by: str = Query(default="newest", pattern="^(newest|oldest|name)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProjectOut]:
    items, total = project_service.list_projects(
        db,
        search=search,
        status=status_filter,
        sort_by=sort_by,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/meta", response_model=ProjectMeta)
def get_project_meta(db: Session = Depends(get_db)) -> ProjectMeta:
    return project_service.get_project_meta(db)


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)) -> ProjectOut:
    return project_service.get_project(db, project_id)


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> ProjectOut:
    return project_service.create_project(db, payload)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)
) -> ProjectOut:
    return project_service.update_project(db, project_id, payload)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)) -> Response:
    project_service.delete_project(db, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/components", response_model=list[ProjectComponentOut])
def list_project_components(
    project_id: int, db: Session = Depends(get_db)
) -> list[ProjectComponentOut]:
    return project_service.list_project_components(db, project_id)


@router.post(
    "/{project_id}/components",
    response_model=ProjectComponentOut,
    status_code=status.HTTP_201_CREATED,
)
def add_project_component(
    project_id: int, payload: ProjectComponentAdd, db: Session = Depends(get_db)
) -> ProjectComponentOut:
    return project_service.add_project_component(db, project_id, payload)


@router.patch(
    "/{project_id}/components/{component_id}",
    response_model=ProjectComponentOut,
)
def update_project_component(
    project_id: int,
    component_id: int,
    quantity_used: int = Query(gt=0),
    db: Session = Depends(get_db),
) -> ProjectComponentOut:
    return project_service.update_project_component(db, project_id, component_id, quantity_used)


@router.delete(
    "/{project_id}/components/{component_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_project_component(
    project_id: int, component_id: int, db: Session = Depends(get_db)
) -> Response:
    project_service.delete_project_component(db, project_id, component_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/video", response_model=VideoOut)
def get_project_video(project_id: int, db: Session = Depends(get_db)) -> VideoOut:
    return project_service.get_project_video(db, project_id)


@router.put("/{project_id}/video", response_model=VideoOut)
def upsert_project_video(
    project_id: int, payload: VideoUpdate, db: Session = Depends(get_db)
) -> VideoOut:
    return project_service.upsert_project_video(db, project_id, payload)


@router.get("/{project_id}/video/timeline", response_model=list[VideoStatusOut])
def get_video_timeline(project_id: int, db: Session = Depends(get_db)) -> list[VideoStatusOut]:
    return project_service.get_video_timeline(db, project_id)


@router.post(
    "/videos/{video_id}/status",
    response_model=VideoStatusOut,
    status_code=status.HTTP_201_CREATED,
)
def add_video_status(
    video_id: int, payload: VideoStatusCreate, db: Session = Depends(get_db)
) -> VideoStatusOut:
    return project_service.add_video_status(db, video_id, payload)
