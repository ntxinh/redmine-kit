# Redmine Kit (`rmk`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI (`rmk`) for managing Redmine issues with seven commands: `list`, `show`, `take`, `start`, `open`, `resolve`, `reject`.

**Architecture:** Layered package under `src/redmine_kit/` with strict separation: `config` (env loading), `client` (HTTP), `models` (dataclasses + `from_api`), `formatters` (pure functions returning rich renderables), `images` (download + open), `cli` (Typer orchestration only). Tool versions pinned via `mise.toml`.

**Tech Stack:** Python 3.12, `uv` (deps + venv), `mise` (tool pinning), `typer` (CLI), `requests` (HTTP), `rich` (output), `loguru` (logging), `python-dotenv` (env), `pytest` + `responses` (tests), `ruff` + `black` + `isort` (lint/format).

**Spec:** `docs/superpowers/specs/2026-05-05-redmine-kit-design.md`

---

## File Structure

Files created during this plan, with their single responsibility:

| File | Responsibility |
|---|---|
| `mise.toml` | Pin Python and uv versions for local + CI |
| `pyproject.toml` | Build, deps, console script, tool config |
| `.gitignore` | Exclude `.env`, `images/`, caches, venv |
| `.env.example` | Template for `REDMINE_API_KEY` and optional overrides |
| `src/redmine_kit/__init__.py` | Package marker + `__version__` |
| `src/redmine_kit/__main__.py` | `python -m redmine_kit` entry |
| `src/redmine_kit/config.py` | `Settings` dataclass, `load_settings()`, `ConfigError` |
| `src/redmine_kit/client.py` | `RedmineClient` + exception hierarchy |
| `src/redmine_kit/models.py` | `Author`, `Attachment`, `IssueSummary`, `Issue` + `from_api` |
| `src/redmine_kit/formatters.py` | Pure render functions: table + detail panels |
| `src/redmine_kit/images.py` | `safe_filename`, `download_and_open`, `_open_with_default_viewer` |
| `src/redmine_kit/cli.py` | Typer app, 7 commands, error → exit-code mapping, logging setup |
| `tests/conftest.py` | Shared fixtures (settings, sample API payloads) |
| `tests/test_config.py` | `load_settings` cases |
| `tests/test_client.py` | All client methods, exception mapping, header presence |
| `tests/test_models.py` | `from_api` parsing, `Attachment.is_image` |
| `tests/test_formatters.py` | Rendering output assertions |
| `tests/test_images.py` | `safe_filename` traversal cases |
| `.github/workflows/ci.yml` | Lint, format check, import order, tests |
| `README.md` | Install, configure, usage, dev workflow |

---

## Task 1: Project bootstrap

**Files:**
- Create: `mise.toml`
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `src/redmine_kit/__init__.py`
- Create: `src/redmine_kit/__main__.py`
- Create: `src/redmine_kit/cli.py` (stub)

- [ ] **Step 1: Create `mise.toml`**

```toml
[tools]
python = "3.12"
uv = "latest"
```

- [ ] **Step 2: Create `.gitignore`**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.ruff_cache/

# Environments
.venv/
.env

# Build artifacts
dist/
build/

# Project
images/
```

- [ ] **Step 3: Create `.env.example`**

```dotenv
# Required: your Redmine API key (Account → API access key on the Redmine UI)
REDMINE_API_KEY=your_api_key_here

# Optional overrides — defaults shown
# REDMINE_BASE_URL=https://redmine.myapp.com
# REDMINE_PROJECT_ID=211
```

- [ ] **Step 4: Create `pyproject.toml`**

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "redmine-kit"
version = "0.1.0"
description = "Terminal CLI for managing Redmine issues"
requires-python = ">=3.11"
dependencies = [
    "typer>=0.12",
    "requests>=2.32",
    "rich>=13.7",
    "loguru>=0.7",
    "python-dotenv>=1.0",
]

[project.scripts]
rmk = "redmine_kit.cli:app"

[dependency-groups]
dev = [
    "pytest>=8.0",
    "responses>=0.25",
    "ruff>=0.5",
    "black>=24.0",
    "isort>=5.13",
]

[tool.hatch.build.targets.wheel]
packages = ["src/redmine_kit"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "B", "UP"]

[tool.black]
line-length = 100
target-version = ["py311"]

[tool.isort]
profile = "black"
line_length = 100
src_paths = ["src", "tests"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"
```

- [ ] **Step 5: Create `src/redmine_kit/__init__.py`**

```python
__version__ = "0.1.0"
```

- [ ] **Step 6: Create `src/redmine_kit/cli.py` stub**

```python
from __future__ import annotations

import typer

from redmine_kit import __version__

app = typer.Typer(
    help="Redmine CLI — manage issues from the terminal.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"rmk {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True
    ),
) -> None:
    """Root callback — additional global options will be added in later tasks."""
```

- [ ] **Step 7: Create `src/redmine_kit/__main__.py`**

```python
from redmine_kit.cli import app

if __name__ == "__main__":
    app()
```

- [ ] **Step 8: Install and verify**

Run: `uv sync --all-extras --group dev`
Then: `uv run rmk --version`
Expected: `rmk 0.1.0`

Then: `uv run rmk --help`
Expected: help text listing no commands yet, but the `--version` option present.

- [ ] **Step 9: Commit**

`uv sync` (run in Step 8) will have created `uv.lock`. Include it in the commit so CI installs the same dependency versions:

```bash
git add mise.toml pyproject.toml uv.lock .gitignore .env.example src/redmine_kit/
git commit -m "feat: bootstrap redmine-kit package with typer CLI"
```

---

## Task 2: Config module

**Files:**
- Create: `src/redmine_kit/config.py`
- Create: `tests/conftest.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Create `tests/conftest.py` (initial)**

```python
from __future__ import annotations

import pytest


@pytest.fixture
def env_clean(monkeypatch):
    """Removes all REDMINE_* env vars so tests start from a known state."""
    for key in ("REDMINE_API_KEY", "REDMINE_BASE_URL", "REDMINE_PROJECT_ID"):
        monkeypatch.delenv(key, raising=False)
    return monkeypatch
```

- [ ] **Step 2: Write the failing tests for `config.py`**

Create `tests/test_config.py`:

```python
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
    with pytest.raises(Exception):  # FrozenInstanceError, subclass of AttributeError
        settings.api_key = "different"  # type: ignore[misc]
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_config.py -v`
Expected: All FAIL with `ModuleNotFoundError: No module named 'redmine_kit.config'`

- [ ] **Step 4: Implement `src/redmine_kit/config.py`**

```python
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
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_config.py -v`
Expected: 7 PASSED

- [ ] **Step 6: Commit**

```bash
git add src/redmine_kit/config.py tests/conftest.py tests/test_config.py
git commit -m "feat(config): add Settings + load_settings with env-based config"
```

---

## Task 3: Client exception hierarchy

**Files:**
- Create: `src/redmine_kit/client.py` (initial — exceptions only)
- Create: `tests/test_client.py` (initial)

- [ ] **Step 1: Write the failing test**

Create `tests/test_client.py`:

```python
from __future__ import annotations

import pytest

from redmine_kit.client import (
    RedmineAPIError,
    RedmineAuthError,
    RedmineError,
    RedmineNetworkError,
    RedmineNotFoundError,
)


def test_exception_hierarchy():
    """All Redmine* exceptions descend from RedmineError so callers can catch one type."""
    assert issubclass(RedmineNotFoundError, RedmineError)
    assert issubclass(RedmineAuthError, RedmineError)
    assert issubclass(RedmineNetworkError, RedmineError)
    assert issubclass(RedmineAPIError, RedmineError)
    assert issubclass(RedmineError, Exception)


def test_exceptions_are_instantiable_with_message():
    e = RedmineNotFoundError("issue 1234 not found")
    assert "1234" in str(e)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_client.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'redmine_kit.client'`

- [ ] **Step 3: Implement exception hierarchy**

Create `src/redmine_kit/client.py`:

```python
from __future__ import annotations


class RedmineError(Exception):
    """Base for all Redmine client errors."""


class RedmineNotFoundError(RedmineError):
    """HTTP 404 from Redmine."""


class RedmineAuthError(RedmineError):
    """HTTP 401 or 403 from Redmine."""


class RedmineNetworkError(RedmineError):
    """Network-level failure (connection refused, DNS, timeout)."""


class RedmineAPIError(RedmineError):
    """Other HTTP errors (5xx) or malformed responses."""
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: 2 PASSED

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/client.py tests/test_client.py
git commit -m "feat(client): add RedmineError hierarchy"
```

---

## Task 4: Client base + private GET/PUT helpers

**Files:**
- Modify: `src/redmine_kit/client.py`
- Modify: `tests/conftest.py`
- Modify: `tests/test_client.py`

- [ ] **Step 1: Add the `settings` fixture to `tests/conftest.py`**

Append to `tests/conftest.py`:

```python
from redmine_kit.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings(
        api_key="test-key-xyz",
        base_url="https://redmine.test",
        project_id=211,
    )
```

- [ ] **Step 2: Write the failing tests**

Append to `tests/test_client.py`:

```python
import responses

from redmine_kit.client import RedmineClient


@responses.activate
def test_client_sends_required_headers(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/issues.json",
        json={"issues": []},
        status=200,
    )
    client = RedmineClient(settings)
    client._get("/issues.json")
    assert len(responses.calls) == 1
    headers = responses.calls[0].request.headers
    assert headers["X-Redmine-API-Key"] == "test-key-xyz"
    assert headers["Content-Type"] == "application/json"


@responses.activate
def test_client_get_returns_parsed_json(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/foo.json",
        json={"hello": "world"},
        status=200,
    )
    client = RedmineClient(settings)
    assert client._get("/foo.json") == {"hello": "world"}


@responses.activate
def test_client_put_sends_json_body(settings):
    responses.add(
        responses.PUT,
        "https://redmine.test/issues/1.json",
        status=204,
    )
    client = RedmineClient(settings)
    client._put("/issues/1.json", json={"a": 1})
    assert len(responses.calls) == 1
    import json as _json
    assert _json.loads(responses.calls[0].request.body) == {"a": 1}


@responses.activate
def test_client_404_raises_not_found(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/issues/999.json",
        json={"error": "not found"},
        status=404,
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineNotFoundError):
        client._get("/issues/999.json")


@responses.activate
def test_client_401_raises_auth_error(settings):
    responses.add(
        responses.GET, "https://redmine.test/x.json", status=401
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineAuthError):
        client._get("/x.json")


@responses.activate
def test_client_403_raises_auth_error(settings):
    responses.add(
        responses.GET, "https://redmine.test/x.json", status=403
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineAuthError):
        client._get("/x.json")


@responses.activate
def test_client_500_raises_api_error(settings):
    responses.add(
        responses.GET, "https://redmine.test/x.json", status=500
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineAPIError):
        client._get("/x.json")


@responses.activate
def test_client_invalid_json_raises_api_error(settings):
    responses.add(
        responses.GET, "https://redmine.test/x.json",
        body="<html>not json</html>", status=200,
        content_type="text/html",
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineAPIError):
        client._get("/x.json")


@responses.activate
def test_client_connection_error_raises_network_error(settings):
    import requests
    responses.add(
        responses.GET, "https://redmine.test/x.json",
        body=requests.ConnectionError("boom"),
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineNetworkError):
        client._get("/x.json")
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_client.py -v`
Expected: All new tests FAIL with `ImportError: cannot import name 'RedmineClient'`

- [ ] **Step 4: Implement `RedmineClient` base + helpers**

Append to `src/redmine_kit/client.py`:

```python
from __future__ import annotations

import requests
from loguru import logger

from redmine_kit.config import Settings


class RedmineClient:
    def __init__(self, settings: Settings, timeout: float = 10.0) -> None:
        self._settings = settings
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Content-Type": "application/json",
                "X-Redmine-API-Key": settings.api_key,
            }
        )
        self._cached_user_id: int | None = None

    def _url(self, path: str) -> str:
        return f"{self._settings.base_url}{path}"

    def _get(self, path: str, *, params: dict | None = None) -> dict:
        url = self._url(path)
        logger.debug("GET {} params={}", path, params)
        try:
            response = self._session.get(url, params=params, timeout=self._timeout)
        except requests.RequestException as e:
            raise RedmineNetworkError(str(e)) from e
        self._raise_for_status(response)
        try:
            return response.json()
        except ValueError as e:
            raise RedmineAPIError(f"Malformed JSON response from {path}") from e

    def _put(self, path: str, *, json: dict) -> None:
        url = self._url(path)
        logger.debug("PUT {} body_keys={}", path, list(json.get("issue", {}).keys()))
        try:
            response = self._session.put(url, json=json, timeout=self._timeout)
        except requests.RequestException as e:
            raise RedmineNetworkError(str(e)) from e
        self._raise_for_status(response)

    @staticmethod
    def _raise_for_status(response: requests.Response) -> None:
        status = response.status_code
        if 200 <= status < 300:
            return
        if status == 404:
            raise RedmineNotFoundError(f"Not found: {response.request.url}")
        if status in (401, 403):
            raise RedmineAuthError(f"Authentication failed (HTTP {status})")
        raise RedmineAPIError(f"Redmine API error: HTTP {status}")
```

Note: place this code AFTER the exception classes already in the file. Keep `from __future__ import annotations` at the top of the file (only one is needed).

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: All PASSED (11 tests total)

- [ ] **Step 6: Commit**

```bash
git add src/redmine_kit/client.py tests/conftest.py tests/test_client.py
git commit -m "feat(client): add RedmineClient with GET/PUT helpers and status mapping"
```

---

## Task 5: Client `list_my_issues`

**Files:**
- Modify: `src/redmine_kit/client.py`
- Modify: `tests/test_client.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_client.py`:

```python
@responses.activate
def test_list_my_issues_uses_correct_query(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/issues.json",
        json={"issues": [{"id": 1}, {"id": 2}]},
        status=200,
    )
    client = RedmineClient(settings)
    result = client.list_my_issues()
    assert result == [{"id": 1}, {"id": 2}]
    call = responses.calls[0]
    assert "assigned_to_id=me" in call.request.url
    assert "project_id=211" in call.request.url
    assert "status_id=1%2C2%2C4" in call.request.url  # comma URL-encoded
    assert "limit=20" in call.request.url
    assert "offset=0" in call.request.url
    assert "sort=updated_on" in call.request.url


@responses.activate
def test_list_my_issues_respects_overrides(settings):
    responses.add(
        responses.GET, "https://redmine.test/issues.json",
        json={"issues": []}, status=200,
    )
    client = RedmineClient(settings)
    client.list_my_issues(limit=50, offset=10, status_ids="1,2")
    call = responses.calls[0]
    assert "limit=50" in call.request.url
    assert "offset=10" in call.request.url
    assert "status_id=1%2C2" in call.request.url


@responses.activate
def test_list_my_issues_empty_response(settings):
    responses.add(
        responses.GET, "https://redmine.test/issues.json",
        json={}, status=200,  # missing "issues" key
    )
    client = RedmineClient(settings)
    assert client.list_my_issues() == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_client.py -v -k list_my_issues`
Expected: 3 FAIL with `AttributeError: 'RedmineClient' object has no attribute 'list_my_issues'`

- [ ] **Step 3: Implement `list_my_issues`**

Add the method to `RedmineClient` in `src/redmine_kit/client.py` (place it after `__init__`, before the private helpers):

```python
    def list_my_issues(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        status_ids: str = "1,2,4",
    ) -> list[dict]:
        params = {
            "assigned_to_id": "me",
            "project_id": self._settings.project_id,
            "status_id": status_ids,
            "offset": offset,
            "limit": limit,
            "sort": "updated_on",
        }
        data = self._get("/issues.json", params=params)
        return data.get("issues", [])
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: All PASSED (14 tests total)

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/client.py tests/test_client.py
git commit -m "feat(client): add list_my_issues"
```

---

## Task 6: Client `get_issue`

**Files:**
- Modify: `src/redmine_kit/client.py`
- Modify: `tests/test_client.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_client.py`:

```python
@responses.activate
def test_get_issue_returns_issue_dict(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/issues/42.json",
        json={"issue": {"id": 42, "subject": "hi"}},
        status=200,
    )
    client = RedmineClient(settings)
    issue = client.get_issue(42)
    assert issue == {"id": 42, "subject": "hi"}


@responses.activate
def test_get_issue_includes_attachments(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/issues/42.json",
        json={"issue": {"id": 42}},
        status=200,
    )
    client = RedmineClient(settings)
    client.get_issue(42)
    assert "include=attachments" in responses.calls[0].request.url


@responses.activate
def test_get_issue_404_raises(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/issues/999.json",
        status=404,
    )
    client = RedmineClient(settings)
    with pytest.raises(RedmineNotFoundError):
        client.get_issue(999)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_client.py -v -k get_issue`
Expected: 3 FAIL with `AttributeError`

- [ ] **Step 3: Implement `get_issue`**

Add to `RedmineClient`:

```python
    def get_issue(self, issue_id: int) -> dict:
        data = self._get(f"/issues/{issue_id}.json", params={"include": "attachments"})
        return data["issue"]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: All PASSED (17 tests)

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/client.py tests/test_client.py
git commit -m "feat(client): add get_issue with attachments include"
```

---

## Task 7: Client `update_issue`

**Files:**
- Modify: `src/redmine_kit/client.py`
- Modify: `tests/test_client.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_client.py`:

```python
@responses.activate
def test_update_issue_with_both_fields(settings):
    responses.add(
        responses.PUT, "https://redmine.test/issues/5.json", status=204,
    )
    client = RedmineClient(settings)
    client.update_issue(5, status_id=3, assigned_to_id=99)
    import json as _json
    body = _json.loads(responses.calls[0].request.body)
    assert body == {"issue": {"status_id": 3, "assigned_to_id": 99}}


@responses.activate
def test_update_issue_status_only(settings):
    responses.add(
        responses.PUT, "https://redmine.test/issues/5.json", status=204,
    )
    client = RedmineClient(settings)
    client.update_issue(5, status_id=2)
    import json as _json
    body = _json.loads(responses.calls[0].request.body)
    assert body == {"issue": {"status_id": 2}}
    assert "assigned_to_id" not in body["issue"]


@responses.activate
def test_update_issue_assignee_only(settings):
    responses.add(
        responses.PUT, "https://redmine.test/issues/5.json", status=204,
    )
    client = RedmineClient(settings)
    client.update_issue(5, assigned_to_id=99)
    import json as _json
    body = _json.loads(responses.calls[0].request.body)
    assert body == {"issue": {"assigned_to_id": 99}}
    assert "status_id" not in body["issue"]


def test_update_issue_with_no_fields_raises(settings):
    client = RedmineClient(settings)
    with pytest.raises(ValueError):
        client.update_issue(5)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_client.py -v -k update_issue`
Expected: 4 FAIL with `AttributeError` (or TypeError on the kwargless one)

- [ ] **Step 3: Implement `update_issue`**

Add to `RedmineClient`:

```python
    def update_issue(
        self,
        issue_id: int,
        *,
        status_id: int | None = None,
        assigned_to_id: int | None = None,
    ) -> None:
        payload: dict = {}
        if status_id is not None:
            payload["status_id"] = status_id
        if assigned_to_id is not None:
            payload["assigned_to_id"] = assigned_to_id
        if not payload:
            raise ValueError("update_issue requires at least one field to change")
        self._put(f"/issues/{issue_id}.json", json={"issue": payload})
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: All PASSED (21 tests)

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/client.py tests/test_client.py
git commit -m "feat(client): add update_issue with optional fields"
```

---

## Task 8: Client `get_current_user_id` with caching

**Files:**
- Modify: `src/redmine_kit/client.py`
- Modify: `tests/test_client.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_client.py`:

```python
@responses.activate
def test_get_current_user_id_returns_id(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/users/current.json",
        json={"user": {"id": 17, "login": "alice"}},
        status=200,
    )
    client = RedmineClient(settings)
    assert client.get_current_user_id() == 17


@responses.activate
def test_get_current_user_id_is_cached(settings):
    responses.add(
        responses.GET,
        "https://redmine.test/users/current.json",
        json={"user": {"id": 17}},
        status=200,
    )
    client = RedmineClient(settings)
    client.get_current_user_id()
    client.get_current_user_id()
    client.get_current_user_id()
    assert len(responses.calls) == 1  # only the first call hit the network
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_client.py -v -k current_user`
Expected: 2 FAIL with `AttributeError`

- [ ] **Step 3: Implement `get_current_user_id`**

Add to `RedmineClient`:

```python
    def get_current_user_id(self) -> int:
        """Returns the numeric user ID for the API key's owner.

        Cached on the client instance — Redmine's PUT API needs a numeric ID;
        the 'me' shortcut only works in queries.
        """
        if self._cached_user_id is None:
            data = self._get("/users/current.json")
            self._cached_user_id = int(data["user"]["id"])
        return self._cached_user_id
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: All PASSED (23 tests)

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/client.py tests/test_client.py
git commit -m "feat(client): add get_current_user_id with per-instance caching"
```

---

## Task 9: Client `download_attachment`

**Files:**
- Modify: `src/redmine_kit/client.py`
- Modify: `tests/test_client.py`

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_client.py`:

```python
from pathlib import Path


@responses.activate
def test_download_attachment_writes_file(settings, tmp_path: Path):
    url = "https://redmine.test/attachments/download/1/screenshot.png"
    responses.add(
        responses.GET, url,
        body=b"\x89PNG\r\n\x1a\nFAKE",
        status=200,
        content_type="image/png",
    )
    client = RedmineClient(settings)
    dest = tmp_path / "screenshot.png"
    client.download_attachment(url, dest)
    assert dest.exists()
    assert dest.read_bytes() == b"\x89PNG\r\n\x1a\nFAKE"


@responses.activate
def test_download_attachment_sends_api_key_header(settings, tmp_path: Path):
    url = "https://redmine.test/attachments/download/1/x.png"
    responses.add(
        responses.GET, url, body=b"data", status=200,
    )
    client = RedmineClient(settings)
    client.download_attachment(url, tmp_path / "x.png")
    headers = responses.calls[0].request.headers
    assert headers["X-Redmine-API-Key"] == "test-key-xyz"


@responses.activate
def test_download_attachment_404_raises(settings, tmp_path: Path):
    url = "https://redmine.test/attachments/download/1/x.png"
    responses.add(responses.GET, url, status=404)
    client = RedmineClient(settings)
    with pytest.raises(RedmineNotFoundError):
        client.download_attachment(url, tmp_path / "x.png")


@responses.activate
def test_download_attachment_does_not_leave_partial_file_on_failure(
    settings, tmp_path: Path
):
    url = "https://redmine.test/attachments/download/1/x.png"
    responses.add(responses.GET, url, status=500)
    client = RedmineClient(settings)
    dest = tmp_path / "x.png"
    with pytest.raises(RedmineAPIError):
        client.download_attachment(url, dest)
    assert not dest.exists()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_client.py -v -k download_attachment`
Expected: 4 FAIL with `AttributeError`

- [ ] **Step 3: Add `os` and `Path` imports to the top of `client.py`**

Add to the existing imports at the top of `src/redmine_kit/client.py`:

```python
import os
from pathlib import Path
```

After this step, the import section of `client.py` should look like:

```python
from __future__ import annotations

import os
from pathlib import Path

import requests
from loguru import logger

from redmine_kit.config import Settings
```

- [ ] **Step 4: Implement `download_attachment`**

Add this method to `RedmineClient`:

```python
    def download_attachment(self, url: str, dest: Path) -> None:
        """Streamed download of an attachment to `dest`.

        Writes to a `.tmp` sibling first then atomically renames so a failed
        download never leaves a partial file at the final path.
        """
        logger.debug("GET attachment {} -> {}", url, dest)
        try:
            response = self._session.get(url, timeout=self._timeout, stream=True)
        except requests.RequestException as e:
            raise RedmineNetworkError(str(e)) from e
        self._raise_for_status(response)

        tmp_path = Path(str(dest) + ".tmp")
        try:
            with open(tmp_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            os.replace(tmp_path, dest)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_client.py -v`
Expected: All PASSED (27 tests)

- [ ] **Step 6: Commit**

```bash
git add src/redmine_kit/client.py tests/test_client.py
git commit -m "feat(client): add download_attachment with atomic write"
```

---

## Task 10: Models

**Files:**
- Create: `src/redmine_kit/models.py`
- Create: `tests/test_models.py`
- Modify: `tests/conftest.py` (add sample API payloads)

- [ ] **Step 1: Add sample payload fixtures to `tests/conftest.py`**

Append:

```python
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
```

- [ ] **Step 2: Write failing tests**

Create `tests/test_models.py`:

```python
from __future__ import annotations

import pytest

from redmine_kit.models import Attachment, Author, Issue, IssueSummary


def test_issue_summary_from_api(sample_issue_summary_payload):
    s = IssueSummary.from_api(sample_issue_summary_payload)
    assert s.id == 1234
    assert s.subject == "Login button broken"
    assert s.status == "Open"
    assert s.updated_on == "2026-05-04T13:22:01Z"


def test_issue_from_api(sample_issue_payload):
    i = Issue.from_api(sample_issue_payload)
    assert i.id == 1234
    assert i.subject == "Login button broken"
    assert i.description == "Clicking does nothing on Safari."
    assert i.status == "Open"
    assert i.author == Author(id=7, name="Alice Smith")
    assert len(i.attachments) == 2
    assert i.attachments[0].filename == "screenshot.png"


def test_issue_from_api_without_attachments(sample_issue_payload_no_attachments):
    i = Issue.from_api(sample_issue_payload_no_attachments)
    assert i.attachments == []


def test_issue_from_api_handles_missing_description():
    payload = {
        "id": 1, "subject": "x",
        "status": {"id": 1, "name": "Open"},
        "author": {"id": 1, "name": "A"},
    }
    i = Issue.from_api(payload)
    assert i.description == ""


@pytest.mark.parametrize("ct,expected", [
    ("image/png", True),
    ("image/jpeg", True),
    ("IMAGE/PNG", True),
    ("image/svg+xml", True),
    ("application/pdf", False),
    ("text/plain", False),
    ("", False),
])
def test_attachment_is_image(ct, expected):
    a = Attachment(id=1, filename="x", content_type=ct, content_url="http://x")
    assert a.is_image is expected


def test_attachment_is_image_with_none_content_type():
    # Defensive: if API ever omits content_type, we don't crash
    a = Attachment(id=1, filename="x", content_type=None, content_url="http://x")  # type: ignore[arg-type]
    assert a.is_image is False
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_models.py -v`
Expected: All FAIL with `ModuleNotFoundError`

- [ ] **Step 4: Implement `src/redmine_kit/models.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Author:
    id: int
    name: str


@dataclass(frozen=True)
class Attachment:
    id: int
    filename: str
    content_type: str
    content_url: str

    @property
    def is_image(self) -> bool:
        return (self.content_type or "").lower().startswith("image/")


@dataclass(frozen=True)
class IssueSummary:
    id: int
    subject: str
    status: str
    updated_on: str

    @classmethod
    def from_api(cls, payload: dict) -> "IssueSummary":
        return cls(
            id=int(payload["id"]),
            subject=payload.get("subject", ""),
            status=payload.get("status", {}).get("name", ""),
            updated_on=payload.get("updated_on", ""),
        )


@dataclass(frozen=True)
class Issue:
    id: int
    subject: str
    description: str
    status: str
    author: Author
    attachments: list[Attachment] = field(default_factory=list)

    @classmethod
    def from_api(cls, payload: dict) -> "Issue":
        author_payload = payload.get("author") or {}
        attachments_payload = payload.get("attachments") or []
        return cls(
            id=int(payload["id"]),
            subject=payload.get("subject", ""),
            description=payload.get("description", "") or "",
            status=payload.get("status", {}).get("name", ""),
            author=Author(
                id=int(author_payload.get("id", 0)),
                name=author_payload.get("name", ""),
            ),
            attachments=[
                Attachment(
                    id=int(a["id"]),
                    filename=a.get("filename", ""),
                    content_type=a.get("content_type", "") or "",
                    content_url=a.get("content_url", ""),
                )
                for a in attachments_payload
            ],
        )
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_models.py -v`
Expected: All PASSED

- [ ] **Step 6: Commit**

```bash
git add src/redmine_kit/models.py tests/test_models.py tests/conftest.py
git commit -m "feat(models): add Author, Attachment, IssueSummary, Issue dataclasses"
```

---

## Task 11: Formatters

**Files:**
- Create: `src/redmine_kit/formatters.py`
- Create: `tests/test_formatters.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_formatters.py`:

```python
from __future__ import annotations

from rich.console import Console
from rich.table import Table

from redmine_kit.formatters import (
    format_updated_on,
    render_issue_detail,
    render_issue_table,
)
from redmine_kit.models import Author, Issue, IssueSummary


def _render_to_string(renderable) -> str:
    console = Console(record=True, width=120)
    console.print(renderable)
    return console.export_text()


def test_format_updated_on_valid_iso():
    assert format_updated_on("2026-05-04T13:22:01Z") == "2026-05-04 13:22"


def test_format_updated_on_unparseable_returns_input():
    assert format_updated_on("not a date") == "not a date"


def test_format_updated_on_empty_returns_dash():
    assert format_updated_on("") == "—"


def test_render_issue_table_empty_shows_friendly_message():
    out = _render_to_string(render_issue_table([]))
    assert "No issues assigned to you" in out


def test_render_issue_table_includes_columns():
    issues = [
        IssueSummary(id=1234, subject="Login broken", status="Open",
                     updated_on="2026-05-04T13:22:01Z"),
    ]
    table = render_issue_table(issues)
    assert isinstance(table, Table)
    out = _render_to_string(table)
    assert "1234" in out
    assert "Login broken" in out
    assert "Open" in out
    assert "2026-05-04 13:22" in out


def test_render_issue_detail_includes_all_fields():
    issue = Issue(
        id=1234,
        subject="Login broken",
        description="Cannot log in on Safari.",
        status="Open",
        author=Author(id=7, name="Alice Smith"),
        attachments=[],
    )
    out = _render_to_string(render_issue_detail(issue))
    assert "1234" in out
    assert "Login broken" in out
    assert "Cannot log in on Safari." in out
    assert "Open" in out
    assert "Alice Smith" in out


def test_render_issue_detail_handles_empty_description():
    issue = Issue(
        id=1, subject="x", description="", status="Open",
        author=Author(id=1, name="A"), attachments=[],
    )
    out = _render_to_string(render_issue_detail(issue))
    assert "—" in out  # empty description rendered as dash
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_formatters.py -v`
Expected: All FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement `src/redmine_kit/formatters.py`**

```python
from __future__ import annotations

from datetime import datetime

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from redmine_kit.models import Issue, IssueSummary

_STATUS_COLORS = {
    "Open": "yellow",
    "In Progress": "cyan",
    "Reopened": "red",
    "Resolved": "green",
    "Closed": "dim",
    "Rejected": "magenta",
}

_DASH = "—"


def format_updated_on(iso_ts: str) -> str:
    """'2026-05-04T13:22:01Z' -> '2026-05-04 13:22'.

    Returns the input unchanged if it can't be parsed; '—' if empty.
    """
    if not iso_ts:
        return _DASH
    try:
        dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    except ValueError:
        return iso_ts
    return dt.strftime("%Y-%m-%d %H:%M")


def _status_text(status: str) -> Text:
    return Text(status or _DASH, style=_STATUS_COLORS.get(status, ""))


def render_issue_table(issues: list[IssueSummary]):
    if not issues:
        return Text("No issues assigned to you.", style="dim")
    table = Table(box=box.SIMPLE, show_header=True, header_style="bold")
    table.add_column("ID", justify="right", style="dim")
    table.add_column("Subject")
    table.add_column("Status")
    table.add_column("Updated")
    for i in issues:
        table.add_row(
            str(i.id),
            i.subject or _DASH,
            _status_text(i.status),
            format_updated_on(i.updated_on),
        )
    return table


def render_issue_detail(issue: Issue) -> Group:
    header_lines = [
        Text.assemble(("Status: ", "bold"), _status_text(issue.status)),
        Text.assemble(
            ("Author: ", "bold"),
            (issue.author.name or _DASH, ""),
        ),
    ]
    header_panel = Panel(
        Group(*header_lines),
        title=f"#{issue.id} — {issue.subject or _DASH}",
        title_align="left",
    )
    description_panel = Panel(
        issue.description if issue.description else Text(_DASH, style="dim"),
        title="Description",
        title_align="left",
    )
    return Group(header_panel, description_panel)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_formatters.py -v`
Expected: All PASSED

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/formatters.py tests/test_formatters.py
git commit -m "feat(formatters): add render_issue_table and render_issue_detail"
```

---

## Task 12: Images module

**Files:**
- Create: `src/redmine_kit/images.py`
- Create: `tests/test_images.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_images.py`:

```python
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from redmine_kit.images import IMAGES_DIR, download_and_open, safe_filename
from redmine_kit.models import Attachment


@pytest.mark.parametrize("original,issue_id,expected", [
    ("screenshot.png", 1234, "1234_screenshot.png"),
    ("../../etc/passwd", 1234, "1234_passwd"),
    ("/abs/path/image.jpg", 1234, "1234_image.jpg"),
    ("nested/dir/file.png", 99, "99_file.png"),
])
def test_safe_filename_strips_path_components(original, issue_id, expected):
    assert safe_filename(issue_id, original) == expected


def test_safe_filename_empty_original_falls_back():
    # When the basename comes out empty (e.g., trailing slash), use a deterministic fallback.
    # The spec says fall back to "{issue_id}_attachment_{attachment.id}", but safe_filename
    # doesn't know the attachment id — caller responsibility. So safe_filename returns
    # just "{issue_id}_attachment" when the basename is empty, and download_and_open
    # adds the attachment.id when it constructs the call.
    assert safe_filename(1234, "") == "1234_attachment"
    assert safe_filename(1234, "/") == "1234_attachment"


def test_download_and_open_creates_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client = MagicMock()
    open_calls: list[Path] = []
    monkeypatch.setattr(
        "redmine_kit.images._open_with_default_viewer",
        lambda p: open_calls.append(p),
    )
    attachments = [
        Attachment(id=1, filename="a.png", content_type="image/png",
                   content_url="http://x/a.png"),
    ]
    download_and_open(client, issue_id=42, attachments=attachments)
    assert (tmp_path / "images").exists()
    client.download_attachment.assert_called_once()
    assert open_calls == [tmp_path / "images" / "42_a.png"]


def test_download_and_open_uses_safe_filename(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client = MagicMock()
    monkeypatch.setattr(
        "redmine_kit.images._open_with_default_viewer", lambda p: None,
    )
    attachments = [
        Attachment(id=1, filename="../../evil.png", content_type="image/png",
                   content_url="http://x"),
    ]
    download_and_open(client, issue_id=42, attachments=attachments)
    called_dest = client.download_attachment.call_args.args[1]
    assert called_dest == tmp_path / "images" / "42_evil.png"


def test_download_and_open_continues_on_per_file_failure(tmp_path, monkeypatch):
    """If one download fails, the others still happen."""
    monkeypatch.chdir(tmp_path)
    client = MagicMock()
    client.download_attachment.side_effect = [Exception("boom"), None]
    open_calls: list[Path] = []
    monkeypatch.setattr(
        "redmine_kit.images._open_with_default_viewer",
        lambda p: open_calls.append(p),
    )
    attachments = [
        Attachment(id=1, filename="bad.png", content_type="image/png",
                   content_url="http://x/bad.png"),
        Attachment(id=2, filename="good.png", content_type="image/png",
                   content_url="http://x/good.png"),
    ]
    download_and_open(client, issue_id=42, attachments=attachments)
    assert client.download_attachment.call_count == 2
    # Only the successful one was opened
    assert open_calls == [tmp_path / "images" / "42_good.png"]


def test_download_and_open_handles_viewer_failure(tmp_path, monkeypatch):
    """If the viewer fails, we log a warning but don't crash."""
    monkeypatch.chdir(tmp_path)
    client = MagicMock()

    def viewer_raises(_p):
        raise FileNotFoundError("xdg-open not installed")

    monkeypatch.setattr(
        "redmine_kit.images._open_with_default_viewer", viewer_raises,
    )
    attachments = [
        Attachment(id=1, filename="a.png", content_type="image/png",
                   content_url="http://x"),
    ]
    # Should not raise:
    download_and_open(client, issue_id=42, attachments=attachments)


def test_images_dir_default():
    assert IMAGES_DIR == Path("./images")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_images.py -v`
Expected: All FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement `src/redmine_kit/images.py`**

```python
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from loguru import logger

from redmine_kit.client import RedmineClient
from redmine_kit.models import Attachment

IMAGES_DIR = Path("./images")


def safe_filename(issue_id: int, original: str) -> str:
    """Build a safe local filename for a downloaded attachment.

    Strips any path components from `original` so an attacker-controlled
    filename like `../../etc/passwd` resolves to `passwd` and cannot
    escape IMAGES_DIR.
    """
    basename = Path(original).name if original else ""
    if not basename:
        return f"{issue_id}_attachment"
    return f"{issue_id}_{basename}"


def download_and_open(
    client: RedmineClient, issue_id: int, attachments: list[Attachment]
) -> None:
    """Download each attachment to ./images and open via the OS default viewer.

    Per-file failures (download or viewer) are logged but do not abort the rest.
    """
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    for attachment in attachments:
        name = safe_filename(issue_id, attachment.filename)
        if name == f"{issue_id}_attachment":
            # disambiguate when filename is missing/empty
            name = f"{issue_id}_attachment_{attachment.id}"
        dest = IMAGES_DIR / name
        try:
            client.download_attachment(attachment.content_url, dest)
        except Exception as e:
            logger.warning("Failed to download {}: {}", attachment.filename, e)
            continue
        try:
            _open_with_default_viewer(dest)
        except Exception as e:
            logger.warning(
                "Could not open {} with default viewer ({}). Image saved to {}.",
                dest.name, e, dest,
            )


def _open_with_default_viewer(path: Path) -> None:
    """Open `path` with the OS default image viewer.

    Uses subprocess.run with a list (no shell) so a weird filename can't
    cause shell injection.
    """
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
        return
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    result = subprocess.run([opener, str(path)], check=False)
    if result.returncode != 0:
        raise RuntimeError(f"{opener} exited with code {result.returncode}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_images.py -v`
Expected: All PASSED

- [ ] **Step 5: Commit**

```bash
git add src/redmine_kit/images.py tests/test_images.py
git commit -m "feat(images): add safe_filename and download_and_open"
```

---

## Task 13: CLI — logging setup + `list` command

**Files:**
- Modify: `src/redmine_kit/cli.py`

- [ ] **Step 1: Replace `cli.py` with logging setup + list command**

Replace the contents of `src/redmine_kit/cli.py` with:

```python
from __future__ import annotations

import sys

import typer
from loguru import logger
from rich.console import Console

from redmine_kit import __version__
from redmine_kit.client import RedmineClient
from redmine_kit.config import load_settings
from redmine_kit.formatters import render_issue_table
from redmine_kit.models import IssueSummary

app = typer.Typer(
    help="Redmine CLI — manage issues from the terminal.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()
err_console = Console(stderr=True, style="bold red")


def _configure_logging(verbose: bool) -> None:
    logger.remove()
    level = "DEBUG" if verbose else "WARNING"
    logger.add(sys.stderr, level=level,
               format="<level>{level: <7}</level> {message}")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"rmk {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Enable debug logging."
    ),
    version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    _configure_logging(verbose)


@app.command("list")
def list_cmd(
    limit: int = typer.Option(20, "--limit", "-l", min=1, max=100),
    offset: int = typer.Option(0, "--offset", min=0),
    status: str = typer.Option(
        "1,2,4", "--status", help="Comma-separated status IDs."
    ),
) -> None:
    """List issues assigned to you."""
    settings = load_settings()
    client = RedmineClient(settings)
    raw = client.list_my_issues(limit=limit, offset=offset, status_ids=status)
    summaries = [IssueSummary.from_api(i) for i in raw]
    console.print(render_issue_table(summaries))
```

- [ ] **Step 2: Verify the command parses**

Run: `uv run rmk --help`
Expected: help text now shows the `list` command and `--verbose` / `--version` options.

Run: `uv run rmk list --help`
Expected: help text shows `--limit`, `--offset`, `--status` options.

- [ ] **Step 3: Commit**

```bash
git add src/redmine_kit/cli.py
git commit -m "feat(cli): add logging setup and list command"
```

---

## Task 14: CLI — `show` command (with image flow)

**Files:**
- Modify: `src/redmine_kit/cli.py`

- [ ] **Step 1: Add the `show` command**

Add these imports to the top of `cli.py`:

```python
from redmine_kit.formatters import render_issue_detail
from redmine_kit.images import download_and_open
from redmine_kit.models import Issue
```

Append the command to `cli.py`:

```python
@app.command("show")
def show_cmd(issue_id: int = typer.Argument(..., min=1)) -> None:
    """Show details for a single issue."""
    settings = load_settings()
    client = RedmineClient(settings)
    issue = Issue.from_api(client.get_issue(issue_id))
    console.print(render_issue_detail(issue))
    images = [a for a in issue.attachments if a.is_image]
    if images and typer.confirm(
        f"This issue contains {len(images)} image(s). View them?",
        default=False,
    ):
        download_and_open(client, issue.id, images)
```

- [ ] **Step 2: Verify the command parses**

Run: `uv run rmk show --help`
Expected: help text shows the `ISSUE_ID` argument.

- [ ] **Step 3: Commit**

```bash
git add src/redmine_kit/cli.py
git commit -m "feat(cli): add show command with image-attachment flow"
```

---

## Task 15: CLI — `take`, `start`, `open`, `resolve`, `reject` commands

**Files:**
- Modify: `src/redmine_kit/cli.py`

- [ ] **Step 1: Append the five mutation commands**

Append to `cli.py`:

```python
@app.command("take")
def take_cmd(issue_id: int = typer.Argument(..., min=1)) -> None:
    """Assign an issue to yourself (status unchanged)."""
    settings = load_settings()
    client = RedmineClient(settings)
    user_id = client.get_current_user_id()
    client.update_issue(issue_id, assigned_to_id=user_id)
    console.print(f"[green]✓[/green] Issue #{issue_id} assigned to you.")


@app.command("start")
def start_cmd(issue_id: int = typer.Argument(..., min=1)) -> None:
    """Set an issue to In Progress (assignee unchanged)."""
    settings = load_settings()
    client = RedmineClient(settings)
    client.update_issue(issue_id, status_id=2)
    console.print(
        f"[green]✓[/green] Issue #{issue_id} moved to [bold]In Progress[/bold]."
    )


@app.command("open")
def open_cmd(issue_id: int = typer.Argument(..., min=1)) -> None:
    """Set an issue to Open (assignee unchanged)."""
    settings = load_settings()
    client = RedmineClient(settings)
    client.update_issue(issue_id, status_id=1)
    console.print(
        f"[green]✓[/green] Issue #{issue_id} moved to [bold]Open[/bold]."
    )


@app.command("resolve")
def resolve_cmd(issue_id: int = typer.Argument(..., min=1)) -> None:
    """Mark an issue Resolved and reassign to its original author."""
    settings = load_settings()
    client = RedmineClient(settings)
    issue = Issue.from_api(client.get_issue(issue_id))
    client.update_issue(issue_id, status_id=3, assigned_to_id=issue.author.id)
    console.print(
        f"[green]✓[/green] Issue #{issue_id} resolved and reassigned to "
        f"[bold]{issue.author.name}[/bold]."
    )


@app.command("reject")
def reject_cmd(issue_id: int = typer.Argument(..., min=1)) -> None:
    """Mark an issue Rejected and reassign to its original author."""
    settings = load_settings()
    client = RedmineClient(settings)
    issue = Issue.from_api(client.get_issue(issue_id))
    client.update_issue(issue_id, status_id=6, assigned_to_id=issue.author.id)
    console.print(
        f"[green]✓[/green] Issue #{issue_id} rejected and reassigned to "
        f"[bold]{issue.author.name}[/bold]."
    )
```

- [ ] **Step 2: Verify all commands are registered**

Run: `uv run rmk --help`
Expected: command list shows all seven: `list`, `show`, `take`, `start`, `open`, `resolve`, `reject`.

- [ ] **Step 3: Commit**

```bash
git add src/redmine_kit/cli.py
git commit -m "feat(cli): add take, start, open, resolve, reject commands"
```

---

## Task 16: CLI — error → exit-code wrapper

**Files:**
- Modify: `src/redmine_kit/cli.py`
- Modify: `pyproject.toml`

- [ ] **Step 1: Add a `main()` wrapper to `cli.py`**

Add the following imports at the top of `cli.py`:

```python
from redmine_kit.client import (
    RedmineAPIError,
    RedmineAuthError,
    RedmineNetworkError,
    RedmineNotFoundError,
)
from redmine_kit.config import ConfigError
```

Append at the bottom of `cli.py`:

```python
_EXIT_CODES = {
    ConfigError: 2,
    RedmineNotFoundError: 4,
    RedmineAuthError: 5,
    RedmineNetworkError: 6,
    RedmineAPIError: 7,
}

_USER_MESSAGES = {
    ConfigError: "Configuration error: {msg}",
    RedmineNotFoundError: "{msg}",
    RedmineAuthError: "Authentication failed. Check REDMINE_API_KEY.",
    RedmineNetworkError: "Network error: {msg}. Check connection / VPN.",
    RedmineAPIError: "Redmine API error: {msg}",
}


def main() -> None:
    """Console-script entry point. Maps known exceptions to exit codes."""
    try:
        app()
    except SystemExit:
        raise
    except tuple(_EXIT_CODES.keys()) as e:
        template = _USER_MESSAGES[type(e)]
        err_console.print(template.format(msg=str(e)))
        raise SystemExit(_EXIT_CODES[type(e)])
    except Exception as e:
        err_console.print(f"Unexpected error: {e}")
        err_console.print("Re-run with --verbose for the full traceback.", style="dim")
        raise SystemExit(1)
```

- [ ] **Step 2: Update entry point in `pyproject.toml`**

Edit `pyproject.toml`. Change:

```toml
[project.scripts]
rmk = "redmine_kit.cli:app"
```

To:

```toml
[project.scripts]
rmk = "redmine_kit.cli:main"
```

- [ ] **Step 3: Reinstall and verify**

Run: `uv sync --all-extras --group dev`
Then: `uv run rmk list`
Expected: if `REDMINE_API_KEY` is unset, prints `Configuration error: REDMINE_API_KEY is not set...` in red and exits with code 2 (verify with `echo $?` after the command).

- [ ] **Step 4: Commit**

```bash
git add src/redmine_kit/cli.py pyproject.toml
git commit -m "feat(cli): map known exceptions to exit codes via main() wrapper"
```

---

## Task 17: CI workflow

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Create the workflow file**

```yaml
name: CI

on:
  push:
  pull_request:

jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Install Python and uv via mise
        uses: jdx/mise-action@v2

      - name: Install dependencies
        run: uv sync --all-extras --group dev

      - name: Lint (ruff)
        run: uv run ruff check .

      - name: Format check (black)
        run: uv run black --check .

      - name: Import order check (isort)
        run: uv run isort --check-only .

      - name: Tests
        run: uv run pytest -q
```

- [ ] **Step 2: Run the same checks locally to verify CI will pass**

Run all three formatters/linters first to bring the code into compliance:

```bash
uv run isort .
uv run black .
uv run ruff check --fix .
```

Then verify:

```bash
uv run isort --check-only .
uv run black --check .
uv run ruff check .
uv run pytest -q
```

Expected: all four commands exit 0.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/ci.yml
# Also commit any formatting changes from step 2:
git add -u
git commit -m "ci: add github actions workflow with lint/format/test"
```

---

## Task 18: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create `README.md`**

```markdown
# redmine-kit (`rmk`)

A small terminal CLI for managing Redmine issues from the command line.

## Install

Bootstrap the toolchain (one-time, installs the Python and `uv` versions pinned in `mise.toml`):

```bash
mise install
```

Install `rmk` globally:

```bash
uv tool install .
```

Or for development (uses the local virtualenv):

```bash
uv sync --all-extras --group dev
uv run rmk --help
```

## Configure

Copy `.env.example` to `.env` and fill in your Redmine API key:

```bash
cp .env.example .env
$EDITOR .env
```

| Variable | Required | Default |
|---|---|---|
| `REDMINE_API_KEY` | yes | — |
| `REDMINE_BASE_URL` | no | `https://redmine.myapp.com` |
| `REDMINE_PROJECT_ID` | no | `211` |

You can find your API key in Redmine under **Account → API access key**.

## Commands

### `rmk list`

List issues assigned to you (open / in-progress / reopened, most recent first).

```bash
rmk list
rmk list --limit 50
rmk list --status 1,2,4,5
```

### `rmk show <issue_id>`

Show full issue details. If the issue has image attachments, you'll be prompted to download and open them in your default image viewer.

```bash
rmk show 1234
```

Downloaded images are saved to `./images/<issue_id>_<filename>`.

### `rmk take <issue_id>`

Assign an issue to yourself. Status unchanged.

### `rmk start <issue_id>`

Set an issue to **In Progress**. Assignee unchanged.

### `rmk open <issue_id>`

Set an issue to **Open**. Assignee unchanged.

### `rmk resolve <issue_id>`

Mark an issue **Resolved** and reassign it back to its original author.

### `rmk reject <issue_id>`

Mark an issue **Rejected** and reassign it back to its original author.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | unexpected error (re-run with `--verbose` for traceback) |
| 2 | configuration error (e.g., missing `REDMINE_API_KEY`) |
| 4 | issue not found |
| 5 | authentication failed |
| 6 | network error |
| 7 | Redmine API error |

## Development

```bash
mise install                      # tool versions (one-time)
uv sync --all-extras --group dev  # python deps
uv run pytest                     # tests
uv run ruff check .               # lint
uv run black --check .            # format check
uv run isort --check-only .       # import order check
```

CI runs all of the above on every push and pull request.
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with install, config, usage, and dev workflow"
```

---

## Final verification

- [ ] **Run the full local CI check**

```bash
uv run ruff check .
uv run black --check .
uv run isort --check-only .
uv run pytest -v
```

Expected: all commands exit 0; pytest reports all tests passing.

- [ ] **Smoke-test the CLI surface**

```bash
uv run rmk --version
uv run rmk --help
uv run rmk list --help
uv run rmk show --help
uv run rmk take --help
uv run rmk start --help
uv run rmk open --help
uv run rmk resolve --help
uv run rmk reject --help
```

Expected: each prints help text without errors. Confirms no syntax errors and all seven commands are registered.

- [ ] **Manual end-to-end (requires real Redmine credentials)**

If you have access to a live Redmine instance:

```bash
cp .env.example .env
$EDITOR .env  # set REDMINE_API_KEY
uv run rmk list
```

Expected: a table of your assigned issues. Skip this step if no live instance is available — CI tests cover the API client behavior with mocked HTTP.
