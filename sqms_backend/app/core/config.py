# -*- coding: utf-8 -*-
"""Application configuration."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized environment variable management."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="SQMS Backend", alias="APP_NAME")
    app_env: str = Field(default="dev", alias="APP_ENV")
    app_host: str = Field(default="127.0.0.1", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_debug: bool = Field(default=True, alias="APP_DEBUG")

    db_host: str = Field(default="127.0.0.1", alias="DB_HOST")
    db_port: int = Field(default=3306, alias="DB_PORT")
    db_name: str = Field(default="sqms_dev", alias="DB_NAME")
    db_user: str = Field(default="root", alias="DB_USER")
    db_password: str = Field(default="123456", alias="DB_PASSWORD")
    db_charset: str = Field(default="utf8mb4", alias="DB_CHARSET")

    allowed_origins: str = Field(default="http://127.0.0.1:5173,http://localhost:5173", alias="ALLOWED_ORIGINS")

    jwt_secret: str = Field(default="please-change-me", alias="JWT_SECRET")
    jwt_expire_minutes: int = Field(default=120, alias="JWT_EXPIRE_MINUTES")

    pingcode_base_url: str = Field(default="https://open.pingcode.com", alias="PINGCODE_BASE_URL")
    pingcode_client_id: str = Field(default="", alias="PINGCODE_CLIENT_ID")
    pingcode_client_secret: str = Field(default="", alias="PINGCODE_CLIENT_SECRET")
    pingcode_projects: str = Field(default="", alias="PINGCODE_PROJECTS")
    pingcode_defect_projects: str = Field(default="", alias="PINGCODE_DEFECT_PROJECTS")

    ai_api_url: str = Field(default="", alias="AI_API_URL")
    ai_api_key: str = Field(default="", alias="AI_API_KEY")
    ai_model: str = Field(default="gpt-5.4", alias="AI_MODEL")

    ai2_api_url: str = Field(default="", alias="AI2_API_URL")
    ai2_api_key: str = Field(default="", alias="AI2_API_KEY")
    ai2_model: str = Field(default="", alias="AI2_MODEL")
    monthly_report_ai_enabled: bool = Field(default=False, alias="MONTHLY_REPORT_AI_ENABLED")

    @property
    def sqlalchemy_database_uri(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset={self.db_charset}"
        )

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def pingcode_project_list(self) -> list[str]:
        """Convert comma-separated project codes to list."""
        return [p.strip() for p in self.pingcode_projects.split(",") if p.strip()]

    @property
    def pingcode_defect_project_list(self) -> list[str]:
        """Convert comma-separated defect project names to list."""
        return [p.strip() for p in self.pingcode_defect_projects.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance."""
    return Settings()
