"""Штатная сущность погоды (WeatherEntity) для Home Assistant."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.weather import (
    Forecast,
    SingleCoordinatorWeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import MegaioConfigEntry, build_device_info
from .coordinator import MegaioWeatherCoordinator

VALID_HA_CONDITIONS = {
    "clear-night",
    "cloudy",
    "exceptional",
    "fog",
    "hail",
    "lightning",
    "lightning-rainy",
    "partlycloudy",
    "pouring",
    "rainy",
    "snowy",
    "snowy-rainy",
    "sunny",
    "windy",
    "windy-variant",
}


def map_condition(raw: str | None, *, is_night: bool = False) -> str | None:
    if not raw:
        return None
    code = raw.strip().lower()
    if code == "clear":
        return "clear-night" if is_night else "sunny"
    if code in VALID_HA_CONDITIONS:
        return code
    return "cloudy"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MegaioConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([MegaioWeatherEntity(entry, coordinator)])


class MegaioWeatherEntity(SingleCoordinatorWeatherEntity[MegaioWeatherCoordinator]):
    """Погодная сущность с текущей сводкой и 24ч почасовым прогнозом."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_supported_features = WeatherEntityFeature.FORECAST_HOURLY

    def __init__(
        self,
        entry: MegaioConfigEntry,
        coordinator: MegaioWeatherCoordinator,
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_weather"
        self._attr_device_info = build_device_info(entry, coordinator)
        self._attr_attribution = f"Данные: {coordinator.base_url}"

    @property
    def _data(self) -> dict[str, Any]:
        return self.coordinator.data or {}

    @property
    def condition(self) -> str | None:
        raw = self._data.get("condition")
        is_night = self.hass.states.is_state("sun.sun", "below_horizon")
        return map_condition(raw, is_night=is_night)

    @property
    def native_temperature(self) -> float | None:
        return self._data.get("temp_c")

    @property
    def native_dew_point(self) -> float | None:
        return self._data.get("dew_point_c")

    @property
    def humidity(self) -> float | None:
        return self._data.get("humidity")

    @property
    def native_pressure(self) -> float | None:
        return self._data.get("pressure_hpa")

    @property
    def native_wind_speed(self) -> float | None:
        return self._data.get("wind_ms")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self._data
        return {
            "location_slug": d.get("location"),
            "is_precip": d.get("is_precip"),
            "is_snow": d.get("is_snow"),
            "is_rain": d.get("is_rain"),
            "precip_type": d.get("precip_type"),
            "precip_mm_h": d.get("precip_mm_h"),
            "precip_last_3h": d.get("precip_last_3h"),
            "snow_last_3h": d.get("snow_last_3h"),
            "precip_next_1h": d.get("precip_next_1h"),
            "snow_next_1h": d.get("snow_next_1h"),
            "precip_next_3h": d.get("precip_next_3h"),
            "snow_next_3h": d.get("snow_next_3h"),
            "precip_next_6h": d.get("precip_next_6h"),
            "snow_next_6h": d.get("snow_next_6h"),
            "snow_confidence": d.get("snow_confidence"),
            "snow_next_3h_confidence": d.get("snow_next_3h_confidence"),
            "snow_next_6h_confidence": d.get("snow_next_6h_confidence"),
            "minutes_since_precip": d.get("minutes_since_precip"),
            "is_stale": d.get("is_stale"),
            "manual_override": d.get("manual_override"),
            "sources_ok": d.get("sources_ok"),
            "sources_total": d.get("sources_total"),
            "sources": d.get("sources"),
            "updated_at": d.get("updated_at"),
        }

    @callback
    def _async_forecast_hourly(self) -> list[Forecast] | None:
        raw_slots = self._data.get("forecast_hourly")
        if not isinstance(raw_slots, list) or not raw_slots:
            return None

        forecasts: list[Forecast] = []
        for slot in raw_slots:
            raw_dt = slot.get("datetime")
            if not raw_dt:
                continue
            dt_obj: datetime | None = dt_util.parse_datetime(raw_dt)
            is_night = False
            if dt_obj is not None:
                local_hour = dt_util.as_local(dt_obj).hour
                is_night = local_hour < 6 or local_hour >= 20

            item: Forecast = {
                "datetime": raw_dt,
                "condition": map_condition(slot.get("condition"), is_night=is_night),
                "native_temperature": slot.get("temperature"),
                "native_precipitation": slot.get("precipitation"),
                "native_wind_speed": slot.get("wind_speed"),
                "humidity": slot.get("humidity"),
            }
            forecasts.append(item)

        return forecasts or None
