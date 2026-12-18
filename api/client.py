"""ReqRes HTTP client.

One client is shared by all tests in a pytest session to keep TCP connections
warm and to make the optional `x-api-key` configuration explicit in one place.
"""
from __future__ import annotations

import os

import httpx

DEFAULT_BASE_URL = "https://reqres.in/api"
DEFAULT_TIMEOUT = 20.0


class ReqResClient:
    """Small wrapper around httpx.Client with ReqRes-specific defaults."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float | None = None,
    ) -> None:
        base_url = (
            base_url
            or os.getenv("REQRES_BASE_URL")
            or DEFAULT_BASE_URL
        ).rstrip("/")
        if timeout is None:
            timeout = float(os.getenv("REQRES_TIMEOUT", str(DEFAULT_TIMEOUT)))
        if api_key is None:
            api_key = os.getenv("REQRES_API_KEY", "").strip()

        headers = {
            "Accept": "application/json",
            "User-Agent": "reqres-api-tests/1.0",
        }
        if api_key:
            # ReqRes 2025+ uses x-api-key for API-level requests.  The shared
            # demo accepts requests without a key, but a free key raises the
            # request quota and avoids interference between users.
            headers["x-api-key"] = api_key

        self.base_url = base_url
        self._client = httpx.Client(
            base_url=base_url,
            headers=headers,
            timeout=timeout,
        )

    @classmethod
    def from_env(cls) -> "ReqResClient":
        return cls()

    def request(self, method: str, path: str, **kwargs) -> httpx.Response:
        return self._client.request(method, path, **kwargs)

    def get(self, path: str, **kwargs) -> httpx.Response:
        return self._client.get(path, **kwargs)

    def post(self, path: str, **kwargs) -> httpx.Response:
        return self._client.post(path, **kwargs)

    def put(self, path: str, **kwargs) -> httpx.Response:
        return self._client.put(path, **kwargs)

    def patch(self, path: str, **kwargs) -> httpx.Response:
        return self._client.patch(path, **kwargs)

    def delete(self, path: str, **kwargs) -> httpx.Response:
        return self._client.delete(path, **kwargs)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "ReqResClient":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()
