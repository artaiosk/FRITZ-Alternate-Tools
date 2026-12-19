"""The FRITZ! Tools integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS
from .coordinator import FritzToolsCoordinator

type FritzToolsConfigEntry = ConfigEntry[FritzToolsCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: FritzToolsConfigEntry) -> bool:
    """Set up FRITZ! Tools from a config entry."""
    coordinator = FritzToolsCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: FritzToolsConfigEntry) -> None:
    """Handle options or entry updates."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FritzToolsConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
