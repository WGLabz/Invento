import base64
import binascii
import os
import uuid
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import get_settings
from app.core.exceptions import BadRequestError

Image.MAX_IMAGE_PIXELS = 40_000_000  # guard against decompression bombs

ALLOWED_IMAGE_EXTS = {"jpg", "png", "webp", "gif", "svg"}
_EXT_ALIASES = {
    "jpeg": "jpg",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
    "image/gif": "gif",
    "image/svg+xml": "svg",
}
_OPTIMIZE_MAX_DIM = {
    "components": 1200,
    "vendors": 256,
    "boxes": 1024,
}
_WEBP_QUALITY = {
    "components": 82,
    "vendors": 85,
}


def normalize_image_ext(ext: str | None) -> str | None:
    if not ext:
        return None
    norm = ext.strip().lower().lstrip(".")
    norm = _EXT_ALIASES.get(norm, norm)
    return norm if norm in ALLOWED_IMAGE_EXTS else None


def detect_image_ext(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    head = data[:512].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head):
        return "svg"
    return None


def decode_base64_optional(value: str | None) -> bytes | None:
    if not value:
        return None
    raw = value.split(",", 1)[1] if "," in value else value
    max_bytes = get_settings().max_upload_bytes
    # Reject obviously oversized payloads before allocating decoded buffer.
    if len(raw) > (max_bytes * 4 // 3) + 16:
        raise BadRequestError(f"Image payload exceeds maximum size of {max_bytes} bytes")
    try:
        decoded = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise BadRequestError("Invalid base64 image content") from exc
    if len(decoded) > max_bytes:
        raise BadRequestError(f"Image payload exceeds maximum size of {max_bytes} bytes")
    return decoded


def validate_image_bytes(data: bytes, declared_ext: str | None = None) -> str:
    """Validate payload size and magic bytes; return canonical extension."""
    max_bytes = get_settings().max_upload_bytes
    if len(data) > max_bytes:
        raise BadRequestError(f"Image payload exceeds maximum size of {max_bytes} bytes")
    detected = detect_image_ext(data)
    if not detected:
        raise BadRequestError("Unsupported or invalid image file content")
    norm_declared = normalize_image_ext(declared_ext)
    if norm_declared and norm_declared != detected:
        # Trust actual magic bytes when declaration drifts (e.g. jpg labeled png).
        return detected
    return detected


def optimize_image(data: bytes, ext: str, subdir: str) -> tuple[bytes, str]:
    """Optimize raster images using Pillow; preserve SVGs, animated GIFs, and crisp QRs."""
    if ext == "svg":
        return data, "svg"

    try:
        with Image.open(BytesIO(data)) as img:
            if ext == "gif" and getattr(img, "is_animated", False):
                return data, "gif"

            max_dim = _OPTIMIZE_MAX_DIM.get(subdir, 1200)
            needs_resize = max(img.size) > max_dim
            exif = img.getexif() if hasattr(img, "getexif") else None
            has_orientation = bool(exif and exif.get(274, 1) != 1)

            if subdir == "boxes":
                # Keep QR codes lossless PNG with nearest-neighbor scaling if oversized.
                if not needs_resize and ext == "png":
                    return data, "png"
                work = img.copy()
                if needs_resize:
                    work.thumbnail((max_dim, max_dim), Image.Resampling.NEAREST)
                out = BytesIO()
                work.save(out, format="PNG", optimize=True)
                return out.getvalue(), "png"

            work = ImageOps.exif_transpose(img)
            if work.mode not in ("RGB", "RGBA"):
                work = work.convert("RGBA" if "A" in work.mode or work.mode == "P" else "RGB")
            if max(work.size) > max_dim:
                work.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

            quality = _WEBP_QUALITY.get(subdir, 82)
            out = BytesIO()
            work.save(out, format="WEBP", quality=quality, method=4)
            optimized = out.getvalue()

            if len(optimized) >= len(data) and not needs_resize and not has_orientation:
                return data, ext
            return optimized, "webp"
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise BadRequestError("Invalid or corrupt image data") from exc


def resolve_image_path(subdir: str, filename: str | None) -> Path | None:
    if not filename:
        return None
    safe_name = Path(filename).name
    if not safe_name or safe_name != filename or ".." in safe_name:
        return None
    uploads_root = get_settings().uploads_dir.resolve()
    target_dir = (uploads_root / subdir).resolve()
    candidate = (target_dir / safe_name).resolve()
    if uploads_root not in candidate.parents:
        return None
    return candidate


def save_image_to_disk(subdir: str, entity_id: int, data: bytes, ext: str) -> str:
    """Atomically write image to data/uploads/{subdir}/{entity_id}_{uuid8}.{ext}."""
    uploads_root = get_settings().uploads_dir.resolve()
    target_dir = uploads_root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{entity_id}_{uuid.uuid4().hex[:8]}.{ext}"
    final_path = target_dir / filename
    tmp_path = target_dir / f".{filename}.{uuid.uuid4().hex[:6]}.tmp"
    try:
        tmp_path.write_bytes(data)
        os.replace(tmp_path, final_path)
    except OSError:
        tmp_path.unlink(missing_ok=True)
        raise
    return filename


def delete_image_from_disk(subdir: str, filename: str | None) -> None:
    candidate = resolve_image_path(subdir, filename)
    if candidate and candidate.is_file():
        candidate.unlink(missing_ok=True)


def process_and_save_image(
    subdir: str, entity_id: int, base64_value: str, declared_ext: str | None = None
) -> tuple[str, str]:
    """Decode, validate, optimize, and save image to disk. Returns (filename, ext)."""
    raw = decode_base64_optional(base64_value)
    if not raw:
        raise BadRequestError("Empty image content")
    ext = validate_image_bytes(raw, declared_ext)
    optimized, final_ext = optimize_image(raw, ext, subdir)
    filename = save_image_to_disk(subdir, entity_id, optimized, final_ext)
    return filename, final_ext


def escape_like(term: str) -> str:
    """Escape SQL LIKE/ILIKE wildcard characters using backslash."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
