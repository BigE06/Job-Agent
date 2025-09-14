from __future__ import annotations
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # Feature flags
    feature_missions: bool = False

    # API + model
    openai_api_key: str | None = None
    openai_project_id: str | None = None
    model_name: str | None = "gpt-5-nano"

    # App storage
    database_url: str = "sqlite:///./data/app.db"

    # Personalisation (used to sign cover letters)
    user_full_name: str | None = None

    # Pydantic Settings config
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),  # avoids model_ warning
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()
