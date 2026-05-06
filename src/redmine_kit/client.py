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


class RedmineClient:
    def __init__(self, settings: Settings, timeout: float = 10.0) -> None:
        self._settings = settings
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Content-Type": "application/json",
                "X-Redmine-API-Key": settings.api_key,
            }
        )
        self._cached_user_id: int | None = None

    def list_my_issues(
        self,
        *,
        limit: int = 20,
        offset: int = 0,
        status_ids: str = "1,2,4",
    ) -> list[dict]:
        params = {
            "assigned_to_id": "me",
            "project_id": self._settings.project_id,
            "status_id": status_ids,
            "offset": offset,
            "limit": limit,
            "sort": "updated_on:desc",
        }
        data = self._get("/issues.json", params=params)
        return data.get("issues", [])

    def download_attachment(self, url: str, dest: Path) -> None:
        logger.debug("GET attachment {} -> {}", url, dest)
        try:
            response = self._session.get(url, timeout=self._timeout, stream=True)
        except requests.RequestException as e:
            raise RedmineNetworkError(str(e)) from e
        self._raise_for_status(response)

        tmp_path = Path(str(dest) + ".tmp")
        try:
            with open(tmp_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            os.replace(tmp_path, dest)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    def get_current_user_id(self) -> int:
        if self._cached_user_id is None:
            data = self._get("/users/current.json")
            self._cached_user_id = int(data["user"]["id"])
        return self._cached_user_id

    def update_issue(
        self,
        issue_id: int,
        *,
        status_id: int | None = None,
        assigned_to_id: int | None = None,
    ) -> None:
        payload: dict = {}
        if status_id is not None:
            payload["status_id"] = status_id
        if assigned_to_id is not None:
            payload["assigned_to_id"] = assigned_to_id
        if not payload:
            raise ValueError("update_issue requires at least one field to change")
        self._put(f"/issues/{issue_id}.json", json={"issue": payload})

    def get_issue(self, issue_id: int) -> dict:
        data = self._get(f"/issues/{issue_id}.json", params={"include": "attachments"})
        return data["issue"]

    def _url(self, path: str) -> str:
        return f"{self._settings.base_url}{path}"

    def _get(self, path: str, *, params: dict | None = None) -> dict:
        url = self._url(path)
        logger.debug("GET {} params={}", path, params)
        try:
            response = self._session.get(url, params=params, timeout=self._timeout)
        except requests.RequestException as e:
            raise RedmineNetworkError(str(e)) from e
        self._raise_for_status(response)
        try:
            return response.json()
        except ValueError as e:
            raise RedmineAPIError(f"Malformed JSON response from {path}") from e

    def _put(self, path: str, *, json: dict) -> None:
        url = self._url(path)
        logger.debug("PUT {} body_keys={}", path, list(json.get("issue", {}).keys()))
        try:
            response = self._session.put(url, json=json, timeout=self._timeout)
        except requests.RequestException as e:
            raise RedmineNetworkError(str(e)) from e
        self._raise_for_status(response)

    @staticmethod
    def _raise_for_status(response: requests.Response) -> None:
        status = response.status_code
        if 200 <= status < 300:
            return
        if status == 404:
            raise RedmineNotFoundError(f"Not found: {response.request.url}")
        if status in (401, 403):
            raise RedmineAuthError(f"Authentication failed (HTTP {status})")
        raise RedmineAPIError(f"Redmine API error: HTTP {status}")
