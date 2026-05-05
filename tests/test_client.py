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
