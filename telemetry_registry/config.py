import os
from dataclasses import dataclass, field

DEFAULT_DATABASE_URL = (
    "postgresql+asyncpg://telemetry:telemetry@localhost:5432/telemetry_registry"
)


@dataclass(frozen=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    )
    pool_size: int = 5
    max_overflow: int = 10
    pool_pre_ping: bool = True


def get_settings() -> Settings:
    return Settings()
