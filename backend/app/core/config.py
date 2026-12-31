from functools import lru_cache

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///:memory:"
    jwt_secret: SecretStr = SecretStr("development-only-change-me-please-rotate")
    jwt_issuer: str = "red-bricks-api"
    access_token_minutes: int = 20
    refresh_token_days: int = 14
    google_service_account_json: SecretStr | None = None
    google_drive_folder_id: str | None = None
    google_spreadsheet_id: str | None = None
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
                self.google_service_account_json is None or not self.google_drive_folder_id
            ):
                raise ValueError("Google Drive credentials and folder ID are required when employee photos are mandatory")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
