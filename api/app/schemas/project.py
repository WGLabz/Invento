import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    project_name: str = Field(min_length=1, max_length=255)
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    status: str | None = Field(default="CREATED", max_length=50)
    description: str | None = None
    is_yt_project: bool | None = False
    git_repository: str | None = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    project_name: str | None = Field(default=None, min_length=1, max_length=255)
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    status: str | None = Field(default=None, max_length=50)
    description: str | None = None
    is_yt_project: bool | None = None
    git_repository: str | None = None


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    project_id: int
    component_count: int = 0
    total_cost: float = 0.0


class ProjectMeta(BaseModel):
    total_projects: int
    active_projects: int
    completed_projects: int
    youtube_projects: int


class ProjectComponentAdd(BaseModel):
    component_id: int
    quantity_used: int = Field(gt=0)


class ProjectComponentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    project_id: int
    component_id: int
    name: str | None = None
    component_name: str | None = None
    category_name: str | None = None
    box_label: str | None = None
    description: str | None = None
    filename: str | None = None
    avg_unit_price: float = 0.0
    quantity_used: int
    date: dt.date | None = None


class VideoUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    description: str | None = None
    script: str | None = None
    status: str | None = Field(default=None, max_length=50)
    publish_date: dt.datetime | None = None
    youtube_video_id: str | None = None


class VideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    video_id: int
    projects_id: int | None = None
    title: str | None = None
    description: str | None = None
    script: str | None = None
    status: str | None = None
    publish_date: dt.datetime | None = None
    youtube_video_id: str | None = None


class VideoStatusCreate(BaseModel):
    status: str = Field(min_length=1, max_length=50)


class VideoStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status_id: int
    video_id: int | None = None
    status: str
    date_changed: dt.datetime | None = None
