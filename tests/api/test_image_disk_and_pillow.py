from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import BadRequestError
from app.main import app
from app.models import Component
from app.utils.files import (
    delete_image_from_disk,
    normalize_image_ext,
    optimize_image,
    resolve_image_path,
    save_image_to_disk,
    validate_image_bytes,
)


def _make_png(width: int, height: int, color=(20, 120, 220)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (width, height), color=color).save(buf, format="PNG")
    return buf.getvalue()


def test_normalize_image_ext() -> None:
    assert normalize_image_ext("image/png") == "png"
    assert normalize_image_ext(".JPEG") == "jpg"
    assert normalize_image_ext("image/svg+xml") == "svg"
    assert normalize_image_ext("application/pdf") is None


def test_validate_image_bytes_rejects_invalid_data() -> None:
    with pytest.raises(BadRequestError):
        validate_image_bytes(b"not an image at all", "png")


def test_optimize_component_resizes_to_webp() -> None:
    raw = _make_png(1600, 900)
    data, ext = optimize_image(raw, "png", "components")
    assert ext == "webp"
    with Image.open(BytesIO(data)) as img:
        assert max(img.size) <= 1200


def test_optimize_box_qr_stays_lossless_png() -> None:
    raw = _make_png(512, 512, color=(0, 0, 0))
    data, ext = optimize_image(raw, "png", "boxes")
    assert ext == "png"
    assert data == raw


def test_optimize_preserves_svg() -> None:
    svg = b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"
    data, ext = optimize_image(svg, "svg", "components")
    assert ext == "svg"
    assert data == svg


def test_disk_save_resolve_and_traversal_guard(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        raw = _make_png(64, 64)
        fname = save_image_to_disk("components", 42, raw, "png")
        resolved = resolve_image_path("components", fname)
        assert resolved is not None and resolved.is_file()
        assert resolve_image_path("components", "../secret.png") is None

        delete_image_from_disk("components", fname)
        assert not resolved.exists()
    finally:
        get_settings.cache_clear()


def test_image_endpoint_prefers_disk_over_db(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    disk_bytes = _make_png(32, 32, color=(10, 200, 10))
    db_bytes = _make_png(32, 32, color=(200, 10, 10))
    fname = save_image_to_disk("components", 99, disk_bytes, "png")
    comp = Component(
        component_id=99,
        name="Disk First",
        imaeg_name=fname,
        image_type="png",
        image_content=db_bytes,
    )

    class _StubDB:
        def get(self, _model, _pk):
            return comp

    app.dependency_overrides[get_db] = lambda: (yield _StubDB())
    try:
        client = TestClient(app)
        res = client.get("/api/v1/images/components/99")
        assert res.status_code == 200
        assert res.content == disk_bytes
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
