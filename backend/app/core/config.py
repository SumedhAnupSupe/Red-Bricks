from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///:memory:"
    jwt_secret: SecretStr = SecretStr("development-only-change-me")
    jwt_issuer: str = "red-bricks-api"
    access_token_minutes: int = 20
    refresh_token_days: int = 14


@lru_cache
def get_settings() -> Settings:
    return Settings()
