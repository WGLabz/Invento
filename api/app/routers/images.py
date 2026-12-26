from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Box, Component, Vendor

router = APIRouter(prefix="/images", tags=["images"])


def _media_type(ext: str | None) -> str:
    if not ext:
        return "image/jpeg"
    norm = ext.lower().lstrip(".")
    if norm in ("jpg", "jpeg"):
        return "image/jpeg"
    if norm == "png":
        return "image/png"
    if norm == "svg":
        return "image/svg+xml"
    if norm == "webp":
        return "image/webp"
    if norm == "gif":
        return "image/gif"
    return f"image/{norm}"


@router.get("/components/{component_id}")
def get_component_image(component_id: int, db: Session = Depends(get_db)) -> Response:
    comp = db.get(Component, component_id)
    if not comp or not comp.image_content:
        raise HTTPException(status_code=404, detail="Component image not found")
    return Response(content=comp.image_content, media_type=_media_type(comp.image_type))


@router.get("/boxes/{box_id}")
def get_box_qr_image(box_id: int, db: Session = Depends(get_db)) -> Response:
    box = db.get(Box, box_id)
    if not box or not box.box_qr_content:
        raise HTTPException(status_code=404, detail="Box QR image not found")
    return Response(content=box.box_qr_content, media_type=_media_type(box.box_qr_file_type))


@router.get("/vendors/{vendor_id}")
def get_vendor_icon(vendor_id: int, db: Session = Depends(get_db)) -> Response:
    vendor = db.get(Vendor, vendor_id)
    if not vendor or not vendor.vendor_icon_content:
        raise HTTPException(status_code=404, detail="Vendor icon not found")
    return Response(
        content=vendor.vendor_icon_content,
        media_type=_media_type(vendor.vendor_icon_type),
    )


@router.get("/{filename}")
def get_uploaded_image(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    if safe_name != filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    uploads = get_settings().uploads_dir.resolve()
    for subdir in ("components", "boxes", "vendors", ""):
        candidate = (uploads / subdir / safe_name).resolve()
        if uploads in candidate.parents and candidate.is_file():
            return FileResponse(candidate)
    raise HTTPException(status_code=404, detail="Image not found")
