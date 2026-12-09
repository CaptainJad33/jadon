"""Config flow for Jadon MariaDB."""

from __future__ import annotations

from typing import Any

import pymysql
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME

from .const import (
    CONF_DATABASE,
    CONF_SSL,
    DEFAULT_DATABASE,
    DEFAULT_HOST,
    DEFAULT_PORT,
    DOMAIN,
)


def _test_connection(data: dict[str, Any]) -> None:
    """Check the connection and the tables used by Jadon."""
    connection_options: dict[str, Any] = {
        "host": data[CONF_HOST],
        "port": int(data[CONF_PORT]),
        "user": data[CONF_USERNAME],
        "password": data[CONF_PASSWORD],
        "database": data[CONF_DATABASE],
        "charset": "utf8mb4",
        "connect_timeout": 8,
        "read_timeout": 8,
        "write_timeout": 8,
        "autocommit": True,
    }
    if data.get(CONF_SSL, False):
        connection_options["ssl_verify_cert"] = True
        connection_options["ssl_verify_identity"] = True

    connection = pymysql.connect(**connection_options)
    try:
        with connection.cursor() as cursor:
            # Check every table used by the integration without changing anything.
            checks = (
                "SELECT COUNT(*) FROM users",
                "SELECT COUNT(*) FROM games",
                "SELECT COUNT(*) FROM game_scores",
                "SELECT COUNT(*) FROM game_best_scores",
                "SELECT COUNT(*) FROM user_presence",
                "SELECT COUNT(*) FROM user_stats",
                "SELECT COUNT(*) FROM user_achievements",
                "SELECT COUNT(*) FROM achievements",
            )
            for query in checks:
                cursor.execute(query)
                cursor.fetchone()
    finally:
        connection.close()


class JadonConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Jadon."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Ask for the read-only MariaDB connection details."""
        errors: dict[str, str] = {}

        if user_input is not None:
            unique_id = f"{user_input[CONF_HOST]}:{user_input[CONF_PORT]}/{user_input[CONF_DATABASE]}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            try:
                await self.hass.async_add_executor_job(_test_connection, user_input)
            except pymysql.err.OperationalError as err:
                code = err.args[0] if err.args else None
                if code == 1045:
                    errors["base"] = "invalid_auth"
                elif code == 1049:
                    errors["base"] = "invalid_database"
                elif code in (1142, 1143, 1044):
                    errors["base"] = "insufficient_privileges"
                else:
                    errors["base"] = "cannot_connect"
            except (pymysql.MySQLError, OSError):
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title="Jadon",
                    data=user_input,
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=DEFAULT_HOST): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
                    int, vol.Range(min=1, max=65535)
                ),
                vol.Required(CONF_DATABASE, default=DEFAULT_DATABASE): str,
                vol.Required(CONF_USERNAME): str,
                vol.Required(CONF_PASSWORD): str,
                vol.Optional(CONF_SSL, default=False): bool,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )
