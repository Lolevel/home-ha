"""Set up the home integration from the UI: app URL and an API token."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HomeAppApi, HomeAppAuthError, HomeAppError
from .const import CONF_TOKEN, CONF_URL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class HomeAppConfigFlow(ConfigFlow, domain=DOMAIN):
    """Asks for URL and token and checks them against the app."""

    VERSION = 1

    async def _check(self, url: str, token: str) -> tuple[dict[str, Any] | None, str | None]:
        # Short timeout: the dialog should answer "cannot reach" before any proxy in front of HA gives up.
        api = HomeAppApi(async_get_clientsession(self.hass), url, token, timeout=8)
        try:
            me = await api.me()
        except HomeAppAuthError:
            return None, "invalid_auth"
        except HomeAppError as err:
            # Shows up in Settings -> System -> Logs, so the real reason is visible.
            _LOGGER.warning("Could not reach the home app at %s: %s", url, err)
            return None, "cannot_connect"
        if "ha:read" not in me["permissions"] and "*" not in me["permissions"]:
            return None, "missing_scope"
        return me, None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            if not url.startswith(("http://", "https://")):
                url = f"https://{url}"
            me, error = await self._check(url, user_input[CONF_TOKEN])
            if me:
                await self.async_set_unique_id(f"{url}|{me['user']['username']}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"home ({me['user']['displayName']})",
                    data={CONF_URL: url, CONF_TOKEN: user_input[CONF_TOKEN]},
                )
            errors["base"] = error or "unknown"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL): str,
                    vol.Required(CONF_TOKEN): str,
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            me, error = await self._check(entry.data[CONF_URL], user_input[CONF_TOKEN])
            if me:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_TOKEN: user_input[CONF_TOKEN]}
                )
            errors["base"] = error or "unknown"

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): str}),
            errors=errors,
        )
