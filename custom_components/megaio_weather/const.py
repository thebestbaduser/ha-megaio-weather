"""Константы интеграции Megaio Weather."""

from homeassistant.const import Platform

DOMAIN = "megaio_weather"

CONF_BASE_URL = "base_url"
CONF_API_KEY = "api_key"
CONF_LOCATION_SLUG = "location_slug"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_BASE_URL = "https://weather.megaio.ru"
DEFAULT_LOCATION_SLUG = "samara"
DEFAULT_SCAN_INTERVAL_MINUTES = 5

PLATFORMS: list[Platform] = [
    Platform.WEATHER,
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
]

REQUEST_TIMEOUT_SECONDS = 15
