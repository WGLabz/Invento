import logging
from pathlib import Path

from alembic.config import Config
from sqlalchemy import inspect, select

from alembic import command
from app.core.config import get_settings
from app.core.database import SessionLocal, engine
from app.models import Component, Vendor
from app.utils.files import (
    detect_image_ext,
    normalize_image_ext,
    optimize_image,
    resolve_image_path,
    save_image_to_disk,
)

logger = logging.getLogger("invento.migrations")

_API_ROOT = Path(__file__).resolve().parents[2]
_ALEMBIC_INI = _API_ROOT / "alembic.ini"
_ALEMBIC_DIR = _API_ROOT / "alembic"


def _migrate_image_table(
    db,
    *,
    model,
    id_attr: str,
    subdir: str,
    name_attr: str,
    type_attr: str,
    content_attr: str,
    dry_run: bool,
    optimize: bool,
    clear_db: bool,
) -> dict[str, int]:
    stats = {"scanned": 0, "migrated": 0, "already_on_disk": 0, "cleared": 0, "skipped": 0}
    content_col = getattr(model, content_attr)
    rows = db.scalars(select(model).where(content_col.is_not(None))).all()
    for row in rows:
        stats["scanned"] += 1
        entity_id = getattr(row, id_attr)
        raw: bytes | None = getattr(row, content_attr)
        if not raw:
            stats["skipped"] += 1
            continue

        existing_name = getattr(row, name_attr)
        existing_path = resolve_image_path(subdir, existing_name)
        if existing_path and existing_path.is_file() and existing_path.stat().st_size > 0:
            stats["already_on_disk"] += 1
            if clear_db and not dry_run:
                setattr(row, content_attr, None)
                stats["cleared"] += 1
            continue

        ext = detect_image_ext(raw) or normalize_image_ext(getattr(row, type_attr))
        if not ext:
            logger.warning("Skipping %s #%s: unrecognized image format", subdir, entity_id)
            stats["skipped"] += 1
            continue

        payload = raw
        final_ext = ext
        if optimize:
            try:
                payload, final_ext = optimize_image(raw, ext, subdir)
            except Exception as exc:
                logger.warning(
                    "Optimize failed for %s #%s (%s); keeping raw", subdir, entity_id, exc
                )
                payload, final_ext = raw, ext

        if dry_run:
            stats["migrated"] += 1
            continue

        new_filename = save_image_to_disk(subdir, entity_id, payload, final_ext)
        written_path = resolve_image_path(subdir, new_filename)
        setattr(row, name_attr, new_filename)
        setattr(row, type_attr, final_ext)
        if (
            clear_db
            and written_path
            and written_path.is_file()
            and written_path.stat().st_size == len(payload)
        ):
            setattr(row, content_attr, None)
            stats["cleared"] += 1
        stats["migrated"] += 1

    if not dry_run and rows:
        db.commit()
    return stats


def migrate_db_images_to_disk(
    db, *, dry_run: bool = False, optimize: bool = True, clear_db: bool = False
) -> dict[str, dict[str, int]]:
    """Idempotently export DB bytea images (components, vendors) to data/uploads/."""
    targets = [
        (Component, "component_id", "components", "imaeg_name", "image_type", "image_content"),
        (
            Vendor,
            "vendor_id",
            "vendors",
            "vendor_icon_name",
            "vendor_icon_type",
            "vendor_icon_content",
        ),
    ]
    summary: dict[str, dict[str, int]] = {}
    for model, id_attr, subdir, name_attr, type_attr, content_attr in targets:
        summary[subdir] = _migrate_image_table(
            db,
            model=model,
            id_attr=id_attr,
            subdir=subdir,
            name_attr=name_attr,
            type_attr=type_attr,
            content_attr=content_attr,
            dry_run=dry_run,
            optimize=optimize,
            clear_db=clear_db,
        )
    return summary


def run_startup_migrations() -> None:
    """Apply pending Alembic migrations and backfill DB images to disk safely on startup.

    On an existing legacy database without an `alembic_version` table, stamp
    `0001_initial_schema` first so `upgrade head` only applies newer revisions.
    """
    settings = get_settings()
    if not settings.auto_migrate:
        logger.info("auto_migrate disabled; skipping Alembic startup migrations")
        return

    if not _ALEMBIC_INI.exists():
        logger.warning("alembic.ini not found at %s; skipping migrations", _ALEMBIC_INI)
        return

    cfg = Config(str(_ALEMBIC_INI))
    cfg.set_main_option("script_location", str(_ALEMBIC_DIR))
    cfg.set_main_option("sqlalchemy.url", settings.database_url)

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    if "alembic_version" not in tables and "components" in tables:
        logger.info("Legacy database detected; stamping 0001_initial_schema before upgrade")
        command.stamp(cfg, "0001_initial_schema")

    command.upgrade(cfg, "head")
    logger.info("Alembic migrations are up to date (head)")

    try:
        with SessionLocal() as db:
            summary = migrate_db_images_to_disk(db, optimize=True, clear_db=True)
        logger.info("Startup image migration summary: %s", summary)
    except Exception:
        logger.exception("Startup image migration failed; continuing with DB fallback")
