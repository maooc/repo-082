from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://dc_user:dc_pass_2024@localhost:5432/data_catalog_db"
    SYNC_DATABASE_URL: str = "postgresql://dc_user:dc_pass_2024@localhost:5432/data_catalog_db"
    SECRET_KEY: str = "your-secret-key-change-in-production-mvp-only"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    class Config:
        env_file = ".env"

settings = Settings()
