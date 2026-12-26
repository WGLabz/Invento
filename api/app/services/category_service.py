from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Category, Component
from app.schemas.category import CategoryCreate, CategoryMeta, CategoryOut, CategoryUpdate
from app.utils.files import escape_like


def list_categories(
    db: Session, *, search: str | None = None, offset: int = 0, limit: int = 25
) -> tuple[list[CategoryOut], int]:
    count_sub = (
        select(Component.category_id, func.count(Component.component_id).label("cnt"))
        .group_by(Component.category_id)
        .subquery()
    )
    stmt = select(Category, func.coalesce(count_sub.c.cnt, 0)).outerjoin(
        count_sub, count_sub.c.category_id == Category.category_id
    )
    total_stmt = select(func.count(Category.category_id))

    if search:
        flt = Category.category_name.ilike(f"%{escape_like(search)}%", escape="\\")
        stmt = stmt.where(flt)
        total_stmt = total_stmt.where(flt)

    total = db.scalar(total_stmt) or 0
    rows = db.execute(
        stmt.order_by(Category.category_name.asc()).offset(offset).limit(limit)
    ).all()
    items = [
        CategoryOut(
            category_id=cat.category_id,
            category_name=cat.category_name,
            component_count=int(cnt),
        )
        for cat, cnt in rows
    ]
    return items, total


def get_category(db: Session, category_id: int) -> CategoryOut:
    cat = db.get(Category, category_id)
    if not cat:
        raise NotFoundError(f"Category {category_id} not found")
    cnt = db.scalar(
        select(func.count(Component.component_id)).where(Component.category_id == category_id)
    )
    return CategoryOut(
        category_id=cat.category_id,
        category_name=cat.category_name,
        component_count=int(cnt or 0),
    )


def get_category_meta(db: Session) -> CategoryMeta:
    total = db.scalar(select(func.count(Category.category_id))) or 0
    active = (
        db.scalar(
            select(func.count(func.distinct(Component.category_id))).where(
                Component.category_id.is_not(None)
            )
        )
        or 0
    )
    total_components = (
        db.scalar(
            select(func.count(Component.component_id)).where(Component.category_id.is_not(None))
        )
        or 0
    )
    largest = db.scalar(
        select(Category.category_name)
        .outerjoin(Component, Component.category_id == Category.category_id)
        .group_by(Category.category_id, Category.category_name)
        .order_by(func.count(Component.component_id).desc())
        .limit(1)
    )
    return CategoryMeta(
        total_categories=total,
        active_categories=active,
        empty_categories=max(total - active, 0),
        total_components=total_components,
        largest_category=largest,
    )


def create_category(db: Session, payload: CategoryCreate) -> CategoryOut:
    existing = db.scalar(
        select(Category).where(func.lower(Category.category_name) == payload.category_name.lower())
    )
    if existing:
        raise ConflictError(f"Category '{payload.category_name}' already exists")
    cat = Category(category_name=payload.category_name)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return CategoryOut(category_id=cat.category_id, category_name=cat.category_name)


def update_category(db: Session, category_id: int, payload: CategoryUpdate) -> CategoryOut:
    cat = db.get(Category, category_id)
    if not cat:
        raise NotFoundError(f"Category {category_id} not found")
    existing = db.scalar(
        select(Category).where(
            func.lower(Category.category_name) == payload.category_name.lower(),
            Category.category_id != category_id,
        )
    )
    if existing:
        raise ConflictError(f"Category '{payload.category_name}' already exists")
    cat.category_name = payload.category_name
    db.commit()
    db.refresh(cat)
    return get_category(db, category_id)


def delete_category(db: Session, category_id: int) -> None:
    cat = db.get(Category, category_id)
    if not cat:
        raise NotFoundError(f"Category {category_id} not found")
    in_use = db.scalar(
        select(Component.component_id).where(Component.category_id == category_id).limit(1)
    )
    if in_use is not None:
        raise ConflictError("Cannot delete category with assigned components")
    db.delete(cat)
    db.commit()
