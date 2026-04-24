from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SpeechToTextApp"
    environment: str = "development"
    log_level: str = "INFO"

    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    backend_cors_origins: str = "http://localhost:5173,http://localhost"

    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db: str = "speech_to_text"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = Field(..., alias="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    developer_api_key: str = Field(..., alias="DEVELOPER_API_KEY")
    internal_service_token: str = Field(..., alias="INTERNAL_SERVICE_TOKEN")
    login_otp_expire_minutes: int = 10
    login_otp_length: int = 6
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    smtp_from_email: str | None = None

    storage_provider: str = "local"
    storage_local_path: str = "/app/data/uploads"
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_region: str | None = None
    aws_s3_bucket: str | None = None

    ml_service_url: str = "http://ml-service:8001"
    frontend_origin: str = "http://localhost"
    sync_transcription_max_mb: int = 20

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
