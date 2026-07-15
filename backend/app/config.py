"""
Central place for all configuration. Everything is read from environment
variables (see .env.example) so no secrets ever live in source control.
"""
"""
Central place for all configuration.
Everything is read from environment variables (.env)
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    database_url: str

    # OpenRouter configuration
    openrouter_api_key: str
    openrouter_model: str = "google/gemini-2.0-flash-001"

    # JWT configuration
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    # Frontend
    frontend_origin: str = "http://localhost:5175"


    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()