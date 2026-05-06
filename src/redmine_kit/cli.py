from __future__ import annotations

import sys

import typer
from loguru import logger
from rich.console import Console

from redmine_kit import __version__
from redmine_kit.client import (
    RedmineAPIError,
    RedmineAuthError,
    RedmineNetworkError,
    RedmineNotFoundError,
)
from redmine_kit.client import RedmineClient
from redmine_kit.config import ConfigError, load_settings
from redmine_kit.formatters import render_issue_detail, render_issue_table
from redmine_kit.images import download_and_open
from redmine_kit.models import Issue, IssueSummary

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
