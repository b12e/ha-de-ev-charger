"""Start and end time of the charger's own schedule (DP 151)."""

from __future__ import annotations

from dataclasses import replace
from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .client import ChargerError
from .coordinator import ChargerCoordinator, DeChargerConfigEntry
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
            ScheduleTime(coordinator, "schedule_start_time", field="start"),
            ScheduleTime(coordinator, "schedule_end_time", field="end"),
        ]
    )


class ScheduleTime(ChargerEntity, TimeEntity):
    def __init__(self, coordinator: ChargerCoordinator, key: str, *, field: str) -> None:
        super().__init__(coordinator, key)
        self._field = field

    @property
    def native_value(self) -> time | None:
        raw: str = getattr(self.coordinator.data.schedule, self._field)
        try:
            hours, minutes = (int(part) for part in raw.split(":", 1))
            return time(hours, minutes)
        except ValueError:
            return None

    async def async_set_value(self, value: time) -> None:
        current = self.coordinator.data.schedule
        new_value = f"{value.hour:02d}:{value.minute:02d}"
        if getattr(current, self._field) == new_value:
            return
        try:
            await self.coordinator.client.async_set_schedule(
                replace(current, **{self._field: new_value})
            )
        except ChargerError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
