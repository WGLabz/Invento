from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, NotFoundError
from app.models import Category, Component, Order, OrderPart, Vendor
from app.schemas.order import (
    OrderCreate,
    OrderDetailOut,
    OrderMeta,
    OrderOut,
    OrderPartOut,
    OrderUpdate,
)
from app.utils.files import escape_like

VALID_ORDER_STATUSES = ("Pending", "Confirmed", "Shipped", "Delivered", "Cancelled")
_VALID_ORDER_STATUSES_LOWER = {s.lower() for s in VALID_ORDER_STATUSES}


def list_orders(
    db: Session,
    *,
    search: str | None = None,
    status: str | None = None,
    sort_by: str = "newest",
    offset: int = 0,
    limit: int = 25,
) -> tuple[list[OrderOut], int]:
    order_map = {
        "newest": (Order.order_date.desc().nulls_last(), Order.order_id.desc()),
        "oldest": (Order.order_date.asc().nulls_last(), Order.order_id.asc()),
        "cost_desc": (Order.total_cost.desc().nulls_last(), Order.order_id.desc()),
        "cost_asc": (Order.total_cost.asc().nulls_last(), Order.order_id.asc()),
    }
    if sort_by not in order_map:
        raise BadRequestError(
            f"Invalid sort_by '{sort_by}'. Expected: {', '.join(order_map)}."
        )
    part_stats = (
        select(
            OrderPart.order_id,
            func.count(func.distinct(OrderPart.component_id)).label("item_count"),
            func.coalesce(func.sum(OrderPart.quantity_ordered * OrderPart.unit_cost), 0).label(
                "total_value"
            ),
        )
        .group_by(OrderPart.order_id)
        .subquery()
    )
    stmt = (
        select(
            Order,
            Vendor.vendor_name,
            func.coalesce(part_stats.c.item_count, 0),
            func.coalesce(part_stats.c.total_value, 0),
        )
        .outerjoin(Vendor, Vendor.vendor_id == Order.vendor_id)
        .outerjoin(part_stats, part_stats.c.order_id == Order.order_id)
    )
    total_stmt = select(func.count(Order.order_id)).outerjoin(
        Vendor, Vendor.vendor_id == Order.vendor_id
    )
    if search:
        term = search.strip()
        stripped_id = term.lstrip("#")
        pattern = f"%{escape_like(term)}%"
        if stripped_id.isdigit():
            flt = or_(
                Order.order_id == int(stripped_id),
                Vendor.vendor_name.ilike(pattern, escape="\\"),
            )
        else:
            flt = Vendor.vendor_name.ilike(pattern, escape="\\")
        stmt = stmt.where(flt)
        total_stmt = total_stmt.where(flt)
    if status:
        norm_status = status.strip()
        if norm_status.lower() not in _VALID_ORDER_STATUSES_LOWER:
            raise BadRequestError(
                f"Invalid status '{status}'. Expected: {', '.join(VALID_ORDER_STATUSES)}."
            )
        stmt = stmt.where(func.lower(Order.status) == norm_status.lower())
        total_stmt = total_stmt.where(func.lower(Order.status) == norm_status.lower())

    total = db.scalar(total_stmt) or 0
    rows = db.execute(
        stmt.order_by(*order_map[sort_by]).offset(offset).limit(limit)
    ).all()
    items = [
        OrderOut(
            order_id=o.order_id,
            vendor_id=o.vendor_id,
            vendor_name=vname,
            order_date=o.order_date,
            delivery_date=o.delivery_date,
            total_cost=o.total_cost,
            status=o.status,
            item_count=int(cnt),
            total_value=Decimal(str(val)),
        )
        for o, vname, cnt, val in rows
    ]
    return items, total


def get_order(db: Session, order_id: int) -> OrderDetailOut:
    row = db.execute(
        select(Order, Vendor.vendor_name)
        .outerjoin(Vendor, Vendor.vendor_id == Order.vendor_id)
        .where(Order.order_id == order_id)
    ).first()
    if not row:
        raise NotFoundError(f"Order {order_id} not found")
    order, vendor_name = row
    part_rows = db.execute(
        select(OrderPart, Component.name, Category.category_name)
        .outerjoin(Component, Component.component_id == OrderPart.component_id)
        .outerjoin(Category, Category.category_id == Component.category_id)
        .where(OrderPart.order_id == order_id)
    ).all()
    parts = [
        OrderPartOut(
            order_part_id=op.order_part_id,
            order_id=op.order_id,
            component_id=op.component_id,
            component_name=cname,
            category_name=catname,
            quantity_ordered=op.quantity_ordered,
            unit_cost=op.unit_cost,
            url=op.url,
            line_total=op.unit_cost * op.quantity_ordered,
        )
        for op, cname, catname in part_rows
    ]
    total_val = sum((p.line_total for p in parts), Decimal("0"))
    return OrderDetailOut(
        order_id=order.order_id,
        vendor_id=order.vendor_id,
        vendor_name=vendor_name,
        order_date=order.order_date,
        delivery_date=order.delivery_date,
        total_cost=order.total_cost,
        status=order.status,
        item_count=len(parts),
        total_value=total_val,
        parts=parts,
    )


def get_order_meta(db: Session) -> OrderMeta:
    total = db.scalar(select(func.count(Order.order_id))) or 0
    pending = db.scalar(select(func.count(Order.order_id)).where(Order.status == "Pending")) or 0
    delivered = (
        db.scalar(select(func.count(Order.order_id)).where(Order.status == "Delivered")) or 0
    )
    spent = db.scalar(select(func.coalesce(func.sum(Order.total_cost), 0))) or Decimal("0")
    return OrderMeta(
        total_orders=total,
        pending_orders=pending,
        delivered_orders=delivered,
        total_spent=Decimal(str(spent)),
    )


def create_order(db: Session, payload: OrderCreate) -> OrderDetailOut:
    if payload.vendor_id is not None and not db.get(Vendor, payload.vendor_id):
        raise NotFoundError(f"Vendor {payload.vendor_id} not found")
    for part in payload.parts:
        if not db.get(Component, part.component_id):
            raise NotFoundError(f"Component {part.component_id} not found")
    computed = sum((p.unit_cost * p.quantity_ordered for p in payload.parts), Decimal("0"))
    order = Order(
        vendor_id=payload.vendor_id,
        order_date=payload.order_date,
        delivery_date=payload.delivery_date,
        total_cost=payload.total_cost if payload.total_cost is not None else computed,
        status=payload.status,
    )
    for part in payload.parts:
        order.parts.append(
            OrderPart(
                component_id=part.component_id,
                quantity_ordered=part.quantity_ordered,
                unit_cost=part.unit_cost,
                url=part.url,
            )
        )
    db.add(order)
    db.commit()
    db.refresh(order)
    return get_order(db, order.order_id)


def update_order(db: Session, order_id: int, payload: OrderUpdate) -> OrderDetailOut:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError(f"Order {order_id} not found")
    data = payload.model_dump(exclude_unset=True)
    parts_data = data.pop("parts", None)
    if data.get("vendor_id") is not None and not db.get(Vendor, data["vendor_id"]):
        raise NotFoundError(f"Vendor {data['vendor_id']} not found")
    if parts_data is not None:
        for part in payload.parts or []:
            if not db.get(Component, part.component_id):
                raise NotFoundError(f"Component {part.component_id} not found")
        order.parts.clear()
        for part in payload.parts or []:
            order.parts.append(
                OrderPart(
                    component_id=part.component_id,
                    quantity_ordered=part.quantity_ordered,
                    unit_cost=part.unit_cost,
                    url=part.url,
                )
            )
        if "total_cost" not in data:
            order.total_cost = sum(
                (p.unit_cost * p.quantity_ordered for p in payload.parts or []), Decimal("0")
            )
    for field, value in data.items():
        setattr(order, field, value)
    db.commit()
    return get_order(db, order_id)


def delete_order(db: Session, order_id: int) -> None:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError(f"Order {order_id} not found")
    db.delete(order)
    db.commit()
