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
