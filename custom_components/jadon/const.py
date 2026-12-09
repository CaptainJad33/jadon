"""Constants for the Jadon integration."""

from datetime import timedelta

DOMAIN = "jadon"
DEFAULT_HOST = "13771.myd.infomaniak.com"
DEFAULT_PORT = 3306
DEFAULT_DATABASE = "13771_jad"
DEFAULT_SCAN_INTERVAL = timedelta(seconds=30)
PRESENCE_WINDOW_MINUTES = 5

CONF_DATABASE = "database"
CONF_SSL = "ssl"
