"""Интеграция Megaio Weather для Home Assistant."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_LOCATION_SLUG,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import MegaioWeatherCoordinator

type MegaioConfigEntry = ConfigEntry[MegaioWeatherCoordinator]


def build_device_info(
    entry: MegaioConfigEntry, coordinator: MegaioWeatherCoordinator
) -> DeviceInfo:
    """Единое устройство для всех сущностей выбранной геоточки."""
    location_name = (coordinator.data or {}).get("name") or coordinator.location_slug
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=f"Megaio Погода — {location_name}",
        manufacturer="weather.megaio.ru",
        model=f"Точка: {coordinator.location_slug}",
        configuration_url=f"{coordinator.base_url}/admin/",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(hass: HomeAssistant, entry: MegaioConfigEntry) -> bool:
    """Настройка интеграции из ConfigEntry."""
    scan_interval = entry.options.get(
        CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES
    )
    coordinator = MegaioWeatherCoordinator(
        hass,
        base_url=entry.data[CONF_BASE_URL],
        api_key=entry.data[CONF_API_KEY],
        location_slug=entry.data[CONF_LOCATION_SLUG],
        scan_interval_minutes=scan_interval,
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MegaioConfigEntry) -> bool:
    """Выгрузка интеграции."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_entry(hass: HomeAssistant, entry: MegaioConfigEntry) -> None:
    """Перезагрузка при изменении настроек (интервала опроса)."""
    await hass.config_entries.async_reload(entry.entry_id)
