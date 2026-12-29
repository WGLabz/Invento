from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_VERSION = "0.2.3"
_REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Invento API"
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME"
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_recycle: int = 1800
    db_connect_timeout: int = 10
    db_statement_timeout_ms: int = 30000
    data_dir: Path = _REPO_ROOT / "data"

    @field_validator("data_dir", mode="after")
    @classmethod
    def _resolve_relative_data_dir(cls, value: Path) -> Path:
        if value.is_absolute():
            return value
        return (_REPO_ROOT / value).resolve()
    cors_origins: str = "http://localhost:5173,http://localhost:8080"
    mcp_enabled: bool = True
    mcp_allowed_hosts: str = ""
    auto_migrate: bool = True
    auth_require_read: bool = False
    invento_api_key: str = ""
    invento_username: str = ""
    invento_password: str = ""
    invento_auth_secret: str = ""
    rate_limit_per_minute: int = 300
    max_upload_bytes: int = 5 * 1024 * 1024

    @property
    def password_auth_enabled(self) -> bool:
        return bool(self.invento_username.strip() and self.invento_password)

    @property
    def auth_enabled(self) -> bool:
        return bool(self.invento_api_key.strip() or self.password_auth_enabled)

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def mcp_allowed_host_list(self) -> list[str]:
        return [host.strip() for host in self.mcp_allowed_hosts.split(",") if host.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
