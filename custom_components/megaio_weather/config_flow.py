"""Настройка интеграции Megaio Weather через UI (Config Flow и Options Flow)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback

from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_LOCATION_SLUG,
    CONF_SCAN_INTERVAL,
    DEFAULT_BASE_URL,
    DEFAULT_LOCATION_SLUG,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
)
from .coordinator import (
    MegaioAuthError,
    MegaioConnectionError,
    MegaioNotFoundError,
    async_fetch_weather,
    normalize_base_url,
)


class MegaioWeatherConfigFlow(ConfigFlow, domain=DOMAIN):
    """Пошаговая настройка подключения к weather.megaio.ru."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            base_url = normalize_base_url(user_input[CONF_BASE_URL])
            api_key = user_input[CONF_API_KEY].strip()
            slug = user_input[CONF_LOCATION_SLUG].strip()
            scan_interval = int(user_input[CONF_SCAN_INTERVAL])

            try:
                data = await async_fetch_weather(
                    self.hass,
                    base_url=base_url,
                    api_key=api_key,
                    location_slug=slug,
                )
            except MegaioAuthError:
                errors["base"] = "invalid_auth"
            except MegaioNotFoundError:
                errors[CONF_LOCATION_SLUG] = "location_not_found"
            except MegaioConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(f"{base_url}::{slug}")
                self._abort_if_unique_id_configured()

                location_name = data.get("name") or slug
                return self.async_create_entry(
                    title=f"Megaio Погода — {location_name}",
                    data={
                        CONF_BASE_URL: base_url,
                        CONF_API_KEY: api_key,
                        CONF_LOCATION_SLUG: slug,
                    },
                    options={
                        CONF_SCAN_INTERVAL: scan_interval,
                    },
                )

        defaults = user_input or {}
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_BASE_URL,
                    default=defaults.get(CONF_BASE_URL, DEFAULT_BASE_URL),
                ): str,
                vol.Required(
                    CONF_API_KEY,
                    default=defaults.get(CONF_API_KEY, ""),
                ): str,
                vol.Required(
                    CONF_LOCATION_SLUG,
                    default=defaults.get(CONF_LOCATION_SLUG, DEFAULT_LOCATION_SLUG),
                ): str,
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=defaults.get(
                        CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=1, max=60)),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MegaioWeatherOptionsFlow()


class MegaioWeatherOptionsFlow(OptionsFlow):
    """Изменение интервала опроса без пересоздания интеграции."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])},
            )

        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=60)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
