import logging
from pathlib import Path

from alembic.config import Config
from sqlalchemy import inspect

from alembic import command
from app.core.config import get_settings
from app.core.database import engine

logger = logging.getLogger("invento.migrations")

_API_ROOT = Path(__file__).resolve().parents[2]
_ALEMBIC_INI = _API_ROOT / "alembic.ini"
_ALEMBIC_DIR = _API_ROOT / "alembic"


def run_startup_migrations() -> None:
    """Apply pending Alembic migrations safely on startup.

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
