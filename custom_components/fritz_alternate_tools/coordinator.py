"""DataUpdateCoordinator for FRITZ! Tools."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from fritzconnection import FritzConnection
from fritzconnection.core.exceptions import (
    FritzActionError,
    FritzConnectionException,
    FritzServiceError,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DSL_MODE,
    CONF_SCAN_INTERVAL,
    CONF_USE_TLS,
    CONF_VERIFY_SSL,
    DEFAULT_DSL_MODE,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TLS_PORT,
    DEFAULT_USE_TLS,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    DSL_MODE_AUTO,
    DSL_MODE_DISABLED,
    DSL_MODE_ENABLED,
)

_LOGGER = logging.getLogger(__name__)


def _resolve_port(port: int | None, use_tls: bool) -> int:
    """Resolve effective port based on user input and TLS flag."""
    if port is not None and port > 0:
        return int(port)
    return DEFAULT_TLS_PORT if use_tls else DEFAULT_PORT


class FritzToolsCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to poll FRITZ!Box TR-064 data."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        cfg = {**entry.data, **entry.options}

        self.host: str = cfg[CONF_HOST]
        self.use_tls: bool = cfg.get(CONF_USE_TLS, DEFAULT_USE_TLS)
        self.verify_ssl: bool = cfg.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
        self.port: int = _resolve_port(cfg.get(CONF_PORT), self.use_tls)
        self.username: str = cfg[CONF_USERNAME]
        self.password: str = cfg[CONF_PASSWORD]
        self.dsl_mode: str = cfg.get(CONF_DSL_MODE, DEFAULT_DSL_MODE)
        scan_interval = int(cfg.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

        self.fc: FritzConnection | None = None
        self.device_info_meta: dict[str, Any] = {}

        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.host}",
            update_interval=timedelta(seconds=scan_interval),
        )

    def _get_connection(self) -> FritzConnection:
        """Create or return FritzConnection instance."""
        if self.fc is None:
            self.fc = FritzConnection(
                address=self.host,
                port=self.port,
                user=self.username,
                password=self.password,
                use_tls=self.use_tls,
                verify_cache=self.verify_ssl,
                timeout=10.0,
            )
        return self.fc

    def _fetch_all_data(self) -> dict[str, Any]:
        """Fetch device info, DSL stats, and WLAN interfaces synchronously."""
        fc = self._get_connection()

        # 1. DeviceInfo (Manufacturer, Model, Firmware, Uptime, Serial)
        dev_info = fc.call_action("DeviceInfo1", "GetInfo")
        manufacturer = dev_info.get("NewManufacturerName") or "FRITZ!"
        model = dev_info.get("NewModelName") or fc.modelname or "FRITZ!Box"
        sw_version = dev_info.get("NewSoftwareVersion") or ""
        serial = dev_info.get("NewSerialNumber") or self.host
        uptime_seconds = int(dev_info.get("NewUpTime") or 0)
        boot_time: datetime = dt_util.utcnow() - timedelta(seconds=uptime_seconds)

        self.device_info_meta = {
            "manufacturer": manufacturer,
            "model": model,
            "sw_version": sw_version,
            "serial": serial,
        }

        # 2. DSL Info & DSL Link Status (WANDSLLinkConfig:1#GetDSLLinkInfo -> NewLinkStatus)
        dsl_available = False
        dsl_data: dict[str, Any] = {}

        if self.dsl_mode != DSL_MODE_DISABLED:
            dsl_raw: dict[str, Any] = {}
            link_status_raw = ""
            has_dsl_service = False

            try:
                dsl_raw = fc.call_action("WANDSLInterfaceConfig1", "GetInfo")
                has_dsl_service = True
            except (FritzServiceError, FritzActionError):
                pass

            try:
                link_info = fc.call_action("WANDSLLinkConfig1", "GetDSLLinkInfo")
                link_status_raw = str(link_info.get("NewLinkStatus", "")).strip()
                has_dsl_service = True
            except (FritzServiceError, FritzActionError):
                pass

            if self.dsl_mode == DSL_MODE_ENABLED:
                dsl_available = True
            elif self.dsl_mode == DSL_MODE_AUTO and has_dsl_service:
                status_raw = str(dsl_raw.get("NewStatus", "")).strip()
                enable_raw = bool(dsl_raw.get("NewEnable", False))
                if (
                    enable_raw
                    or status_raw.lower() not in ("", "disabled", "none")
                    or link_status_raw.lower() == "up"
                ):
                    dsl_available = True

            if dsl_available:
                is_connected = link_status_raw.lower() == "up"
                if is_connected:
                    curr_down_kbps = float(dsl_raw.get("NewDownstreamCurrRate") or 0)
                    curr_up_kbps = float(dsl_raw.get("NewUpstreamCurrRate") or 0)
                    max_down_kbps = float(dsl_raw.get("NewDownstreamMaxRate") or 0)
                    max_up_kbps = float(dsl_raw.get("NewUpstreamMaxRate") or 0)

                    curr_down_mbps = round(curr_down_kbps / 1000.0, 2)
                    curr_up_mbps = round(curr_up_kbps / 1000.0, 2)
                    max_down_mbps = round(max_down_kbps / 1000.0, 2)
                    max_up_mbps = round(max_up_kbps / 1000.0, 2)
                else:
                    curr_down_mbps = 0.0
                    curr_up_mbps = 0.0
                    max_down_mbps = 0.0
                    max_up_mbps = 0.0

                dsl_data = {
                    "link_status": link_status_raw or "Down",
                    "connected": is_connected,
                    "curr_down_mbps": curr_down_mbps,
                    "curr_up_mbps": curr_up_mbps,
                    "max_down_mbps": max_down_mbps,
                    "max_up_mbps": max_up_mbps,
                }

        # 3. WLAN Interfaces (WLANConfiguration1..N)
        wlan_interfaces: dict[int, dict[str, Any]] = {}
        for idx in range(1, 10):
            service = f"WLANConfiguration{idx}"
            try:
                w_info = fc.call_action(service, "GetInfo")
            except (FritzServiceError, FritzActionError):
                break

            ssid = w_info.get("NewSSID") or f"WLAN {idx}"
            channel = int(w_info.get("NewChannel") or 0)
            standard = str(w_info.get("NewStandard") or "")
            enabled = bool(w_info.get("NewEnable", False))
            wlan_interfaces[idx] = {
                "index": idx,
                "service": service,
                "ssid": ssid,
                "channel": channel,
                "standard": standard,
                "enabled": enabled,
            }

        self._assign_wlan_metadata(wlan_interfaces)

        return {
            "device": self.device_info_meta,
            "boot_time": boot_time,
            "dsl_available": dsl_available,
            "dsl": dsl_data,
            "wlan": wlan_interfaces,
        }

    @staticmethod
    def _assign_wlan_metadata(wlan_interfaces: dict[int, dict[str, Any]]) -> None:
        """Assign translation keys and placeholders for WLAN interfaces."""
        indices = sorted(wlan_interfaces.keys())
        if not indices:
            return

        total = len(indices)
        for idx in indices:
            item = wlan_interfaces[idx]
            channel = item["channel"]
            standard = item["standard"].lower()

            if idx == total and total >= 2:
                item["is_guest"] = True
                item["translation_key"] = "wlan_guest"
                item["key"] = "wlan_guest"
            elif channel > 14 or standard in ("a", "ac", "ax"):
                item["is_guest"] = False
                if idx >= 3 and total >= 4:
                    item["translation_key"] = "wlan_6ghz"
                    item["key"] = f"wlan_{idx}_6ghz"
                else:
                    item["translation_key"] = "wlan_5ghz"
                    item["key"] = f"wlan_{idx}_5ghz"
            elif idx == 1:
                item["is_guest"] = False
                item["translation_key"] = "wlan_24ghz"
                item["key"] = "wlan_1_24ghz"
            else:
                item["is_guest"] = False
                item["translation_key"] = "wlan_generic"
                item["key"] = f"wlan_{idx}"

    async def _async_update_data(self) -> dict[str, Any]:
        """Update data via library."""
        try:
            return await self.hass.async_add_executor_job(self._fetch_all_data)
        except FritzConnectionException as err:
            self.fc = None
            raise UpdateFailed(f"Connection to FRITZ!Box failed: {err}") from err
        except Exception as err:
            raise UpdateFailed(f"Unexpected error fetching FRITZ!Box data: {err}") from err

    async def async_set_wlan_enable(self, service: str, enable: bool) -> None:
        """Enable or disable a specific WLANConfiguration service."""
        def _call() -> None:
            fc = self._get_connection()
            fc.call_action(service, "SetEnable", NewEnable=enable)

        await self.hass.async_add_executor_job(_call)
        await self.async_request_refresh()

    async def async_set_all_wlan(self, enable: bool) -> None:
        """Enable or disable all physical WLAN modules (excluding Guest Wi-Fi)."""
        wlan_dict: dict[int, dict[str, Any]] = (self.data or {}).get("wlan", {})
        physical_indices = [
            idx
            for idx in sorted(wlan_dict.keys())
            if not wlan_dict[idx].get("is_guest", False)
        ]

        def _call_physical() -> None:
            fc = self._get_connection()
            for idx in physical_indices:
                service = wlan_dict[idx]["service"]
                try:
                    fc.call_action(service, "SetEnable", NewEnable=enable)
                except (FritzServiceError, FritzActionError) as err:
                    _LOGGER.warning("Could not switch %s: %s", service, err)

        await self.hass.async_add_executor_job(_call_physical)
        await self.async_request_refresh()

    async def async_reboot(self) -> None:
        """Reboot the FRITZ!Box."""
        def _call_reboot() -> None:
            fc = self._get_connection()
            fc.call_action("DeviceConfig1", "Reboot")

        await self.hass.async_add_executor_job(_call_reboot)
