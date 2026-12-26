from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.models import (
    Box,
    Category,
    Component,
    OrderPart,
    Project,
    ProjectComponent,
    Video,
    VideoStatus,
)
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
from app.utils.files import escape_like


def list_projects(
    db: Session,
    *,
    search: str | None = None,
    status: str | None = None,
    sort_by: str = "newest",
    offset: int = 0,
    limit: int = 25,
) -> tuple[list[ProjectOut], int]:
    order_map = {
        "newest": Project.project_id.desc(),
        "oldest": Project.project_id.asc(),
        "name": Project.project_name.asc(),
    }
    if sort_by not in order_map:
        raise BadRequestError(
            f"Invalid sort_by '{sort_by}'. Expected: {', '.join(order_map)}."
        )
    stmt = select(Project)
    total_stmt = select(func.count(Project.project_id))
    if search:
        flt = Project.project_name.ilike(f"%{escape_like(search)}%", escape="\\")
        stmt = stmt.where(flt)
        total_stmt = total_stmt.where(flt)
    if status:
        stmt = stmt.where(Project.status == status)
        total_stmt = total_stmt.where(Project.status == status)

    total = db.scalar(total_stmt) or 0
    rows = db.scalars(stmt.order_by(order_map[sort_by]).offset(offset).limit(limit)).all()
    return [ProjectOut.model_validate(r) for r in rows], total


def get_project(db: Session, project_id: int) -> ProjectOut:
    project = db.get(Project, project_id)
    if not project:
        raise NotFoundError(f"Project {project_id} not found")
    used = list_project_components(db, project_id)
    total_cost = sum(item.avg_unit_price * item.quantity_used for item in used)
    out = ProjectOut.model_validate(project)
    out.component_count = len(used)
    out.total_cost = round(total_cost, 2)
    return out


def get_project_meta(db: Session) -> ProjectMeta:
    total = db.scalar(select(func.count(Project.project_id))) or 0
    active = (
        db.scalar(select(func.count(Project.project_id)).where(Project.status != "COMPLETE")) or 0
    )
    completed = (
        db.scalar(select(func.count(Project.project_id)).where(Project.status == "COMPLETE")) or 0
    )
    yt = (
        db.scalar(select(func.count(Project.project_id)).where(Project.is_yt_project.is_(True)))
        or 0
    )
    return ProjectMeta(
        total_projects=total,
        active_projects=active,
        completed_projects=completed,
        youtube_projects=yt,
    )


def create_project(db: Session, payload: ProjectCreate) -> ProjectOut:
    project = Project(**payload.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


def update_project(db: Session, project_id: int, payload: ProjectUpdate) -> ProjectOut:
    project = db.get(Project, project_id)
    if not project:
        raise NotFoundError(f"Project {project_id} not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


def delete_project(db: Session, project_id: int) -> None:
    project = db.get(Project, project_id)
    if not project:
        raise NotFoundError(f"Project {project_id} not found")
    db.delete(project)
    db.commit()


def list_project_components(db: Session, project_id: int) -> list[ProjectComponentOut]:
    avg_price_sub = (
        select(
            OrderPart.component_id.label("component_id"),
            func.avg(OrderPart.unit_cost).label("avg_price"),
        )
        .group_by(OrderPart.component_id)
        .subquery()
    )
    rows = db.execute(
        select(
            ProjectComponent,
            Component,
            Category.category_name,
            Box.box_label,
            avg_price_sub.c.avg_price,
        )
        .outerjoin(Component, Component.component_id == ProjectComponent.component_id)
        .outerjoin(Category, Category.category_id == Component.category_id)
        .outerjoin(Box, Box.box_id == Component.box_id)
        .outerjoin(avg_price_sub, avg_price_sub.c.component_id == ProjectComponent.component_id)
        .where(ProjectComponent.project_id == project_id)
    ).all()
    return [
        ProjectComponentOut(
            id=pc.component_id,
            project_id=pc.project_id,
            component_id=pc.component_id,
            name=comp.name if comp else None,
            component_name=comp.name if comp else None,
            category_name=cat_name,
            box_label=box_label,
            description=comp.description if comp else None,
            filename=(
                f"/api/v1/images/components/{comp.component_id}"
                if comp and (comp.image_type or comp.imaeg_name)
                else None
            ),
            avg_unit_price=float(avg_price or 0),
            quantity_used=pc.quantity_used,
            date=pc.date,
        )
        for pc, comp, cat_name, box_label, avg_price in rows
    ]


def add_project_component(
    db: Session, project_id: int, payload: ProjectComponentAdd
) -> ProjectComponentOut:
    if not db.get(Project, project_id):
        raise NotFoundError(f"Project {project_id} not found")
    comp = db.get(Component, payload.component_id)
    if not comp:
        raise NotFoundError(f"Component {payload.component_id} not found")
    existing = db.scalar(
        select(ProjectComponent)
        .where(
            ProjectComponent.project_id == project_id,
            ProjectComponent.component_id == payload.component_id,
        )
        .with_for_update()
    )
    if existing:
        existing.quantity_used += payload.quantity_used
        existing.date = datetime.now(UTC).date()
        pc = existing
    else:
        pc = ProjectComponent(
            project_id=project_id,
            component_id=payload.component_id,
            quantity_used=payload.quantity_used,
            date=datetime.now(UTC).date(),
        )
        db.add(pc)
    db.commit()
    db.refresh(pc)
    return ProjectComponentOut(
        project_id=pc.project_id,
        component_id=pc.component_id,
        component_name=comp.name,
        quantity_used=pc.quantity_used,
        date=pc.date,
    )


def update_project_component(
    db: Session, project_id: int, component_id: int, quantity_used: int
) -> ProjectComponentOut:
    pc = db.scalar(
        select(ProjectComponent)
        .where(
            ProjectComponent.project_id == project_id,
            ProjectComponent.component_id == component_id,
        )
        .with_for_update()
    )
    if not pc:
        raise NotFoundError(f"Component {component_id} not found on project {project_id}")
    comp = db.get(Component, component_id)
    pc.quantity_used = quantity_used
    db.commit()
    db.refresh(pc)
    return ProjectComponentOut(
        project_id=pc.project_id,
        component_id=pc.component_id,
        component_name=comp.name if comp else None,
        quantity_used=pc.quantity_used,
        date=pc.date,
    )


def delete_project_component(db: Session, project_id: int, component_id: int) -> None:
    pc = db.scalar(
        select(ProjectComponent).where(
            ProjectComponent.project_id == project_id,
            ProjectComponent.component_id == component_id,
        )
    )
    if not pc:
        raise NotFoundError(f"Component {component_id} not found on project {project_id}")
    db.delete(pc)
    db.commit()


def get_project_video(db: Session, project_id: int) -> VideoOut:
    video = db.scalar(
        select(Video)
        .where(Video.projects_id == project_id)
        .order_by(Video.publish_date.desc().nulls_last(), Video.video_id.desc())
        .limit(1)
    )
    if not video:
        raise NotFoundError(f"Video for project {project_id} not found")
    return VideoOut.model_validate(video)


def upsert_project_video(db: Session, project_id: int, payload: VideoUpdate) -> VideoOut:
    if not db.get(Project, project_id):
        raise NotFoundError(f"Project {project_id} not found")
    video = db.scalar(select(Video).where(Video.projects_id == project_id).limit(1))
    if not video:
        video = Video(projects_id=project_id)
        db.add(video)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(video, field, value)
    db.commit()
    db.refresh(video)
    return VideoOut.model_validate(video)


def add_video_status(db: Session, video_id: int, payload: VideoStatusCreate) -> VideoStatusOut:
    video = db.get(Video, video_id)
    if not video:
        raise NotFoundError(f"Video {video_id} not found")
    status = VideoStatus(video_id=video_id, status=payload.status)
    video.status = payload.status
    db.add(status)
    db.commit()
    db.refresh(status)
    return VideoStatusOut.model_validate(status)


def get_video_timeline(db: Session, project_id: int) -> list[VideoStatusOut]:
    rows = db.scalars(
        select(VideoStatus)
        .join(Video, Video.video_id == VideoStatus.video_id)
        .where(Video.projects_id == project_id)
        .order_by(VideoStatus.date_changed.desc())
        .limit(10)
    ).all()
    return [VideoStatusOut.model_validate(r) for r in rows]
