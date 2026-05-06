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
    basename = Path(original).name if original else ""
    if not basename:
        return f"{issue_id}_attachment"
    return f"{issue_id}_{basename}"


def download_and_open(client: RedmineClient, issue_id: int, attachments: list[Attachment]) -> None:
    images_dir = Path.cwd() / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    for attachment in attachments:
        name = safe_filename(issue_id, attachment.filename)
        if name == f"{issue_id}_attachment":
            # disambiguate when filename is missing/empty
            name = f"{issue_id}_attachment_{attachment.id}"
        dest = images_dir / name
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
                dest.name,
                e,
                dest,
            )


def _open_with_default_viewer(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
        return
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    result = subprocess.run([opener, str(path)], check=False)
    if result.returncode != 0:
        raise RuntimeError(f"{opener} exited with code {result.returncode}")
