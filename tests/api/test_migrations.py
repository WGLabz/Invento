from unittest.mock import MagicMock

import pytest

from app.core import migrations
from app.core.config import get_settings


def _make_inspector(tables: list[str]) -> MagicMock:
    insp = MagicMock()
    insp.get_table_names.return_value = tables
    return insp


def test_startup_migrations_fresh_db_upgrades_directly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTO_MIGRATE", "true")
    get_settings.cache_clear()
    stamped: list[str] = []
    upgraded: list[str] = []
    monkeypatch.setattr(migrations, "inspect", lambda _e: _make_inspector([]))
    monkeypatch.setattr(migrations.command, "stamp", lambda _c, rev: stamped.append(rev))
    monkeypatch.setattr(migrations.command, "upgrade", lambda _c, rev: upgraded.append(rev))
    try:
        migrations.run_startup_migrations()
    finally:
        get_settings.cache_clear()
    assert stamped == []
    assert upgraded == ["head"]


def test_startup_migrations_legacy_db_stamps_before_upgrade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUTO_MIGRATE", "true")
    get_settings.cache_clear()
    stamped: list[str] = []
    upgraded: list[str] = []
    monkeypatch.setattr(migrations, "inspect", lambda _e: _make_inspector(["components", "boxes"]))
    monkeypatch.setattr(migrations.command, "stamp", lambda _c, rev: stamped.append(rev))
    monkeypatch.setattr(migrations.command, "upgrade", lambda _c, rev: upgraded.append(rev))
    try:
        migrations.run_startup_migrations()
    finally:
        get_settings.cache_clear()
    assert stamped == ["0001_initial_schema"]
    assert upgraded == ["head"]
