"""Base entity: one device, names that compose into stable entity IDs."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ChargerCoordinator


class ChargerEntity(CoordinatorEntity[ChargerCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: ChargerCoordinator, key: str) -> None:
        super().__init__(coordinator)
        device_id = coordinator.client.device_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{device_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device_id)},
            name=coordinator.config_entry.title,
            manufacturer="dé (Depow)",
            model="EV Charger",
        )
