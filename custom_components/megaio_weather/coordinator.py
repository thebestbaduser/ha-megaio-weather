"""Координатор опроса погодного сервера weather.megaio.ru."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, REQUEST_TIMEOUT_SECONDS

_LOGGER = logging.getLogger(__name__)


class MegaioAuthError(Exception):
    """Ошибка авторизации (неверный API-ключ или нет доступа к точке)."""


class MegaioNotFoundError(Exception):
    """Указанная геоточка не найдена на сервере."""


class MegaioConnectionError(Exception):
    """Сетевая ошибка при обращении к серверу."""


def normalize_base_url(base_url: str) -> str:
    return base_url.strip().rstrip("/")


async def async_fetch_weather(
    hass: HomeAssistant,
    *,
    base_url: str,
    api_key: str,
    location_slug: str,
) -> dict[str, Any]:
    """Запрашивает текущую сводку и 24ч прогноз с сервера Megaio Weather."""
    session = async_get_clientsession(hass)
    url = f"{normalize_base_url(base_url)}/api/v1/weather/{location_slug.strip()}"
    headers = {"X-API-Key": api_key.strip()}
    params = {"forecast": "1"}

    try:
        async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
            async with session.get(url, headers=headers, params=params) as resp:
                if resp.status in (401, 403):
                    raise MegaioAuthError(f"HTTP {resp.status}")
                if resp.status == 404:
                    raise MegaioNotFoundError(f"Location '{location_slug}' not found")
                if resp.status >= 400:
                    raise MegaioConnectionError(f"HTTP {resp.status}")
                data = await resp.json()
    except (MegaioAuthError, MegaioNotFoundError, MegaioConnectionError):
        raise
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise MegaioConnectionError(str(err)) from err

    if not isinstance(data, dict) or "location" not in data:
        raise MegaioConnectionError("Некорректный JSON-ответ сервера")
    return data


class MegaioWeatherCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Периодически забирает погоду по выбранной геоточке."""

    def __init__(
        self,
        hass: HomeAssistant,
        *,
        base_url: str,
        api_key: str,
        location_slug: str,
        scan_interval_minutes: int,
    ) -> None:
        self.base_url = normalize_base_url(base_url)
        self.api_key = api_key.strip()
        self.location_slug = location_slug.strip()

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.location_slug}",
            update_interval=timedelta(minutes=max(1, int(scan_interval_minutes))),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await async_fetch_weather(
                self.hass,
                base_url=self.base_url,
                api_key=self.api_key,
                location_slug=self.location_slug,
            )
        except MegaioAuthError as err:
            raise ConfigEntryAuthFailed(
                "Неверный API-ключ или нет доступа к выбранной точке"
            ) from err
        except MegaioNotFoundError as err:
            raise UpdateFailed(
                f"Геоточка '{self.location_slug}' не найдена на сервере"
            ) from err
        except MegaioConnectionError as err:
            raise UpdateFailed(f"Ошибка связи с {self.base_url}: {err}") from err
