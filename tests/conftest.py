from __future__ import annotations

import pytest

from redmine_kit.config import Settings


@pytest.fixture
def env_clean(monkeypatch):
    """Removes all REDMINE_* env vars so tests start from a known state."""
    for key in ("REDMINE_API_KEY", "REDMINE_BASE_URL", "REDMINE_PROJECT_ID"):
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


@pytest.fixture
def settings() -> Settings:
    return Settings(
        api_key="test-key-xyz",
        base_url="https://redmine.test",
        project_id=211,
    )
