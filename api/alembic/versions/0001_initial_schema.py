"""initial schema (matched to live appsmith Postgres DB)

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-26 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "boxes",
        sa.Column("box_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("box_label", sa.String(length=255), nullable=False),
        sa.Column("box_code", sa.String(), nullable=True),
        sa.Column("box_qr_filename", sa.Text(), nullable=True),
        sa.Column("box_qr_content", sa.LargeBinary(), nullable=True),
        sa.Column("box_qr_file_type", sa.Text(), nullable=True),
        sa.Column("box_size", sa.String(length=10), nullable=True),
        sa.PrimaryKeyConstraint("box_id"),
    )

    op.create_table(
        "categories",
        sa.Column("category_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("category_name", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("category_id"),
    )

    op.create_table(
        "vendors",
        sa.Column("vendor_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("vendor_name", sa.String(length=255), nullable=False),
        sa.Column("website", sa.String(length=255), nullable=True),
        sa.Column("contact_email", sa.String(length=255), nullable=True),
        sa.Column("phone_number", sa.String(length=50), nullable=True),
        sa.Column("vendor_icon_name", sa.Text(), nullable=True),
        sa.Column("vendor_icon_type", sa.Text(), nullable=True),
        sa.Column("vendor_icon_content", sa.LargeBinary(), nullable=True),
        sa.PrimaryKeyConstraint("vendor_id"),
    )

    op.create_table(
        "projects",
        sa.Column("project_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_name", sa.String(length=255), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_yt_project", sa.Boolean(), nullable=True, server_default=sa.text("false")),
        sa.Column("git_repository", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("project_id"),
    )

    op.create_table(
        "components",
        sa.Column("component_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("imaeg_name", sa.Text(), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("box_id", sa.Integer(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("date_added", sa.Date(), server_default=sa.text("CURRENT_DATE"), nullable=True),
        sa.Column("image_content", sa.LargeBinary(), nullable=True),
        sa.Column("image_type", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["box_id"], ["boxes.box_id"]),
        sa.ForeignKeyConstraint(["category_id"], ["categories.category_id"]),
        sa.PrimaryKeyConstraint("component_id"),
    )

    op.create_table(
        "orders",
        sa.Column("order_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("vendor_id", sa.Integer(), nullable=True),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("total_cost", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("delivery_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True, server_default="Pending"),
        sa.ForeignKeyConstraint(["vendor_id"], ["vendors.vendor_id"]),
        sa.PrimaryKeyConstraint("order_id"),
    )

    op.create_table(
        "order_parts",
        sa.Column("order_part_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=True),
        sa.Column("component_id", sa.Integer(), nullable=True),
        sa.Column("quantity_ordered", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("url", sa.String(length=8000), nullable=True),
        sa.ForeignKeyConstraint(["component_id"], ["components.component_id"]),
        sa.ForeignKeyConstraint(["order_id"], ["orders.order_id"]),
        sa.PrimaryKeyConstraint("order_part_id"),
    )

    op.create_table(
        "general_usage",
        sa.Column("usage_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("component_id", sa.Integer(), nullable=True),
        sa.Column("quantity_used", sa.Integer(), nullable=False),
        sa.Column("usage_date", sa.Date(), server_default=sa.text("CURRENT_DATE"), nullable=True),
        sa.Column("purpose", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["component_id"], ["components.component_id"]),
        sa.PrimaryKeyConstraint("usage_id"),
    )

    op.create_table(
        "project_components",
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("component_id", sa.Integer(), nullable=False),
        sa.Column("quantity_used", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(["component_id"], ["components.component_id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.project_id"]),
    )

    op.create_table(
        "video",
        sa.Column("video_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("script", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("publish_date", sa.DateTime(), nullable=True),
        sa.Column("projects_id", sa.Integer(), nullable=True),
        sa.Column("youtube_video_id", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["projects_id"], ["projects.project_id"]),
        sa.PrimaryKeyConstraint("video_id"),
        sa.UniqueConstraint("projects_id", name="unique_projects_id"),
    )

    op.create_table(
        "video_history",
        sa.Column("history_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("video_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("script", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=True),
        sa.Column("publish_date", sa.DateTime(), nullable=True),
        sa.Column("youtube_url", sa.String(length=255), nullable=True),
        sa.Column("is_project", sa.Boolean(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(["video_id"], ["video.video_id"]),
        sa.PrimaryKeyConstraint("history_id"),
    )

    op.create_table(
        "videostatus",
        sa.Column("status_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("video_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("date_changed", sa.DateTime(), server_default=sa.text("now()"), nullable=True),
        sa.ForeignKeyConstraint(["video_id"], ["video.video_id"]),
        sa.PrimaryKeyConstraint("status_id"),
    )


def downgrade() -> None:
    op.drop_table("videostatus")
    op.drop_table("video_history")
    op.drop_table("video")
    op.drop_table("project_components")
    op.drop_table("general_usage")
    op.drop_table("order_parts")
    op.drop_table("orders")
    op.drop_table("components")
    op.drop_table("projects")
    op.drop_table("vendors")
    op.drop_table("categories")
    op.drop_table("boxes")
