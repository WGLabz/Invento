import hashlib
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Box, Component, Vendor
from app.utils.files import resolve_image_path

router = APIRouter(prefix="/images", tags=["images"])

_ALLOWED_MEDIA_TYPES = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
    "gif": "image/gif",
    "svg": "image/svg+xml",
}


def _media_type(ext: str | None) -> str:
    if not ext:
        return "application/octet-stream"
    norm = ext.lower().lstrip(".")
    return _ALLOWED_MEDIA_TYPES.get(norm, "application/octet-stream")


def _image_response(request: Request, content: bytes, ext: str | None) -> Response:
    media_type = _media_type(ext)
    etag = f'"{hashlib.sha256(content).hexdigest()[:32]}"'
    headers = {
        "ETag": etag,
        "Cache-Control": "private, max-age=3600",
        "X-Content-Type-Options": "nosniff",
    }
    if media_type == "image/svg+xml":
        # Prevent stored XSS if an untrusted SVG is ever rendered directly.
        headers["Content-Security-Policy"] = "sandbox; default-src 'none'"
        headers["Content-Disposition"] = "attachment"
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    return Response(content=content, media_type=media_type, headers=headers)


def _serve_entity_image(
    request: Request,
    subdir: str,
    stored_filename: str | None,
    db_content: bytes | None,
    ext: str | None,
    not_found_detail: str,
) -> Response:
    disk_path = resolve_image_path(subdir, stored_filename)
    if disk_path and disk_path.is_file():
        file_ext = disk_path.suffix.lower().lstrip(".") or ext
        return _image_response(request, disk_path.read_bytes(), file_ext)
    if db_content:
        return _image_response(request, db_content, ext)
    raise HTTPException(status_code=404, detail=not_found_detail)


@router.get("/components/{component_id}")
def get_component_image(
    component_id: int, request: Request, db: Session = Depends(get_db)
) -> Response:
    comp = db.get(Component, component_id)
    if not comp:
        raise HTTPException(status_code=404, detail="Component image not found")
    return _serve_entity_image(
        request,
        "components",
        comp.imaeg_name,
        comp.image_content,
        comp.image_type,
        "Component image not found",
    )


@router.get("/boxes/{box_id}")
def get_box_qr_image(
    box_id: int, request: Request, db: Session = Depends(get_db)
) -> Response:
    box = db.get(Box, box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box QR image not found")
    return _serve_entity_image(
        request,
        "boxes",
        box.box_qr_filename,
        box.box_qr_content,
        box.box_qr_file_type,
        "Box QR image not found",
    )


@router.get("/vendors/{vendor_id}")
def get_vendor_icon(
    vendor_id: int, request: Request, db: Session = Depends(get_db)
) -> Response:
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor icon not found")
    return _serve_entity_image(
        request,
        "vendors",
        vendor.vendor_icon_name,
        vendor.vendor_icon_content,
        vendor.vendor_icon_type,
        "Vendor icon not found",
    )


@router.get("/{filename}")
def get_uploaded_image(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    if safe_name != filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    ext = Path(safe_name).suffix.lower().lstrip(".")
    if ext not in _ALLOWED_MEDIA_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported image type")
    uploads = get_settings().uploads_dir.resolve()
    headers = {"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=3600"}
    if ext == "svg":
        headers["Content-Security-Policy"] = "sandbox; default-src 'none'"
        headers["Content-Disposition"] = "attachment"
    for subdir in ("components", "boxes", "vendors", ""):
        candidate = (uploads / subdir / safe_name).resolve()
        if uploads in candidate.parents and candidate.is_file():
            return FileResponse(candidate, media_type=_media_type(ext), headers=headers)
    raise HTTPException(status_code=404, detail="Image not found")
