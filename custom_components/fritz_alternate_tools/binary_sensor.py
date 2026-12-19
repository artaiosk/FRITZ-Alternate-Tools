"""Binary sensor platform for FRITZ! Tools."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import FritzToolsConfigEntry
from .coordinator import FritzToolsCoordinator
from .entity import FritzToolsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FritzToolsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FRITZ! Tools binary sensors based on a config entry."""
    coordinator = entry.runtime_data
    if coordinator.data.get("dsl_available"):
        async_add_entities([FritzToolsDslConnectedBinarySensor(coordinator)])


class FritzToolsDslConnectedBinarySensor(FritzToolsEntity, BinarySensorEntity):
    """Binary sensor indicating whether DSL is connected."""

    _attr_translation_key = "dsl_connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: FritzToolsCoordinator) -> None:
        """Initialize the DSL connected binary sensor."""
        super().__init__(coordinator, "dsl_connected")

    @property
    def is_on(self) -> bool:
        """Return True if NewLinkStatus is Up."""
        if not self.coordinator.data:
            return False
        return bool(self.coordinator.data.get("dsl", {}).get("connected", False))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return dynamic icon_color attribute based on state."""
        return {
            "icon_color": (
                "var(--state-inactive-color)"
                if self.is_on
                else "var(--deep-orange-color)"
            )
        }
