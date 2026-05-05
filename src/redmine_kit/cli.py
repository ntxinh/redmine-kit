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
