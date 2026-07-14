"""
Central application configuration.
All values are read from environment variables (see .env.example).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "ResolveAI Enterprise"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "postgresql+psycopg2://resolveai:resolveai_password@localhost:5432/resolveai"

    JWT_SECRET_KEY: str = "insecure-dev-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    UPLOAD_DIR: str = "./uploads"

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@resolveai-corp.com"

    SLA_CRITICAL_HOURS: int = 2
    SLA_HIGH_HOURS: int = 6
    SLA_MEDIUM_HOURS: int = 24
    SLA_LOW_HOURS: int = 48

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
