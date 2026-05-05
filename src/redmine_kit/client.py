from __future__ import annotations

import os
from pathlib import Path

import requests
from loguru import logger

from redmine_kit.config import Settings


class RedmineError(Exception):
    """Base for all Redmine client errors."""


class RedmineNotFoundError(RedmineError):
    """HTTP 404 from Redmine."""


class RedmineAuthError(RedmineError):
    """HTTP 401 or 403 from Redmine."""


class RedmineNetworkError(RedmineError):
    """Network-level failure (connection refused, DNS, timeout)."""


class RedmineAPIError(RedmineError):
    """Other HTTP errors (5xx) or malformed responses."""
