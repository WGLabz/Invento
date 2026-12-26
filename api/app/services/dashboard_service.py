from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select, union_all
from sqlalchemy.orm import Session

from app.models import (
    Box,
    Category,
    Component,
    GeneralUsage,
    Order,
    Project,
    ProjectComponent,
    Vendor,
    Video,
)
from app.schemas.dashboard import (
    ActivityItem,
    CategoryDistributionItem,
    DashboardStats,
    TopComponentItem,
    TrendItem,
)


def get_stats(db: Session) -> DashboardStats:
    return DashboardStats(
        total_components=db.scalar(select(func.count(Component.component_id))) or 0,
        total_categories=db.scalar(select(func.count(Category.category_id))) or 0,
        total_orders=db.scalar(select(func.count(Order.order_id))) or 0,
        total_storage_boxes=db.scalar(select(func.count(Box.box_id))) or 0,
        active_projects=(
            db.scalar(select(func.count(Project.project_id)).where(Project.status != "COMPLETE"))
            or 0
        ),
        youtube_projects=(
            db.scalar(
                select(func.count(Project.project_id)).where(Project.is_yt_project.is_(True))
            )
            or 0
        ),
        total_vendors=db.scalar(select(func.count(Vendor.vendor_id))) or 0,
        pending_orders=(
            db.scalar(select(func.count(Order.order_id)).where(Order.status == "Pending")) or 0
        ),
        total_order_value=Decimal(
            str(db.scalar(select(func.coalesce(func.sum(Order.total_cost), 0))) or 0)
        ),
        published_videos=(
            db.scalar(select(func.count(Video.video_id)).where(Video.status == "Published")) or 0
        ),
    )


def get_top_components(db: Session, limit: int = 10) -> list[TopComponentItem]:
    usage_union = union_all(
        select(
            GeneralUsage.component_id.label("component_id"),
            GeneralUsage.quantity_used.label("quantity_used"),
        ),
        select(
            ProjectComponent.component_id.label("component_id"),
            ProjectComponent.quantity_used.label("quantity_used"),
        ),
    ).subquery()
    rows = db.execute(
        select(
            Component.component_id,
            Component.name,
            Category.category_name,
            Box.box_label,
            func.coalesce(func.sum(usage_union.c.quantity_used), 0).label("total_qty"),
            func.count().label("usage_cnt"),
        )
        .outerjoin(Category, Category.category_id == Component.category_id)
        .outerjoin(Box, Box.box_id == Component.box_id)
        .join(usage_union, usage_union.c.component_id == Component.component_id)
        .group_by(Component.component_id, Component.name, Category.category_name, Box.box_label)
        .order_by(func.sum(usage_union.c.quantity_used).desc())
        .limit(limit)
    ).all()
    return [
        TopComponentItem(
            component_id=cid,
            component_name=name,
            category_name=cat,
            box_label=box,
            total_quantity_used=int(qty),
            usage_count=int(cnt),
        )
        for cid, name, cat, box, qty, cnt in rows
    ]


def get_category_distribution(db: Session, limit: int = 10) -> list[CategoryDistributionItem]:
    total_components = db.scalar(select(func.count(Component.component_id))) or 0
    rows = db.execute(
        select(
            Category.category_id,
            Category.category_name,
            func.count(Component.component_id).label("cnt"),
        )
        .join(Component, Component.category_id == Category.category_id)
        .group_by(Category.category_id, Category.category_name)
        .order_by(func.count(Component.component_id).desc())
        .limit(limit)
    ).all()
    return [
        CategoryDistributionItem(
            category_id=cid,
            category_name=cname,
            component_count=int(cnt),
            percentage=round((cnt / total_components) * 100, 1) if total_components else 0.0,
        )
        for cid, cname, cnt in rows
    ]


def get_component_trend(db: Session) -> list[TrendItem]:
    month_expr = func.date_trunc("month", Component.date_added)
    rows = db.execute(
        select(
            func.to_char(month_expr, "Mon YYYY"),
            func.to_char(month_expr, "YYYY-MM"),
            func.count(Component.component_id),
            func.count(func.distinct(Component.category_id)),
        )
        .group_by(month_expr)
        .order_by(month_expr.desc())
        .limit(6)
    ).all()
    return [
        TrendItem(
            month=m,
            month_key=mk,
            components_added=int(c),
            categories_used=int(cats),
        )
        for m, mk, c, cats in rows
    ]


def _format_time_ago(d: date) -> str:
    days = (datetime.now(UTC).date() - d).days
    if days <= 0:
        return "Today"
    if days == 1:
        return "1 day ago"
    if days < 7:
        return f"{days} days ago"
    return d.strftime("%b %d, %Y")


def get_recent_activities(db: Session, limit: int = 10) -> list[ActivityItem]:
    events: list[tuple[date, ActivityItem]] = []

    comp_rows = db.execute(
        select(Component.name, Component.date_added, Category.category_name)
        .outerjoin(Category, Component.category_id == Category.category_id)
        .where(Component.date_added.is_not(None))
        .order_by(Component.date_added.desc())
        .limit(limit)
    ).all()
    for name, d, cat in comp_rows:
        events.append(
            (
                d,
                ActivityItem(
                    activity_type="component_added",
                    activity_title=f"Component Added: {name}",
                    activity_details=f"Category: {cat or 'Uncategorized'}",
                    activity_date=d.isoformat(),
                    color="success",
                    time_ago=_format_time_ago(d),
                ),
            )
        )

    order_rows = db.execute(
        select(Order.order_id, Order.order_date, Order.status, Vendor.vendor_name)
        .outerjoin(Vendor, Order.vendor_id == Vendor.vendor_id)
        .order_by(Order.order_date.desc())
        .limit(limit)
    ).all()
    for oid, d, status, vname in order_rows:
        events.append(
            (
                d,
                ActivityItem(
                    activity_type="order_created",
                    activity_title=f"Order #{oid}: {vname or 'Unknown vendor'}",
                    activity_details=f"Status: {status or 'Pending'}",
                    activity_date=d.isoformat(),
                    color="info",
                    time_ago=_format_time_ago(d),
                ),
            )
        )

    events.sort(key=lambda item: item[0], reverse=True)
    return [item for _, item in events[:limit]]
