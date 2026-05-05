from __future__ import annotations

import pytest


@pytest.fixture
def env_clean(monkeypatch):
    """Removes all REDMINE_* env vars so tests start from a known state."""
    for key in ("REDMINE_API_KEY", "REDMINE_BASE_URL", "REDMINE_PROJECT_ID"):
        monkeypatch.delenv(key, raising=False)
    return monkeypatch
