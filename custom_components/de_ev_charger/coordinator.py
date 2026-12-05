"""Polls the charger. Read-only: nothing here ever writes to it."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import ChargerClient, ChargerError
from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_S,
    DOMAIN,
    FAILED_POLLS_BEFORE_UNAVAILABLE,
)
from .decode import ChargerState

LOGGER = logging.getLogger(__name__)

type DeChargerConfigEntry = ConfigEntry[ChargerCoordinator]


class ChargerCoordinator(DataUpdateCoordinator[ChargerState]):
    config_entry: DeChargerConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: DeChargerConfigEntry, client: ChargerClient
    ) -> None:
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_S)
            ),
        )
        self.client = client
        self._failed_polls = 0

    async def _async_update_data(self) -> ChargerState:
        try:
            state = await self.client.async_read()
        except ChargerError as err:
            self._failed_polls += 1
            if self.data is not None and self._failed_polls < FAILED_POLLS_BEFORE_UNAVAILABLE:
                LOGGER.debug(
                    "Poll %s failed (%s); keeping the last reading", self._failed_polls, err
                )
                return self.data
            raise UpdateFailed(str(err)) from err
        self._failed_polls = 0
        return state
