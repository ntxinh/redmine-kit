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
