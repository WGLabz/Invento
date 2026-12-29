from urllib.parse import quote

from sqlalchemy import func, or_, select, union_all
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import (
    Box,
    Category,
    Component,
    GeneralUsage,
    Order,
    OrderPart,
    Project,
    ProjectComponent,
    Vendor,
)
from app.schemas.component import (
    ComponentCreate,
    ComponentGist,
    ComponentOut,
    ComponentProjectUsageItem,
    ComponentUpdate,
    GeneralUsageCreate,
    GeneralUsageOut,
    PurchaseHistoryItem,
)
from app.utils.files import delete_image_from_disk, escape_like, process_and_save_image


def _stock_subqueries():
    purchased = (
        select(
            OrderPart.component_id.label("component_id"),
            func.sum(OrderPart.quantity_ordered).label("purchased"),
            func.avg(OrderPart.unit_cost).label("avg_price"),
        )
        .group_by(OrderPart.component_id)
        .subquery()
    )
    usage_union = union_all(
        select(ProjectComponent.component_id, ProjectComponent.quantity_used),
        select(GeneralUsage.component_id, GeneralUsage.quantity_used),
    ).subquery()
    used = (
        select(
            usage_union.c.component_id.label("component_id"),
            func.sum(usage_union.c.quantity_used).label("used"),
        )
        .group_by(usage_union.c.component_id)
        .subquery()
    )
    return purchased, used


def _to_out(comp: Component, cat_name, box_label, box_code, purchased, used, avg_price):
    purchased_i = int(purchased or 0)
    used_i = int(used or 0)
    stock = purchased_i - used_i
    min_stock = int(comp.min_stock_level if comp.min_stock_level is not None else 1)
    if stock <= 0:
        status = "No Stock"
    elif stock <= min_stock:
        status = "Low Stock"
    else:
        status = "In Stock"
    return ComponentOut(
        id=comp.component_id,
        component_id=comp.component_id,
        name=comp.name,
        description=comp.description,
        date_added=comp.date_added,
        category_id=comp.category_id,
        box_id=comp.box_id,
        min_stock_level=min_stock,
        imaeg_name=comp.imaeg_name,
        image_type=comp.image_type,
        filename=(
            f"/api/v1/images/components/{comp.component_id}"
            + (f"?v={quote(comp.imaeg_name, safe='')}" if comp.imaeg_name else "")
            if comp.image_type or comp.imaeg_name
            else None
        ),
        category_name=cat_name,
        box_label=box_label,
        box_code=box_code,
        total_purchased=purchased_i,
        total_used=used_i,
        stock=stock,
        avg_unit_price=float(avg_price or 0),
        status=status,
    )


def list_components(
    db: Session,
    *,
    search: str | None = None,
    stock_status: str | None = None,
    category_id: int | None = None,
    box_id: int | None = None,
    sort_by: str = "name",
    offset: int = 0,
    limit: int = 25,
) -> tuple[list[ComponentOut], int]:
    if stock_status and stock_status not in {"in_stock", "low_stock", "no_stock"}:
        raise BadRequestError(
            f"Invalid stock_status '{stock_status}'. Expected: in_stock, low_stock, no_stock."
        )
    purchased, used = _stock_subqueries()
    stock_expr = func.coalesce(purchased.c.purchased, 0) - func.coalesce(used.c.used, 0)
    stmt = (
        select(
            Component,
            Category.category_name,
            Box.box_label,
            Box.box_code,
            purchased.c.purchased,
            used.c.used,
            purchased.c.avg_price,
        )
        .outerjoin(Category, Category.category_id == Component.category_id)
        .outerjoin(Box, Box.box_id == Component.box_id)
        .outerjoin(purchased, purchased.c.component_id == Component.component_id)
        .outerjoin(used, used.c.component_id == Component.component_id)
    )
    total_stmt = (
        select(func.count(Component.component_id))
        .outerjoin(Category, Category.category_id == Component.category_id)
        .outerjoin(Box, Box.box_id == Component.box_id)
        .outerjoin(purchased, purchased.c.component_id == Component.component_id)
        .outerjoin(used, used.c.component_id == Component.component_id)
    )
    if search:
        pattern = f"%{escape_like(search)}%"
        flt = or_(
            Component.name.ilike(pattern, escape="\\"),
            Category.category_name.ilike(pattern, escape="\\"),
            Box.box_label.ilike(pattern, escape="\\"),
        )
        stmt = stmt.where(flt)
        total_stmt = total_stmt.where(flt)

    if category_id is not None:
        stmt = stmt.where(Component.category_id == category_id)
        total_stmt = total_stmt.where(Component.category_id == category_id)

    if box_id is not None:
        stmt = stmt.where(Component.box_id == box_id)
        total_stmt = total_stmt.where(Component.box_id == box_id)

    if stock_status == "in_stock":
        stmt = stmt.where(stock_expr > 0)
        total_stmt = total_stmt.where(stock_expr > 0)
    elif stock_status == "low_stock":
        low_flt = (stock_expr > 0) & (stock_expr <= Component.min_stock_level)
        stmt = stmt.where(low_flt)
        total_stmt = total_stmt.where(low_flt)
    elif stock_status == "no_stock":
        stmt = stmt.where(stock_expr <= 0)
        total_stmt = total_stmt.where(stock_expr <= 0)

    order_map = {
        "name": Component.name.asc(),
        "stock_asc": stock_expr.asc(),
        "stock_desc": stock_expr.desc(),
        "newest": Component.component_id.desc(),
    }
    if sort_by not in order_map:
        raise BadRequestError(
            f"Invalid sort_by '{sort_by}'. Expected: {', '.join(order_map)}."
        )

    total = db.scalar(total_stmt) or 0
    rows = db.execute(stmt.order_by(order_map[sort_by]).offset(offset).limit(limit)).all()
    return [_to_out(*row) for row in rows], total


def get_component(db: Session, component_id: int) -> ComponentOut:
    purchased, used = _stock_subqueries()
    row = db.execute(
        select(
            Component,
            Category.category_name,
            Box.box_label,
            Box.box_code,
            purchased.c.purchased,
            used.c.used,
            purchased.c.avg_price,
        )
        .outerjoin(Category, Category.category_id == Component.category_id)
        .outerjoin(Box, Box.box_id == Component.box_id)
        .outerjoin(purchased, purchased.c.component_id == Component.component_id)
        .outerjoin(used, used.c.component_id == Component.component_id)
        .where(Component.component_id == component_id)
    ).first()
    if not row:
        raise NotFoundError(f"Component {component_id} not found")
    return _to_out(*row)


def get_component_gist(db: Session) -> ComponentGist:
    purchased, used = _stock_subqueries()
    stock_expr = func.coalesce(purchased.c.purchased, 0) - func.coalesce(used.c.used, 0)
    row = db.execute(
        select(
            func.count(Component.component_id),
            func.count(Component.component_id).filter(stock_expr > 0),
            func.count(Component.component_id).filter(
                (stock_expr > 0) & (stock_expr <= Component.min_stock_level)
            ),
            func.count(Component.component_id).filter(stock_expr <= 0),
        )
        .select_from(Component)
        .outerjoin(purchased, purchased.c.component_id == Component.component_id)
        .outerjoin(used, used.c.component_id == Component.component_id)
    ).one()
    return ComponentGist(
        total_items=int(row[0] or 0),
        in_stock=int(row[1] or 0),
        low_stock=int(row[2] or 0),
        no_stock=int(row[3] or 0),
    )


def _validate_component_refs(db: Session, category_id: int | None, box_id: int | None) -> None:
    if category_id is not None and not db.get(Category, category_id):
        raise NotFoundError(f"Category {category_id} not found")
    if box_id is not None and not db.get(Box, box_id):
        raise NotFoundError(f"Box {box_id} not found")


def create_component(db: Session, payload: ComponentCreate) -> ComponentOut:
    _validate_component_refs(db, payload.category_id, payload.box_id)
    comp = Component(
        name=payload.name,
        description=payload.description,
        category_id=payload.category_id,
        box_id=payload.box_id,
        min_stock_level=payload.min_stock_level,
        imaeg_name=payload.imaeg_name,
        image_type=payload.image_type,
        image_content=None,
    )
    db.add(comp)
    db.flush()
    new_filename: str | None = None
    if payload.image_content_base64:
        try:
            new_filename, final_ext = process_and_save_image(
                "components",
                comp.component_id,
                payload.image_content_base64,
                payload.image_type,
            )
            comp.imaeg_name = new_filename
            comp.image_type = final_ext
        except Exception:
            db.rollback()
            raise
    try:
        db.commit()
    except Exception:
        db.rollback()
        if new_filename:
            delete_image_from_disk("components", new_filename)
        raise
    db.refresh(comp)
    return get_component(db, comp.component_id)


def update_component(
    db: Session, component_id: int, payload: ComponentUpdate
) -> ComponentOut:
    comp = db.get(Component, component_id)
    if not comp:
        raise NotFoundError(f"Component {component_id} not found")
    data = payload.model_dump(exclude_unset=True)
    _validate_component_refs(db, data.get("category_id"), data.get("box_id"))
    old_filename = comp.imaeg_name
    new_filename: str | None = None
    replace_or_clear_image = False

    if "image_content_base64" in data:
        raw_b64 = data.pop("image_content_base64")
        replace_or_clear_image = True
        if raw_b64:
            declared_ext = data.get("image_type") or comp.image_type
            new_filename, final_ext = process_and_save_image(
                "components", component_id, raw_b64, declared_ext
            )
            comp.imaeg_name = new_filename
            comp.image_type = final_ext
            comp.image_content = None
            data.pop("imaeg_name", None)
            data.pop("image_type", None)
        else:
            comp.imaeg_name = None
            comp.image_type = None
            comp.image_content = None
            data.pop("imaeg_name", None)
            data.pop("image_type", None)

    for field, value in data.items():
        setattr(comp, field, value)
    try:
        db.commit()
    except Exception:
        db.rollback()
        if new_filename:
            delete_image_from_disk("components", new_filename)
        raise
    if replace_or_clear_image and old_filename and old_filename != new_filename:
        delete_image_from_disk("components", old_filename)
    return get_component(db, component_id)


def delete_component(db: Session, component_id: int) -> None:
    comp = db.get(Component, component_id)
    if not comp:
        raise NotFoundError(f"Component {component_id} not found")
    in_orders = db.scalar(
        select(OrderPart.order_part_id).where(OrderPart.component_id == component_id).limit(1)
    )
    if in_orders is not None:
        raise ConflictError("Cannot delete component referenced by orders")
    in_projects = db.scalar(
        select(ProjectComponent.project_id)
        .where(ProjectComponent.component_id == component_id)
        .limit(1)
    )
    if in_projects is not None:
        raise ConflictError("Cannot delete component used by projects")
    in_usage = db.scalar(
        select(GeneralUsage.usage_id).where(GeneralUsage.component_id == component_id).limit(1)
    )
    if in_usage is not None:
        raise ConflictError("Cannot delete component with usage history")
    old_filename = comp.imaeg_name
    db.delete(comp)
    db.commit()
    if old_filename:
        delete_image_from_disk("components", old_filename)


def delete_general_usage(db: Session, component_id: int, usage_id: int) -> None:
    usage = db.scalar(
        select(GeneralUsage).where(
            GeneralUsage.usage_id == usage_id,
            GeneralUsage.component_id == component_id,
        )
    )
    if not usage:
        raise NotFoundError(f"Usage record {usage_id} not found")
    db.delete(usage)
    db.commit()


def add_general_usage(
    db: Session, component_id: int, payload: GeneralUsageCreate
) -> GeneralUsageOut:
    if not db.get(Component, component_id):
        raise NotFoundError(f"Component {component_id} not found")
    usage = GeneralUsage(
        component_id=component_id,
        quantity_used=payload.quantity_used,
        purpose=payload.purpose,
    )
    db.add(usage)
    db.commit()
    db.refresh(usage)
    return GeneralUsageOut.model_validate(usage)


def list_general_usage(db: Session, component_id: int) -> list[GeneralUsageOut]:
    rows = db.scalars(
        select(GeneralUsage)
        .where(GeneralUsage.component_id == component_id)
        .order_by(GeneralUsage.usage_date.desc())
    ).all()
    return [GeneralUsageOut.model_validate(r) for r in rows]


def list_purchase_history(db: Session, component_id: int) -> list[PurchaseHistoryItem]:
    rows = db.execute(
        select(OrderPart, Order, Vendor)
        .join(Order, OrderPart.order_id == Order.order_id)
        .join(Vendor, Order.vendor_id == Vendor.vendor_id)
        .where(OrderPart.component_id == component_id)
        .order_by(Order.order_date.desc())
    ).all()
    return [
        PurchaseHistoryItem(
            order_part_id=op.order_part_id,
            order_id=op.order_id,
            quantity_ordered=op.quantity_ordered,
            unit_cost=float(op.unit_cost),
            url=op.url,
            order_date=o.order_date,
            delivery_date=o.delivery_date,
            order_status=o.status,
            vendor_id=v.vendor_id,
            vendor_name=v.vendor_name,
            contact_email=v.contact_email,
            phone_number=v.phone_number,
            total_cost=float(op.quantity_ordered * op.unit_cost),
        )
        for op, o, v in rows
    ]


def list_usage_history(
    db: Session,
    *,
    search: str | None = None,
    component_id: int | None = None,
    limit: int = 25,
) -> list[dict]:
    """Return combined project + general usage events, newest first."""
    proj_stmt = (
        select(ProjectComponent, Project, Component.name)
        .join(Project, ProjectComponent.project_id == Project.project_id)
        .join(Component, Component.component_id == ProjectComponent.component_id)
    )
    gen_stmt = select(GeneralUsage, Component.name).join(
        Component, Component.component_id == GeneralUsage.component_id
    )
    if component_id is not None:
        proj_stmt = proj_stmt.where(ProjectComponent.component_id == component_id)
        gen_stmt = gen_stmt.where(GeneralUsage.component_id == component_id)
    if search:
        pattern = f"%{escape_like(search)}%"
        proj_stmt = proj_stmt.where(Component.name.ilike(pattern, escape="\\"))
        gen_stmt = gen_stmt.where(Component.name.ilike(pattern, escape="\\"))

    events: list[dict] = []
    for pc, proj, cname in db.execute(proj_stmt).all():
        eff_date = pc.date or proj.end_date or proj.start_date
        events.append(
            {
                "usage_type": "project",
                "component_id": pc.component_id,
                "component_name": cname,
                "quantity_used": pc.quantity_used,
                "date": eff_date.isoformat() if eff_date else None,
                "project_id": proj.project_id,
                "project_name": proj.project_name,
                "project_status": proj.status,
                "usage_id": None,
                "purpose": None,
            }
        )
    for gu, cname in db.execute(gen_stmt).all():
        eff_date = gu.usage_date.date() if gu.usage_date else None
        events.append(
            {
                "usage_type": "general",
                "component_id": gu.component_id,
                "component_name": cname,
                "quantity_used": gu.quantity_used,
                "date": eff_date.isoformat() if eff_date else None,
                "project_id": None,
                "project_name": None,
                "project_status": None,
                "usage_id": gu.usage_id,
                "purpose": gu.purpose,
            }
        )

    events.sort(key=lambda e: e["date"] or "", reverse=True)
    return events[:limit]


def list_project_usage(db: Session, component_id: int) -> list[ComponentProjectUsageItem]:
    rows = db.execute(
        select(ProjectComponent, Project)
        .join(Project, ProjectComponent.project_id == Project.project_id)
        .where(ProjectComponent.component_id == component_id)
        .order_by(ProjectComponent.date.desc().nulls_last())
    ).all()
    return [
        ComponentProjectUsageItem(
            project_id=pc.project_id,
            component_id=pc.component_id,
            quantity_used=pc.quantity_used,
            date=pc.date,
            project_name=p.project_name,
            project_status=p.status,
            start_date=p.start_date,
            end_date=p.end_date,
            is_yt_project=p.is_yt_project,
            git_repository=p.git_repository,
        )
        for pc, p in rows
    ]
