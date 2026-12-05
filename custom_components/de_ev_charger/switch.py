"""Charging start/stop and the charger's own schedule on/off.

Each write makes the charger beep, so a request that matches the last reading
is dropped instead of sent.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import ChargerError
from .coordinator import DeChargerConfigEntry
from .entity import ChargerEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DeChargerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ChargingSessionSwitch(coordinator, "charging_session"),
            ScheduleSwitch(coordinator, "scheduled_charging"),
        ]
    )


class ChargingSessionSwitch(ChargerEntity, SwitchEntity):
    """DP 140. On starts a charge, off stops it."""

    @property
    def is_on(self) -> bool:
        state = self.coordinator.data
        return state.do_charge if state.do_charge is not None else state.charging

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set(False)

    async def _async_set(self, enabled: bool) -> None:
        if self.is_on == enabled:
            return
        try:
            await self.coordinator.client.async_set_charging(enabled)
        except ChargerError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()


class ScheduleSwitch(ChargerEntity, SwitchEntity):
    """DP 151 mode. On: only charge between the start and end times."""

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.schedule.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set(False)

    async def _async_set(self, enabled: bool) -> None:
        current = self.coordinator.data.schedule
        if current.enabled == enabled:
            return
        try:
            await self.coordinator.client.async_set_schedule(replace(current, enabled=enabled))
        except ChargerError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
