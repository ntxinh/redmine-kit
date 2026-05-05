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


@pytest.fixture
def sample_issue_summary_payload() -> dict:
    return {
        "id": 1234,
        "subject": "Login button broken",
        "status": {"id": 1, "name": "Open"},
        "updated_on": "2026-05-04T13:22:01Z",
    }


@pytest.fixture
def sample_issue_payload() -> dict:
    return {
        "id": 1234,
        "subject": "Login button broken",
        "description": "Clicking does nothing on Safari.",
        "status": {"id": 1, "name": "Open"},
        "author": {"id": 7, "name": "Alice Smith"},
        "attachments": [
            {
                "id": 11,
                "filename": "screenshot.png",
                "content_type": "image/png",
                "content_url": "https://redmine.test/attachments/download/11/screenshot.png",
            },
            {
                "id": 12,
                "filename": "spec.pdf",
                "content_type": "application/pdf",
                "content_url": "https://redmine.test/attachments/download/12/spec.pdf",
            },
        ],
    }


@pytest.fixture
def sample_issue_payload_no_attachments() -> dict:
    return {
        "id": 99,
        "subject": "Bare issue",
        "description": "",
        "status": {"id": 1, "name": "Open"},
        "author": {"id": 7, "name": "Alice"},
    }
