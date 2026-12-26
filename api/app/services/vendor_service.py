from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Order, Vendor
from app.schemas.vendor import VendorCreate, VendorMeta, VendorOut, VendorUpdate
from app.utils.files import decode_base64_optional, escape_like


def _vendor_to_out(v: Vendor, order_count: int = 0, total_spent: float = 0.0) -> VendorOut:
    return VendorOut(
        vendor_id=v.vendor_id,
        vendor_name=v.vendor_name,
        website=v.website,
        contact_email=v.contact_email,
        phone_number=v.phone_number,
        vendor_icon_name=v.vendor_icon_name,
        vendor_icon_type=v.vendor_icon_type,
        icon_url=(
            f"/api/v1/images/vendors/{v.vendor_id}"
            if v.vendor_icon_type or v.vendor_icon_name
            else None
        ),
        order_count=int(order_count or 0),
        total_spent=float(total_spent or 0),
    )


def list_vendors(
    db: Session, *, search: str | None = None, offset: int = 0, limit: int = 25
) -> tuple[list[VendorOut], int]:
    stats_sub = (
        select(
            Order.vendor_id,
            func.count(Order.order_id).label("order_count"),
            func.coalesce(func.sum(Order.total_cost), 0).label("total_spent"),
        )
        .group_by(Order.vendor_id)
        .subquery()
    )
    stmt = select(
        Vendor,
        func.coalesce(stats_sub.c.order_count, 0),
        func.coalesce(stats_sub.c.total_spent, 0),
    ).outerjoin(stats_sub, stats_sub.c.vendor_id == Vendor.vendor_id)
    total_stmt = select(func.count(Vendor.vendor_id))

    if search:
        pattern = f"%{escape_like(search)}%"
        flt = or_(
            Vendor.vendor_name.ilike(pattern, escape="\\"),
            Vendor.contact_email.ilike(pattern, escape="\\"),
        )
        stmt = stmt.where(flt)
        total_stmt = total_stmt.where(flt)

    total = db.scalar(total_stmt) or 0
    rows = db.execute(
        stmt.order_by(Vendor.vendor_name.asc()).offset(offset).limit(limit)
    ).all()
    return [_vendor_to_out(v, int(cnt), float(spent)) for v, cnt, spent in rows], total


def get_vendor(db: Session, vendor_id: int) -> VendorOut:
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise NotFoundError(f"Vendor {vendor_id} not found")
    cnt, spent = db.execute(
        select(
            func.count(Order.order_id),
            func.coalesce(func.sum(Order.total_cost), 0),
        ).where(Order.vendor_id == vendor_id)
    ).one()
    return _vendor_to_out(vendor, int(cnt or 0), float(spent or 0))


def get_vendor_meta(db: Session) -> VendorMeta:
    total = db.scalar(select(func.count(Vendor.vendor_id))) or 0
    active = (
        db.scalar(
            select(func.count(func.distinct(Order.vendor_id))).where(
                Order.vendor_id.is_not(None)
            )
        )
        or 0
    )
    total_orders = db.scalar(select(func.count(Order.order_id))) or 0
    with_icons = (
        db.scalar(
            select(func.count(Vendor.vendor_id)).where(
                or_(Vendor.vendor_icon_type.is_not(None), Vendor.vendor_icon_name.is_not(None))
            )
        )
        or 0
    )
    spent = db.scalar(select(func.coalesce(func.sum(Order.total_cost), 0))) or 0
    return VendorMeta(
        total_vendors=total,
        active_vendors=active,
        total_orders=total_orders,
        vendors_with_icons=with_icons,
        total_spent=float(spent),
    )


def create_vendor(db: Session, payload: VendorCreate) -> VendorOut:
    vendor = Vendor(
        vendor_name=payload.vendor_name,
        website=payload.website,
        contact_email=payload.contact_email,
        phone_number=payload.phone_number,
        vendor_icon_name=payload.vendor_icon_name,
        vendor_icon_type=payload.vendor_icon_type,
        vendor_icon_content=decode_base64_optional(payload.vendor_icon_content_base64),
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return _vendor_to_out(vendor, 0, 0.0)


def update_vendor(db: Session, vendor_id: int, payload: VendorUpdate) -> VendorOut:
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise NotFoundError(f"Vendor {vendor_id} not found")
    data = payload.model_dump(exclude_unset=True)
    if "vendor_icon_content_base64" in data:
        vendor.vendor_icon_content = decode_base64_optional(
            data.pop("vendor_icon_content_base64")
        )
    for field, value in data.items():
        setattr(vendor, field, value)
    db.commit()
    db.refresh(vendor)
    return get_vendor(db, vendor_id)


def delete_vendor(db: Session, vendor_id: int) -> None:
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise NotFoundError(f"Vendor {vendor_id} not found")
    in_use = db.scalar(select(Order.order_id).where(Order.vendor_id == vendor_id).limit(1))
    if in_use is not None:
        raise ConflictError("Cannot delete vendor with existing orders")
    db.delete(vendor)
    db.commit()
