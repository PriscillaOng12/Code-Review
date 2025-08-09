"""Simplified configuration loader.

Instead of relying on Pydantic's `BaseSettings` (which moved to a
separate package in pydantic v2), this module provides a plain
configuration class. It reads values from environment variables and
provides sensible defaults for local development. Use the
``get_settings`` function to obtain a cached instance.
"""

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional


@dataclass
class Settings:
    """Application settings loaded from environment variables."""

    POSTGRES_DSN: str
    REDIS_URL: str
    LOG_LEVEL: str
    GITHUB_OAUTH_CLIENT_ID: Optional[str]
    GITHUB_OAUTH_CLIENT_SECRET: Optional[str]
    AGENT_TIMEOUT: int


def _load_settings() -> Settings:
    return Settings(
        POSTGRES_DSN=os.environ.get(
            "POSTGRES_DSN",
            "postgresql+asyncpg://user:password@localhost:5432/code_review",
        ),
        REDIS_URL=os.environ.get("REDIS_URL", "redis://localhost:6379/0"),
        LOG_LEVEL=os.environ.get("LOG_LEVEL", "INFO"),
        GITHUB_OAUTH_CLIENT_ID=os.environ.get("GITHUB_OAUTH_CLIENT_ID"),
        GITHUB_OAUTH_CLIENT_SECRET=os.environ.get("GITHUB_OAUTH_CLIENT_SECRET"),
        AGENT_TIMEOUT=int(os.environ.get("AGENT_TIMEOUT", "30")),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return _load_settings()