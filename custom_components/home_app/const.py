"""Constants for the home integration."""

from datetime import timedelta

DOMAIN = "home_app"

CONF_URL = "url"
CONF_TOKEN = "token"

# Changes made in the app show up in Home Assistant after at most this long.
SCAN_INTERVAL = timedelta(seconds=30)

# Fired after a trigger button ran in the app, with the app's answer as `message`.
EVENT_TRIGGER_RAN = f"{DOMAIN}_trigger_ran"
