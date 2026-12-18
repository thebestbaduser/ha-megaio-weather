"""Числовые сенсоры погоды для автоматизаций и графиков."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    PERCENTAGE,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import MegaioConfigEntry, build_device_info
from .coordinator import MegaioWeatherCoordinator


@dataclass(frozen=True, kw_only=True)
class MegaioSensorDescription(SensorEntityDescription):
    data_key: str


SENSORS: tuple[MegaioSensorDescription, ...] = (
    MegaioSensorDescription(
        key="temp_c",
        translation_key="temp_c",
        data_key="temp_c",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    MegaioSensorDescription(
        key="humidity",
        translation_key="humidity",
        data_key="humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
    ),
    MegaioSensorDescription(
        key="wind_ms",
        translation_key="wind_ms",
        data_key="wind_ms",
        device_class=SensorDeviceClass.WIND_SPEED,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
    ),
    MegaioSensorDescription(
        key="pressure_hpa",
        translation_key="pressure_hpa",
        data_key="pressure_hpa",
        device_class=SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPressure.HPA,
    ),
    MegaioSensorDescription(
        key="dew_point_c",
        translation_key="dew_point_c",
        data_key="dew_point_c",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    MegaioSensorDescription(
        key="precip_mm_h",
        translation_key="precip_mm_h",
        data_key="precip_mm_h",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=f"{UnitOfPrecipitationDepth.MILLIMETERS}/h",
        icon="mdi:weather-rainy",
    ),
    MegaioSensorDescription(
        key="minutes_since_precip",
        translation_key="minutes_since_precip",
        data_key="minutes_since_precip",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        icon="mdi:timer-outline",
    ),
    MegaioSensorDescription(
        key="snow_confidence",
        translation_key="snow_confidence",
        data_key="snow_confidence",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:percent-outline",
    ),
    MegaioSensorDescription(
        key="snow_next_3h_confidence",
        translation_key="snow_next_3h_confidence",
        data_key="snow_next_3h_confidence",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:percent-outline",
    ),
    MegaioSensorDescription(
        key="snow_next_6h_confidence",
        translation_key="snow_next_6h_confidence",
        data_key="snow_next_6h_confidence",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        icon="mdi:percent-outline",
    ),
    MegaioSensorDescription(
        key="sources_ok",
        translation_key="sources_ok",
        data_key="sources_ok",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:server-network",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MegaioConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        MegaioWeatherSensor(entry, coordinator, desc) for desc in SENSORS
    )


class MegaioWeatherSensor(CoordinatorEntity[MegaioWeatherCoordinator], SensorEntity):
    """Числовой датчик погодного агрегатора."""

    entity_description: MegaioSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        entry: MegaioConfigEntry,
        coordinator: MegaioWeatherCoordinator,
        description: MegaioSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = build_device_info(entry, coordinator)

    @property
    def native_value(self) -> float | int | None:
        data = self.coordinator.data
        if not data:
            return None
        return data.get(self.entity_description.data_key)
