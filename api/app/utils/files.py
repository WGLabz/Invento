import base64
import binascii

from app.core.config import get_settings
from app.core.exceptions import BadRequestError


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


def escape_like(term: str) -> str:
    """Escape SQL LIKE/ILIKE wildcard characters using backslash."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
