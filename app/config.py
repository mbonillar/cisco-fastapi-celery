from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    redis_url: str = "redis://localhost:6379/0"
    device_mode: Literal["mock", "ssh"] = "mock"
    results_dir: Path = Path("output")
    simulated_delay_seconds: float = 2.0
    job_ttl_seconds: int = 86400
    device_username: str = ""
    device_password: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
