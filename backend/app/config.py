from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./jobpilot.db"
    secret_key: str = "dev-secret-key"
    access_token_expire_minutes: int = 1440
    zai_api_key: str = ""
    zai_model: str = "glm-4-flash"
    zai_base_url: str = "https://open.bigmodel.cn/api/paas/v4/"
    upload_dir: str = "uploads"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
