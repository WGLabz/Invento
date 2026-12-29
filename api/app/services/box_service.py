from urllib.parse import quote

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Box, Component
from app.schemas.box import BoxCreate, BoxMeta, BoxOut, BoxUpdate
from app.utils.files import delete_image_from_disk, escape_like, process_and_save_image


def _box_to_out(box: Box, component_count: int = 0) -> BoxOut:
    return BoxOut(
        box_id=box.box_id,
        box_label=box.box_label,
        box_code=box.box_code,
        box_size=box.box_size,
        box_qr_file_type=box.box_qr_file_type,
        box_qr_filename=box.box_qr_filename,
        qr_url=(
            f"/api/v1/images/boxes/{box.box_id}"
            + (f"?v={quote(box.box_qr_filename, safe='')}" if box.box_qr_filename else "")
            if box.box_qr_file_type or box.box_qr_filename
            else None
        ),
        component_count=int(component_count or 0),
    )


def list_boxes(
    db: Session, *, search: str | None = None, offset: int = 0, limit: int = 25
) -> tuple[list[BoxOut], int]:
    count_sub = (
        select(Component.box_id, func.count(Component.component_id).label("cnt"))
        .group_by(Component.box_id)
        .subquery()
    )
    stmt = select(Box, func.coalesce(count_sub.c.cnt, 0)).outerjoin(
        count_sub, count_sub.c.box_id == Box.box_id
    )
    total_stmt = select(func.count(Box.box_id))

    if search:
        pattern = f"%{escape_like(search)}%"
        flt = or_(
            Box.box_label.ilike(pattern, escape="\\"),
            Box.box_code.ilike(pattern, escape="\\"),
        )
        stmt = stmt.where(flt)
        total_stmt = total_stmt.where(flt)

    total = db.scalar(total_stmt) or 0
    rows = db.execute(stmt.order_by(Box.box_label.asc()).offset(offset).limit(limit)).all()
    return [_box_to_out(box, int(cnt)) for box, cnt in rows], total


def get_box(db: Session, box_id: int) -> BoxOut:
    box = db.get(Box, box_id)
    if not box:
        raise NotFoundError(f"Box {box_id} not found")
    cnt = db.scalar(select(func.count(Component.component_id)).where(Component.box_id == box_id))
    return _box_to_out(box, int(cnt or 0))


def get_box_meta(db: Session) -> BoxMeta:
    total = db.scalar(select(func.count(Box.box_id))) or 0
    used = (
        db.scalar(
            select(func.count(func.distinct(Component.box_id))).where(
                Component.box_id.is_not(None)
            )
        )
        or 0
    )
    total_components = (
        db.scalar(
            select(func.count(Component.component_id)).where(Component.box_id.is_not(None))
        )
        or 0
    )
    return BoxMeta(
        total_boxes=total,
        used_boxes=used,
        empty_boxes=max(total - used, 0),
        total_components=total_components,
    )


def get_next_box_id(db: Session) -> int:
    # Read-only UI preview; actual box_id is assigned by the DB sequence on insert.
    return (db.scalar(select(func.coalesce(func.max(Box.box_id), 0))) or 0) + 1


def create_box(db: Session, payload: BoxCreate) -> BoxOut:
    if payload.box_code:
        existing = db.scalar(select(Box).where(Box.box_code == payload.box_code))
        if existing:
            raise ConflictError(f"Box code '{payload.box_code}' already exists")
    # QR codes are generated on the fly in the UI; do not persist QR image blobs.
    box = Box(
        box_label=payload.box_label,
        box_code=payload.box_code,
        box_size=payload.box_size,
        box_qr_file_type=None,
        box_qr_filename=None,
        box_qr_content=None,
    )
    db.add(box)
    db.commit()
    db.refresh(box)
    return _box_to_out(box, 0)


def update_box(db: Session, box_id: int, payload: BoxUpdate) -> BoxOut:
    box = db.get(Box, box_id)
    if not box:
        raise NotFoundError(f"Box {box_id} not found")
    data = payload.model_dump(exclude_unset=True)
    if data.get("box_code") and data["box_code"] != box.box_code:
        existing = db.scalar(
            select(Box).where(Box.box_code == data["box_code"], Box.box_id != box_id)
        )
        if existing:
            raise ConflictError(f"Box code '{data['box_code']}' already exists")
    old_filename = box.box_qr_filename
    new_filename: str | None = None
    replace_or_clear_qr = False
    if "box_qr_content_base64" in data:
        raw_b64 = data.pop("box_qr_content_base64")
        replace_or_clear_qr = True
        if raw_b64:
            declared_ext = data.get("box_qr_file_type") or box.box_qr_file_type
            new_filename, final_ext = process_and_save_image(
                "boxes", box_id, raw_b64, declared_ext
            )
            box.box_qr_filename = new_filename
            box.box_qr_file_type = final_ext
            box.box_qr_content = None
            data.pop("box_qr_filename", None)
            data.pop("box_qr_file_type", None)
        else:
            box.box_qr_filename = None
            box.box_qr_file_type = None
            box.box_qr_content = None
            data.pop("box_qr_filename", None)
            data.pop("box_qr_file_type", None)
    for field, value in data.items():
        setattr(box, field, value)
    try:
        db.commit()
    except Exception:
        db.rollback()
        if new_filename:
            delete_image_from_disk("boxes", new_filename)
        raise
    if replace_or_clear_qr and old_filename and old_filename != new_filename:
        delete_image_from_disk("boxes", old_filename)
    db.refresh(box)
    cnt = db.scalar(select(func.count(Component.component_id)).where(Component.box_id == box_id))
    return _box_to_out(box, int(cnt or 0))


def delete_box(db: Session, box_id: int) -> None:
    box = db.get(Box, box_id)
    if not box:
        raise NotFoundError(f"Box {box_id} not found")
    in_use = db.scalar(
        select(Component.component_id).where(Component.box_id == box_id).limit(1)
    )
    if in_use is not None:
        raise ConflictError("Cannot delete box with assigned components")
    old_filename = box.box_qr_filename
    db.delete(box)
    db.commit()
    if old_filename:
        delete_image_from_disk("boxes", old_filename)
