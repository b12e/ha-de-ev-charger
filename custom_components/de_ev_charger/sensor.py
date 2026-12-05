"""Read-only charger readings."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATUS_OPTIONS
from .coordinator import ChargerCoordinator, DeChargerConfigEntry
from .decode import ChargerState
from .entity import ChargerEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ChargerSensorDescription(SensorEntityDescription):
    value: Callable[[ChargerState], str | int | float | None]


SENSORS: tuple[ChargerSensorDescription, ...] = (
    ChargerSensorDescription(
        key="status",
        device_class=SensorDeviceClass.ENUM,
        options=list(STATUS_OPTIONS),
        value=lambda s: s.status,
    ),
    ChargerSensorDescription(
        key="power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.KILO_WATT,
        suggested_display_precision=2,
        value=lambda s: s.power,
    ),
    ChargerSensorDescription(
        key="current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=1,
        value=lambda s: s.current,
    ),
    ChargerSensorDescription(
        key="voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=0,
        value=lambda s: s.voltage,
    ),
    ChargerSensorDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
        value=lambda s: s.temperature,
    ),
    ChargerSensorDescription(
        key="session_energy",
        device_class=SensorDeviceClass.ENERGY,
        # Resets to 0 at the start of each session, which TOTAL_INCREASING
        # treats as a new cycle rather than negative usage.
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
        value=lambda s: s.session_energy,
    ),
    ChargerSensorDescription(
        key="session_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=2,
        value=lambda s: s.session_duration,
    ),
    ChargerSensorDescription(
        key="last_session_energy",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=1,
        value=lambda s: s.last_session_energy,
    ),
    ChargerSensorDescription(
        key="last_session_duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=2,
        value=lambda s: s.last_session_duration,
    ),
    ChargerSensorDescription(
        key="raw_state",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda s: s.raw_state,
    ),
    ChargerSensorDescription(
        key="alarm",
        entity_category=EntityCategory.DIAGNOSTIC,
        value=lambda s: s.alarm,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DeChargerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(ChargerSensor(entry.runtime_data, desc) for desc in SENSORS)


class ChargerSensor(ChargerEntity, SensorEntity):
    entity_description: ChargerSensorDescription

    def __init__(self, coordinator: ChargerCoordinator, desc: ChargerSensorDescription) -> None:
        super().__init__(coordinator, desc.key)
        self.entity_description = desc

    @property
    def native_value(self) -> str | int | float | None:
        return self.entity_description.value(self.coordinator.data)
