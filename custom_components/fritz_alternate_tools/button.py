"""Button platform for FRITZ! Tools."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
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
    """Set up FRITZ! Tools buttons based on a config entry."""
    coordinator = entry.runtime_data
    entities: list[ButtonEntity] = [FritzToolsRebootButton(coordinator)]

    wlan_map = coordinator.data.get("wlan", {})
    physical_wlan_count = sum(
        1 for info in wlan_map.values() if not info.get("is_guest", False)
    )
    if physical_wlan_count > 1:
        entities.append(FritzToolsAllWlanOnButton(coordinator))
        entities.append(FritzToolsAllWlanOffButton(coordinator))

    async_add_entities(entities)


class FritzToolsRebootButton(FritzToolsEntity, ButtonEntity):
    """Button to reboot the FRITZ!Box."""

    _attr_translation_key = "reboot"
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: FritzToolsCoordinator) -> None:
        """Initialize the reboot button."""
        super().__init__(coordinator, "reboot")

    async def async_press(self) -> None:
        """Handle button press."""
        await self.coordinator.async_reboot()


class FritzToolsAllWlanOnButton(FritzToolsEntity, ButtonEntity):
    """Button to turn on all WLAN modules at once."""

    _attr_translation_key = "all_wlan_on"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False
    _attr_icon = "mdi:wifi-check"

    def __init__(self, coordinator: FritzToolsCoordinator) -> None:
        """Initialize the all-WLAN-on button."""
        super().__init__(coordinator, "all_wlan_on")

    async def async_press(self) -> None:
        """Handle button press."""
        await self.coordinator.async_set_all_wlan(True)


class FritzToolsAllWlanOffButton(FritzToolsEntity, ButtonEntity):
    """Button to turn off all WLAN modules at once."""

    _attr_translation_key = "all_wlan_off"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_entity_registry_enabled_default = False
    _attr_icon = "mdi:wifi-off"

    def __init__(self, coordinator: FritzToolsCoordinator) -> None:
        """Initialize the all-WLAN-off button."""
        super().__init__(coordinator, "all_wlan_off")

    async def async_press(self) -> None:
        """Handle button press."""
        await self.coordinator.async_set_all_wlan(False)
