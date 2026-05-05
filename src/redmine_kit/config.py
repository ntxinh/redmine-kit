from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


class ConfigError(Exception):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    project_id: int


def load_settings() -> Settings:
    """Load configuration from env (and `.env` if present).

    Raises ConfigError if REDMINE_API_KEY is not set.
    """
    load_dotenv()
    api_key = os.getenv("REDMINE_API_KEY")
    if not api_key:
        raise ConfigError(
            "REDMINE_API_KEY is not set. Add it to .env or export it."
        )
    base_url = os.getenv("REDMINE_BASE_URL", "https://redmine.myapp.com").rstrip("/")
    project_id = int(os.getenv("REDMINE_PROJECT_ID", "211"))
    return Settings(api_key=api_key, base_url=base_url, project_id=project_id)
