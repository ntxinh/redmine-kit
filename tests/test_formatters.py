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
        IssueSummary(
            id=1234, subject="Login broken", status="Open", updated_on="2026-05-04T13:22:01Z"
        ),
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
        id=1,
        subject="x",
        description="",
        status="Open",
        author=Author(id=1, name="A"),
        attachments=[],
    )
    out = _render_to_string(render_issue_detail(issue))
    assert "—" in out  # empty description rendered as dash
