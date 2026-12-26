import datetime as dt

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Project(Base):
    __tablename__ = "projects"

    project_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_yt_project: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    git_repository: Mapped[str | None] = mapped_column(Text, nullable=True)

    components: Mapped[list["ProjectComponent"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    videos: Mapped[list["Video"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ProjectComponent(Base):
    __tablename__ = "project_components"

    # Composite PK for SQLAlchemy ORM identity (no PK constraint exists in legacy DB).
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.project_id"), primary_key=True
    )
    component_id: Mapped[int] = mapped_column(
        ForeignKey("components.component_id"), primary_key=True
    )
    quantity_used: Mapped[int] = mapped_column(Integer, nullable=False)
    date: Mapped[dt.date | None] = mapped_column(Date, nullable=True)

    project: Mapped[Project] = relationship(back_populates="components")
    component: Mapped["Component"] = relationship(back_populates="project_usages")  # noqa: F821


class Video(Base):
    __tablename__ = "video"

    video_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    script: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    publish_date: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    projects_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.project_id"), nullable=True, unique=True
    )
    youtube_video_id: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped[Project | None] = relationship(back_populates="videos")
    statuses: Mapped[list["VideoStatus"]] = relationship(
        back_populates="video", cascade="all, delete-orphan"
    )
    history: Mapped[list["VideoHistory"]] = relationship(
        back_populates="video", cascade="all, delete-orphan"
    )


class VideoHistory(Base):
    __tablename__ = "video_history"

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("video.video_id"), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    script: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    publish_date: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=False), nullable=True
    )
    youtube_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_project: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    updated_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=False), server_default=func.now(), nullable=True
    )

    video: Mapped[Video] = relationship(back_populates="history")


class VideoStatus(Base):
    __tablename__ = "videostatus"

    status_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("video.video_id"), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    date_changed: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=False), server_default=func.now(), nullable=True
    )

    video: Mapped[Video | None] = relationship(back_populates="statuses")
