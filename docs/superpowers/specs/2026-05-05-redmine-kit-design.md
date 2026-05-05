# Redmine Kit (`rmk`) — Design Spec

**Date:** 2026-05-05
**Status:** Approved for implementation

## 1. Overview

`rmk` is a Python CLI for managing Redmine issues from the terminal via Redmine's REST API. It targets a single user's daily workflow: list issues assigned to me, view issue details (with image attachments), and resolve issues by sending them back to their author.

### Goals

- Seven commands: `list`, `show <id>`, `take <id>`, `start <id>`, `open <id>`, `resolve <id>`, `reject <id>`.
- Clean terminal output (tables, panels) via `rich`.
- Configurable via `.env`; sensible defaults match the production Redmine instance.
- Graceful error handling — no Python tracebacks in normal failure modes.
- Tool versions pinned via `mise` so local and CI use the same Python/uv.
- CI on every push: lint, format check, import-order check, tests.

### Non-goals (v1)

- Creating new issues, adding comments, or editing arbitrary fields.
- Markdown/textile rendering of descriptions (descriptions are shown as plain text).
- Caching or offline mode.
- Multi-account support.
- Release/publish automation in CI.

## 2. Tooling & Project Layout

### Stack

- **Python 3.11+** — modern type hints, `tomllib`, matches `uv` defaults.
- **`mise`** — pins tool versions (Python, `uv`) so local and CI match. Local: `mise install` bootstraps everything.
- **`uv`** — environment + dependency management (`uv sync`, `uv run rmk`).
- **`typer`** — CLI framework.
- **`requests`** — HTTP client (single `Session` for connection pooling and shared headers).
- **`rich`** — terminal output (tables, panels, color).
- **`loguru`** — logging (DEBUG sink on `--verbose`, otherwise WARNING+ only).
- **`python-dotenv`** — load `.env` at startup.
- **Dev:** `pytest`, `responses` (HTTP mocking), `ruff`, `black`, `isort`.

### Layout

```
redmine-kit/
├── .github/workflows/ci.yml
├── .env.example
├── .gitignore
├── mise.toml
├── pyproject.toml
├── README.md
├── src/redmine_kit/
│   ├── __init__.py        # __version__
│   ├── __main__.py        # python -m redmine_kit
│   ├── cli.py             # Typer app + 3 command functions
│   ├── config.py          # Settings, load_settings()
│   ├── client.py          # RedmineClient + exceptions
│   ├── models.py          # Issue, IssueSummary, Author, Attachment
│   ├── formatters.py      # render_issue_table, render_issue_detail
│   └── images.py          # download_and_open + helpers
├── tests/
│   ├── conftest.py
│   ├── test_client.py
│   └── test_formatters.py
└── images/                # created lazily; gitignored
```

### Configuration files

- **`pyproject.toml`** — declares the build (hatchling), runtime + dev dependencies, the entry point `[project.scripts] rmk = "redmine_kit.cli:app"`, and tool config for `ruff`, `black`, `isort`, `pytest`. Line length 100. `isort` profile = `black`.
- **`.gitignore`** — `.env`, `images/`, `__pycache__/`, `.venv/`, `dist/`, `.pytest_cache/`, `.ruff_cache/`.
- **`.env.example`** — checked in with `REDMINE_API_KEY=your_api_key_here` and the two optional overrides commented out.

### `mise.toml`

Pins tool versions so contributors and CI use the same Python and `uv`:

```toml
[tools]
python = "3.12"
uv = "latest"
```

Bootstrapping: `mise install` (one command) installs the right Python and `uv`. No system Python or manual `uv` install needed.

### Distribution

Installable as a console script:

```bash
mise install                   # one-time: installs Python + uv
uv tool install .              # installs `rmk` globally
# or for development:
uv sync && uv run rmk list
```

## 3. Configuration

Loaded once at startup by every command, before the API client is constructed.

### Environment variables

| Variable | Required | Default |
|---|---|---|
| `REDMINE_API_KEY` | yes | — |
| `REDMINE_BASE_URL` | no | `https://redmine.myapp.com` |
| `REDMINE_PROJECT_ID` | no | `211` |

### `config.py`

```python
@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str
    project_id: int

class ConfigError(Exception): ...

def load_settings() -> Settings:
    load_dotenv()
    api_key = os.getenv("REDMINE_API_KEY")
    if not api_key:
        raise ConfigError("REDMINE_API_KEY is not set. Add it to .env or export it.")
    return Settings(
        api_key=api_key,
        base_url=os.getenv("REDMINE_BASE_URL", "https://redmine.myapp.com").rstrip("/"),
        project_id=int(os.getenv("REDMINE_PROJECT_ID", "211")),
    )
```

- `Settings` is frozen — no mid-run mutation.
- `ConfigError` is caught at the CLI top level → printed in red, exit 2. No traceback.
- `base_url` is normalized (trailing slash stripped) so the client can concatenate paths naively.
- The API key is **never logged**, even at DEBUG. We simply never pass it to log calls.

## 4. API Client

### Exception hierarchy (`client.py`)

```python
class RedmineError(Exception): ...                # base
class RedmineNotFoundError(RedmineError): ...     # 404
class RedmineAuthError(RedmineError): ...         # 401, 403
class RedmineNetworkError(RedmineError): ...      # connection, timeout, DNS
class RedmineAPIError(RedmineError): ...          # 5xx, malformed JSON, other 4xx
```

### `RedmineClient`

```python
class RedmineClient:
    def __init__(self, settings: Settings, timeout: float = 10.0):
        self._settings = settings
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({
            "Content-Type": "application/json",
            "X-Redmine-API-Key": settings.api_key,
        })
        self._cached_user_id: int | None = None

    def list_my_issues(self, *, limit: int = 20, offset: int = 0,
                       status_ids: str = "1,2,4") -> list[dict]:
        params = {
            "assigned_to_id": "me",
            "project_id": self._settings.project_id,
            "status_id": status_ids,
            "offset": offset,
            "limit": limit,
            "sort": "updated_on",
        }
        return self._get("/issues.json", params=params).get("issues", [])

    def get_issue(self, issue_id: int) -> dict:
        return self._get(f"/issues/{issue_id}.json",
                         params={"include": "attachments"})["issue"]

    def update_issue(self, issue_id: int, *, status_id: int | None = None,
                     assigned_to_id: int | None = None) -> None:
        payload: dict = {}
        if status_id is not None:
            payload["status_id"] = status_id
        if assigned_to_id is not None:
            payload["assigned_to_id"] = assigned_to_id
        if not payload:
            raise ValueError("update_issue requires at least one field to change")
        self._put(f"/issues/{issue_id}.json", json={"issue": payload})

    def get_current_user_id(self) -> int:
        """Returns the numeric user ID for the API key's owner.
        Cached on the client instance after the first call —
        Redmine's PUT API needs a numeric ID; the 'me' shortcut only works in queries."""
        if self._cached_user_id is None:
            data = self._get("/users/current.json")
            self._cached_user_id = int(data["user"]["id"])
        return self._cached_user_id

    def download_attachment(self, url: str, dest: Path) -> None:
        # streamed GET via self._session; writes to dest atomically (temp + rename)
        ...

    def _get(self, path: str, *, params: dict | None = None) -> dict: ...
    def _put(self, path: str, *, json: dict) -> None: ...
```

### Design points

- **Single `Session`** — connection pooling and headers attached once, so the API key isn't passed to every method.
- **`include=attachments`** is added to `get_issue` — Redmine omits attachments by default, and the `show` command's image-handling step requires them.
- **`_get` / `_put` private helpers** centralize timeout, status-code → exception mapping, JSON parse errors, and `requests.RequestException` → `RedmineNetworkError` translation. One place to fix any of them.
- **Returns plain dicts, not models.** Models are constructed in the formatter layer. This keeps the client a thin transport, easy to mock in tests by stubbing `_session.get/put`.
- **`download_attachment` reuses the session** — Redmine attachment URLs require the `X-Redmine-API-Key` header. Streamed write so large PNGs don't load into memory.
- **Default timeout 10s** — keeps a hung server from hanging the CLI.
- **Logging:** every HTTP call logs method + path + status at DEBUG. Query params logged (no secrets there). The API key header is never logged.

## 5. Models & Formatters

### `models.py`

Small dataclasses, only the fields we render. `from_api` classmethods isolate Redmine's JSON shape from the rest of the code.

```python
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
class IssueSummary:        # for list rendering
    id: int
    subject: str
    status: str
    updated_on: str        # ISO string from API; formatted at render time

    @classmethod
    def from_api(cls, payload: dict) -> "IssueSummary": ...

@dataclass(frozen=True)
class Issue:               # for show rendering
    id: int
    subject: str
    description: str
    status: str
    author: Author
    attachments: list[Attachment]

    @classmethod
    def from_api(cls, payload: dict) -> "Issue": ...
```

### `formatters.py`

Pure functions: take models, return `rich` renderables. **No printing, no I/O.** The CLI does `console.print(render_x(...))`.

```python
def render_issue_table(issues: list[IssueSummary]) -> Table: ...
def render_issue_detail(issue: Issue) -> Group: ...
def format_updated_on(iso_ts: str) -> str:
    """'2026-05-04T13:22:01Z' → '2026-05-04 13:22'.
    Returns input unchanged if unparseable."""
```

### Rendering details

- **Table** uses `rich.Table` with `box=box.SIMPLE`, columns: `ID` (right-aligned, dim style), `Subject` (wrapping allowed), `Status` (color-coded: Open=yellow, In Progress=cyan, Reopened=red), `Updated`. Empty list renders as the friendly message: "No issues assigned to you."
- **Detail view** is a `rich.Group` of two stacked `Panel`s:
  - Top panel title `#1234 — <subject>`, body shows `Status:` and `Author:` as a small key/value block.
  - Bottom panel titled "Description", body is the raw description as plain text.
- **Status name comes from the API** (`issue.status.name`), not a hardcoded ID→name map. The map in the original spec is only used by `resolve` (status_id=3 = Resolved).
- **Empty/missing fields** render as a dim `—`.

Pure-function formatters mean tests are simple assertions on the returned `Table`/`Group` — no console capture, no Typer runner.

## 6. Image Handling (`show` command)

### `images.py`

```python
IMAGES_DIR = Path("./images")  # resolved from CWD at call time

def safe_filename(issue_id: int, original: str) -> str:
    """'screenshot.png' + 1234 -> '1234_screenshot.png'.
    Strips path separators (Path.name); never escapes IMAGES_DIR.
    Falls back to '{issue_id}_attachment_{attachment.id}' if the result is empty."""

def download_and_open(client: RedmineClient, issue_id: int,
                      attachments: list[Attachment]) -> None:
    """Ensure ./images exists, download each, open each via OS default viewer."""

def _open_with_default_viewer(path: Path) -> None:
    """xdg-open on Linux, open on macOS, os.startfile on Windows.
    subprocess.run([opener, str(path)], check=False) — never shell=True."""
```

### Flow inside `show`

1. Fetch issue → render and print the detail panel.
2. Filter `issue.attachments` where `is_image` is true.
3. If none → done.
4. If one or more → prompt **once**: `"This issue contains N image(s). View them? [y/N]"` via `typer.confirm(default=False)`.
5. If yes:
   - `IMAGES_DIR.mkdir(parents=True, exist_ok=True)` — created lazily on first use.
   - For each image, `dest = IMAGES_DIR / safe_filename(issue_id, attachment.filename)`. **Always overwrite** existing files (so re-uploaded attachments stay fresh).
   - Download via `client.download_attachment(attachment.content_url, dest)`. Streamed write.
   - Show a small `rich` progress indicator per file (`Downloading 1234_screenshot.png…`).
   - On success, call `_open_with_default_viewer(dest)`.
   - On per-file failure (download or viewer): log a warning, continue with the rest. One bad attachment does not abort the others.

### Safety

- **Filename sanitization is non-negotiable.** `Path(original).name` strips any directory components, then we prefix with `f"{issue_id}_"`. A malicious `../../etc/passwd` resolves to `passwd`, then `1234_passwd` — cannot escape `./images`.
- **API key never leaks.** Downloads reuse the existing `Session` headers; we don't put the key in URLs or local file names.
- **No shell invocation** for opening — `subprocess.run([opener, str(path)], check=False)` with a list. On Windows, `os.startfile(str(path))`.
- **Headless environments:** if the OS opener fails, log a warning telling the user where the file was saved (`Image saved to ./images/1234_screenshot.png`). The CLI doesn't fail — the file is on disk, that's the recoverable value.

## 7. CLI Wiring & Commands

`cli.py` is the only module that touches `typer`, `rich.console`, `sys.exit`, and the user.

```python
app = typer.Typer(help="Redmine CLI — manage issues from the terminal.",
                  no_args_is_help=True, add_completion=False)
console = Console()
err_console = Console(stderr=True, style="bold red")

@app.callback()
def _root(verbose: bool = typer.Option(False, "--verbose", "-v",
          help="Enable debug logging.")):
    _configure_logging(verbose)

@app.command("list")
def list_cmd(
    limit: int = typer.Option(20, "--limit", "-l", min=1, max=100),
    offset: int = typer.Option(0, "--offset", min=0),
    status: str = typer.Option("1,2,4", "--status",
                               help="Comma-separated status IDs."),
):
    settings = load_settings()
    client = RedmineClient(settings)
    issues = client.list_my_issues(limit=limit, offset=offset, status_ids=status)
    summaries = [IssueSummary.from_api(i) for i in issues]
    console.print(render_issue_table(summaries))

@app.command("show")
def show_cmd(issue_id: int = typer.Argument(..., min=1)):
    settings = load_settings()
    client = RedmineClient(settings)
    issue = Issue.from_api(client.get_issue(issue_id))
    console.print(render_issue_detail(issue))
    images = [a for a in issue.attachments if a.is_image]
    if images and typer.confirm(
        f"This issue contains {len(images)} image(s). View them?", default=False):
        download_and_open(client, issue.id, images)

@app.command("take")
def take_cmd(issue_id: int = typer.Argument(..., min=1)):
    settings = load_settings()
    client = RedmineClient(settings)
    user_id = client.get_current_user_id()
    client.update_issue(issue_id, assigned_to_id=user_id)  # status unchanged
    console.print(f"[green]✓[/green] Issue #{issue_id} assigned to you.")

@app.command("start")
def start_cmd(issue_id: int = typer.Argument(..., min=1)):
    settings = load_settings()
    client = RedmineClient(settings)
    client.update_issue(issue_id, status_id=2)  # 2 = In Progress; assignee unchanged
    console.print(f"[green]✓[/green] Issue #{issue_id} moved to [bold]In Progress[/bold].")

@app.command("open")
def open_cmd(issue_id: int = typer.Argument(..., min=1)):
    settings = load_settings()
    client = RedmineClient(settings)
    client.update_issue(issue_id, status_id=1)  # 1 = Open; assignee unchanged
    console.print(f"[green]✓[/green] Issue #{issue_id} moved to [bold]Open[/bold].")

@app.command("resolve")
def resolve_cmd(issue_id: int = typer.Argument(..., min=1)):
    settings = load_settings()
    client = RedmineClient(settings)
    issue = Issue.from_api(client.get_issue(issue_id))
    client.update_issue(issue_id, status_id=3, assigned_to_id=issue.author.id)
    console.print(f"[green]✓[/green] Issue #{issue_id} resolved and reassigned to "
                  f"[bold]{issue.author.name}[/bold].")

@app.command("reject")
def reject_cmd(issue_id: int = typer.Argument(..., min=1)):
    settings = load_settings()
    client = RedmineClient(settings)
    issue = Issue.from_api(client.get_issue(issue_id))
    client.update_issue(issue_id, status_id=6, assigned_to_id=issue.author.id)
    console.print(f"[green]✓[/green] Issue #{issue_id} rejected and reassigned to "
                  f"[bold]{issue.author.name}[/bold].")
```

Each Typer function name uses a `_cmd` suffix to avoid clobbering the Python builtin `open` and to keep naming consistent across all commands.

The `start`, `take`, and `open` commands intentionally do NOT fetch the issue first — a single PUT (plus a one-time `/users/current.json` for `take`) is enough since we're not reading any field from the issue. `resolve` and `reject` still need the GET to read `author.id`.

### Defaults match the original spec

`rmk list` with no flags issues the exact request from the original spec: `assigned_to_id=me&project_id=211&status_id=1,2,4&offset=0&limit=20&sort=updated_on`. Flags are purely opt-in.

### Error handling

Wrapped via a single `main()` function around `app()` — no `try/except` clutter inside commands.

| Exception | Exit code | User sees |
|---|---|---|
| `ConfigError` | 2 | `Configuration error: <msg>` |
| `RedmineNotFoundError` | 4 | `Issue #<id> not found.` |
| `RedmineAuthError` | 5 | `Authentication failed. Check REDMINE_API_KEY.` |
| `RedmineNetworkError` | 6 | `Network error: <msg>. Check connection / VPN.` |
| `RedmineAPIError` | 7 | `Redmine API error: <msg>` |
| Anything else | 1 | Generic message + hint to rerun with `--verbose` |

Stack traces are shown only with `--verbose`.

### Logging

`loguru` configured in `_configure_logging`:

- Default level `WARNING` (silent on success).
- `--verbose` raises to `DEBUG`, sink = stderr, format includes timestamp + level + message.
- The API key is never passed into log calls anywhere.

## 8. Testing

Light coverage — unit tests for the API client (mocked HTTP) and formatters. No CLI integration tests for v1 (the CLI surface is just seven thin orchestration functions).

### `tests/test_client.py`

Uses the `responses` library to register fake HTTP responses. Verifies:

- `list_my_issues` builds the correct query string.
- `get_issue` adds `include=attachments`.
- `update_issue` with both args sends `{"issue": {"status_id": ..., "assigned_to_id": ...}}`.
- `update_issue` with only `status_id` sends `{"issue": {"status_id": ...}}` — no `assigned_to_id` key.
- `update_issue` with only `assigned_to_id` sends `{"issue": {"assigned_to_id": ...}}` — no `status_id` key.
- `update_issue` with neither raises `ValueError`.
- `get_current_user_id` calls `/users/current.json` once and caches the result — a second call does not hit the network.
- 404 → `RedmineNotFoundError`; 401/403 → `RedmineAuthError`; 5xx → `RedmineAPIError`; `ConnectionError` → `RedmineNetworkError`.
- The `X-Redmine-API-Key` header is set on every request.

### `tests/test_formatters.py`

- `render_issue_table([])` produces a table-like renderable that says "No issues assigned to you."
- `render_issue_table([sample])` includes the ID, subject, status, and formatted timestamp.
- `render_issue_detail(sample)` includes title, status, author name, and description.
- `format_updated_on` handles a valid ISO string and an unparseable one.
- `Attachment.is_image` is True for `image/png`, `image/jpeg`, `IMAGE/PNG`; False for `application/pdf`, empty string, None.
- `safe_filename("../../etc/passwd", 1234)` returns `1234_passwd`.

### `tests/conftest.py`

Provides reusable fixtures: a `Settings` instance with dummy values, sample API responses (issue list, single issue with attachments, single issue without).

## 9. CI

`.github/workflows/ci.yml`:

- **Triggers:** `push`, `pull_request`.
- **Runner:** `ubuntu-latest`. Python version is taken from `mise.toml` — no matrix in v1 (one canonical version, same as local).
- **Steps:**
  1. `actions/checkout@v4`
  2. `jdx/mise-action@v2` — installs the Python and `uv` versions pinned in `mise.toml`. Caches the mise install dir.
  3. `uv sync --all-extras --dev`
  4. `uv run ruff check .`
  5. `uv run black --check .`
  6. `uv run isort --check-only .`
  7. `uv run pytest -q`

Single workflow file (~30 lines). No release/publish job. CI and local use the exact same Python and `uv` versions because both come from `mise.toml`.

## 10. README

Covers:

- Install: `mise install` to get Python + uv, then `uv tool install .` (global) or `uv sync` + `uv run rmk` (dev).
- Configuration: `.env` setup, the three env vars, where to get an API key.
- Usage: each of the seven commands (`list`, `show`, `take`, `start`, `open`, `resolve`, `reject`) with example output, plus the optional `list` flags.
- Exit codes table.
- Dev workflow: how to run lint/format/tests locally, what CI checks.

## 11. Open questions

None at write time. All ambiguities were resolved during the brainstorming Q&A.
