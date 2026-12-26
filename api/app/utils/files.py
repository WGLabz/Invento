import base64
import binascii

from app.core.exceptions import BadRequestError


def decode_base64_optional(value: str | None) -> bytes | None:
    if not value:
        return None
    raw = value.split(",", 1)[1] if "," in value else value
    try:
        return base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise BadRequestError("Invalid base64 image content") from exc
