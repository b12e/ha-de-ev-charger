"""Charging current setpoint (DP 150)."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfElectricCurrent
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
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
    async_add_entities([CurrentSetpoint(entry.runtime_data, "current_setpoint")])


class CurrentSetpoint(ChargerEntity, NumberEntity):
    _attr_device_class = NumberDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    @property
    def native_value(self) -> float | None:
        value = self.coordinator.data.current_setpoint
        return None if value is None else float(value)

    @property
    def native_min_value(self) -> float:
        return float(min(self.coordinator.data.allowed_currents))

    @property
    def native_max_value(self) -> float:
        return float(max(self.coordinator.data.allowed_currents))

    async def async_set_native_value(self, value: float) -> None:
        amps = round(value)
        allowed = self.coordinator.data.allowed_currents
        if amps not in allowed:
            raise ServiceValidationError(
                f"{amps} A is outside what this charger accepts ({allowed[0]}-{allowed[-1]} A)"
            )
        if amps == self.coordinator.data.current_setpoint:
            return
        try:
            await self.coordinator.client.async_set_current(amps)
        except ChargerError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
