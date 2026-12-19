"""Switch platform for FRITZ! Tools."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.const import EntityCategory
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
    """Set up FRITZ! Tools switches based on a config entry."""
    coordinator = entry.runtime_data
    wlan_map: dict[int, dict[str, Any]] = coordinator.data.get("wlan", {})

    entities = [
        FritzToolsWlanSwitch(coordinator, idx)
        for idx in sorted(wlan_map.keys())
    ]
    async_add_entities(entities)


class FritzToolsWlanSwitch(FritzToolsEntity, SwitchEntity):
    """Switch to control a FRITZ!Box WLAN interface."""

    _attr_device_class = SwitchDeviceClass.SWITCH
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False
    _attr_icon = "mdi:wifi"

    def __init__(self, coordinator: FritzToolsCoordinator, wlan_index: int) -> None:
        """Initialize the WLAN switch."""
        self._wlan_index = wlan_index
        wlan_info = coordinator.data.get("wlan", {}).get(wlan_index, {})
        key = wlan_info.get("key", f"wlan_{wlan_index}")
        super().__init__(coordinator, key)
        self._attr_translation_key = wlan_info.get("translation_key", "wlan_generic")
        self._attr_translation_placeholders = {
            "index": str(wlan_index),
            "ssid": str(wlan_info.get("ssid", f"WLAN {wlan_index}")),
        }

    @property
    def _wlan_data(self) -> dict[str, Any]:
        """Return current WLAN dictionary for this index."""
        return (self.coordinator.data or {}).get("wlan", {}).get(self._wlan_index, {})

    @property
    def is_on(self) -> bool | None:
        """Return True if WLAN interface is enabled."""
        if not self._wlan_data:
            return None
        return bool(self._wlan_data.get("enabled", False))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return SSID and channel attributes."""
        data = self._wlan_data
        return {
            "ssid": data.get("ssid"),
            "channel": data.get("channel"),
            "service": data.get("service"),
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the WLAN interface on."""
        service = self._wlan_data.get("service", f"WLANConfiguration{self._wlan_index}")
        await self.coordinator.async_set_wlan_enable(service, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the WLAN interface off."""
        service = self._wlan_data.get("service", f"WLANConfiguration{self._wlan_index}")
        await self.coordinator.async_set_wlan_enable(service, False)
