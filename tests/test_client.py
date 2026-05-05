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
