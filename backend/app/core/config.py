from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # When a local backend/.env exists, it is authoritative over inherited shell
        # variables so an unrelated project's DATABASE_URL cannot silently redirect
        # Red Bricks to another database. Deployments (Vercel) have no .env file and
        # therefore continue to use process environment variables exclusively.
        if Path(".env").is_file():
            return (init_settings, dotenv_settings, env_settings, file_secret_settings)
        return (init_settings, env_settings, dotenv_settings, file_secret_settings)

    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///:memory:"
    jwt_secret: SecretStr = SecretStr("development-only-change-me-please-rotate")
    jwt_issuer: str = "red-bricks-api"
    access_token_minutes: int = 20
    refresh_token_days: int = 30
    google_service_account_json: SecretStr | None = None
    google_login_client_id: str | None = None
    google_oauth_credentials_json: SecretStr | None = None
    google_oauth_token_file: str | None = None
    google_drive_folder_id: str | None = None
    google_spreadsheet_id: str | None = None
    google_sheets_layout: Literal["xlsx_snapshot", "live_copy"] = "xlsx_snapshot"
    sync_worker_secret: SecretStr | None = None
    max_photo_bytes: int = 3_000_000
    require_employee_photos: bool = False

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgres_driver(cls, value: str) -> str:
        if isinstance(value, str) and value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.app_env.lower() == "production":
            secret = self.jwt_secret.get_secret_value()
            if len(secret) < 32 or secret == "development-only-change-me-please-rotate":
                raise ValueError("JWT_SECRET must be a unique secret of at least 32 characters in production")
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError("DATABASE_URL must use PostgreSQL in production")
            if self.require_employee_photos and (
                (self.google_service_account_json is None and not self.google_oauth_token_file and not self.google_oauth_credentials_json) or not self.google_drive_folder_id
            ):
                raise ValueError("Google Drive credentials and folder ID are required when employee photos are mandatory")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
