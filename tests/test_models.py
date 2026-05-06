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
        "id": 1,
        "subject": "x",
        "status": {"id": 1, "name": "Open"},
        "author": {"id": 1, "name": "A"},
    }
    i = Issue.from_api(payload)
    assert i.description == ""


@pytest.mark.parametrize(
    "ct,expected",
    [
        ("image/png", True),
        ("image/jpeg", True),
        ("IMAGE/PNG", True),
        ("image/svg+xml", True),
        ("application/pdf", False),
        ("text/plain", False),
        ("", False),
    ],
)
def test_attachment_is_image(ct, expected):
    a = Attachment(id=1, filename="x", content_type=ct, content_url="http://x")
    assert a.is_image is expected


def test_attachment_is_image_with_none_content_type():
    # Defensive: if API ever omits content_type, we don't crash
    a = Attachment(id=1, filename="x", content_type=None, content_url="http://x")  # type: ignore[arg-type]
    assert a.is_image is False
