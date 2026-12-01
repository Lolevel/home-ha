"""Small client for the to-do API of the home app."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import aiohttp


class HomeAppError(Exception):
    """The app could not be reached or answered with an error."""


class HomeAppAuthError(HomeAppError):
    """The token is wrong, revoked or lacks a scope."""


class HomeAppApi:
    """Talks to https://<app>/api/v1 with a bearer token."""

    def __init__(
        self, session: aiohttp.ClientSession, url: str, token: str, timeout: float = 15
    ) -> None:
        self._session = session
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._base = url.rstrip("/") + "/api/v1"
        self._headers = {"Authorization": f"Bearer {token}"}

    async def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        try:
            async with self._session.request(
                method,
                self._base + path,
                headers=self._headers,
                json=payload,
                timeout=self._timeout,
            ) as response:
                if response.status in (401, 403):
                    raise HomeAppAuthError(await response.text())
                if response.status >= 400:
                    raise HomeAppError(f"{method} {path}: {response.status} {await response.text()}")
                if response.content_type == "application/json":
                    return await response.json()
                return None
        # A timeout is not a ClientError in aiohttp; without catching it the setup dialog hangs.
        except (aiohttp.ClientError, TimeoutError) as err:
            # str(TimeoutError()) is empty, so always name the error type.
            raise HomeAppError(f"{method} {path}: {type(err).__name__} {err}".rstrip()) from err

    async def me(self) -> dict[str, Any]:
        return await self._request("GET", "/me")

    async def lists(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "/ha/todo"))["lists"]

    async def items(self, list_id: str) -> list[dict[str, Any]]:
        return (await self._request("GET", f"/ha/todo/{quote(list_id, safe='')}"))["items"]

    async def create(self, list_id: str, item: dict[str, Any]) -> None:
        await self._request("POST", f"/ha/todo/{quote(list_id, safe='')}", item)

    async def update(self, list_id: str, uid: str, item: dict[str, Any]) -> None:
        await self._request("PATCH", f"/ha/todo/{quote(list_id, safe='')}/{quote(uid, safe='')}", item)

    async def triggers(self) -> list[dict[str, Any]]:
        return (await self._request("GET", "/triggers"))["triggers"]

    async def run_trigger(self, slug: str) -> dict[str, Any]:
        return await self._request("POST", f"/triggers/{quote(slug, safe='')}")

    async def delete(self, list_id: str, uid: str) -> None:
        await self._request("DELETE", f"/ha/todo/{quote(list_id, safe='')}/{quote(uid, safe='')}")
