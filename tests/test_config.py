from __future__ import annotations

import pytest

from redmine_kit.config import ConfigError, Settings, load_settings


def test_load_settings_uses_api_key_from_env(env_clean):
    env_clean.setenv("REDMINE_API_KEY", "abc123")
    settings = load_settings()
    assert isinstance(settings, Settings)
    assert settings.api_key == "abc123"


def test_load_settings_uses_default_base_url(env_clean):
    env_clean.setenv("REDMINE_API_KEY", "abc123")
    settings = load_settings()
    assert settings.base_url == "https://redmine.myapp.com"


def test_load_settings_uses_default_project_id(env_clean):
    env_clean.setenv("REDMINE_API_KEY", "abc123")
    settings = load_settings()
    assert settings.project_id == 211


def test_load_settings_strips_trailing_slash_from_base_url(env_clean):
    env_clean.setenv("REDMINE_API_KEY", "abc123")
    env_clean.setenv("REDMINE_BASE_URL", "https://example.com/")
    settings = load_settings()
    assert settings.base_url == "https://example.com"


def test_load_settings_overrides_project_id(env_clean):
    env_clean.setenv("REDMINE_API_KEY", "abc123")
    env_clean.setenv("REDMINE_PROJECT_ID", "42")
    settings = load_settings()
    assert settings.project_id == 42


def test_load_settings_raises_when_api_key_missing(env_clean):
    with pytest.raises(ConfigError) as excinfo:
        load_settings()
    assert "REDMINE_API_KEY" in str(excinfo.value)


def test_settings_is_frozen(env_clean):
    env_clean.setenv("REDMINE_API_KEY", "abc123")
    settings = load_settings()
    with pytest.raises(AttributeError):  # FrozenInstanceError, subclass of AttributeError
        settings.api_key = "different"  # type: ignore[misc]
