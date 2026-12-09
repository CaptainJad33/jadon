"""Config flow for Jadon."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_URL

from .const import CONF_TOKEN, DOMAIN
from .coordinator import InvalidAuth, JadonApiClient

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL, default="https://jadon.fr/api/homeassistant.php"): str,
        vol.Required(CONF_TOKEN): str,
    }
)


class JadonConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Jadon."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            token = user_input[CONF_TOKEN].strip()
            await self.async_set_unique_id(url.lower())
            self._abort_if_unique_id_configured()
            try:
                client = JadonApiClient(self.hass, url, token)
                await client.async_get_data()
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title="Jadon",
                    data={CONF_URL: url, CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )
