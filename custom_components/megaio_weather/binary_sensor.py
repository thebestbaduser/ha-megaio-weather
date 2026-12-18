"""Бинарные сенсоры осадков, снега и свежести данных для автоматизаций обогрева."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MegaioConfigEntry, build_device_info
from .coordinator import MegaioWeatherCoordinator


@dataclass(frozen=True, kw_only=True)
class MegaioBinarySensorDescription(BinarySensorEntityDescription):
    data_key: str


BINARY_SENSORS: tuple[MegaioBinarySensorDescription, ...] = (
    MegaioBinarySensorDescription(
        key="is_snow",
        translation_key="is_snow",
        data_key="is_snow",
        icon="mdi:weather-snowy",
    ),
    MegaioBinarySensorDescription(
        key="is_precip",
        translation_key="is_precip",
        data_key="is_precip",
        icon="mdi:weather-pouring",
    ),
    MegaioBinarySensorDescription(
        key="is_rain",
        translation_key="is_rain",
        data_key="is_rain",
        icon="mdi:weather-rainy",
    ),
    MegaioBinarySensorDescription(
        key="precip_last_3h",
        translation_key="precip_last_3h",
        data_key="precip_last_3h",
        icon="mdi:history",
    ),
    MegaioBinarySensorDescription(
        key="snow_last_3h",
        translation_key="snow_last_3h",
        data_key="snow_last_3h",
        icon="mdi:snowflake-melt",
    ),
    MegaioBinarySensorDescription(
        key="precip_next_1h",
        translation_key="precip_next_1h",
        data_key="precip_next_1h",
        icon="mdi:weather-partly-rainy",
    ),
    MegaioBinarySensorDescription(
        key="snow_next_1h",
        translation_key="snow_next_1h",
        data_key="snow_next_1h",
        icon="mdi:snowflake-alert",
    ),
    MegaioBinarySensorDescription(
        key="precip_next_3h",
        translation_key="precip_next_3h",
        data_key="precip_next_3h",
        icon="mdi:weather-partly-rainy",
    ),
    MegaioBinarySensorDescription(
        key="snow_next_3h",
        translation_key="snow_next_3h",
        data_key="snow_next_3h",
        icon="mdi:snowflake-alert",
    ),
    MegaioBinarySensorDescription(
        key="precip_next_6h",
        translation_key="precip_next_6h",
        data_key="precip_next_6h",
        icon="mdi:weather-partly-rainy",
    ),
    MegaioBinarySensorDescription(
        key="snow_next_6h",
        translation_key="snow_next_6h",
        data_key="snow_next_6h",
        icon="mdi:snowflake-alert",
    ),
    MegaioBinarySensorDescription(
        key="is_stale",
        translation_key="is_stale",
        data_key="is_stale",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MegaioConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        MegaioWeatherBinarySensor(entry, coordinator, desc)
        for desc in BINARY_SENSORS
    )


class MegaioWeatherBinarySensor(
    CoordinatorEntity[MegaioWeatherCoordinator], BinarySensorEntity
):
    """Бинарный датчик погодного флага."""

    entity_description: MegaioBinarySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        entry: MegaioConfigEntry,
        coordinator: MegaioWeatherCoordinator,
        description: MegaioBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = build_device_info(entry, coordinator)

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if not data:
            return None
        val = data.get(self.entity_description.data_key)
        return None if val is None else bool(val)
