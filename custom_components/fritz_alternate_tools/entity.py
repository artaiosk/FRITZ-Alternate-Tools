"""Base entity for FRITZ! Tools."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import FritzToolsCoordinator


class FritzToolsEntity(CoordinatorEntity[FritzToolsCoordinator]):
    """Base class for FRITZ! Tools entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FritzToolsCoordinator, unique_suffix: str) -> None:
        """Initialize the base entity."""
        super().__init__(coordinator)
        dev = coordinator.device_info_meta
        serial = dev.get("serial") or coordinator.host
        self._attr_unique_id = f"{serial}_{unique_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            name=dev.get("model") or "FRITZ!Box",
            manufacturer=dev.get("manufacturer") or "FRITZ!",
            model=dev.get("model") or "FRITZ!Box",
            sw_version=dev.get("sw_version") or None,
            configuration_url=f"{'https' if coordinator.use_tls else 'http'}://{coordinator.host}",
        )
