import os
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "压载水微生物检测与排放申报系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/ballast_water"
    TEST_DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/ballast_water_test"

    OBJECT_STORAGE_PATH: str = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "object_storage")

    TASK_QUEUE_MAX_WORKERS: int = 4
    TASK_QUEUE_MAX_SIZE: int = 100

    MICROBE_DETECTION_THRESHOLD: int = 10
    IMAGE_QUALITY_MIN_SCORE: float = 60.0
    SAMPLE_VALIDITY_HOURS: int = 24

    AUDIT_EXPORT_PATH: str = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "audit_exports")
    AUDIT_EXPORT_MAX_RETRIES: int = 3

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
