from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from redmine_kit.images import IMAGES_DIR, download_and_open, safe_filename
from redmine_kit.models import Attachment


@pytest.mark.parametrize(
    "original,issue_id,expected",
    [
        ("screenshot.png", 1234, "1234_screenshot.png"),
        ("../../etc/passwd", 1234, "1234_passwd"),
        ("/abs/path/image.jpg", 1234, "1234_image.jpg"),
        ("nested/dir/file.png", 99, "99_file.png"),
    ],
)
def test_safe_filename_strips_path_components(original, issue_id, expected):
    assert safe_filename(issue_id, original) == expected


def test_safe_filename_empty_original_falls_back():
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
        Attachment(id=1, filename="a.png", content_type="image/png", content_url="http://x/a.png"),
    ]
    download_and_open(client, issue_id=42, attachments=attachments)
    assert (tmp_path / "images").exists()
    client.download_attachment.assert_called_once()
    assert open_calls == [tmp_path / "images" / "42_a.png"]


def test_download_and_open_uses_safe_filename(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client = MagicMock()
    monkeypatch.setattr(
        "redmine_kit.images._open_with_default_viewer",
        lambda p: None,
    )
    attachments = [
        Attachment(
            id=1, filename="../../evil.png", content_type="image/png", content_url="http://x"
        ),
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
        Attachment(
            id=1, filename="bad.png", content_type="image/png", content_url="http://x/bad.png"
        ),
        Attachment(
            id=2, filename="good.png", content_type="image/png", content_url="http://x/good.png"
        ),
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
        "redmine_kit.images._open_with_default_viewer",
        viewer_raises,
    )
    attachments = [
        Attachment(id=1, filename="a.png", content_type="image/png", content_url="http://x"),
    ]
    # Should not raise:
    download_and_open(client, issue_id=42, attachments=attachments)


def test_images_dir_default():
    assert IMAGES_DIR == Path("./images")
