"""Config flow for FRITZ! Tools integration."""

from __future__ import annotations

import logging
from typing import Any

from fritzconnection import FritzConnection
from fritzconnection.core.exceptions import (
    FritzAuthorizationError,
    FritzConnectionException,
)
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_USERNAME,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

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


def _test_connection(
    host: str,
    port: int,
    username: str,
    password: str,
    use_tls: bool,
    verify_ssl: bool,
) -> dict[str, Any]:
    """Validate credentials and retrieve basic device info."""
    fc = FritzConnection(
        address=host,
        port=port,
        user=username,
        password=password,
        use_tls=use_tls,
        verify_cache=verify_ssl,
        timeout=10.0,
    )
    info = fc.call_action("DeviceInfo1", "GetInfo")
    return {
        "model": info.get("NewModelName") or fc.modelname or "FRITZ!Box",
        "serial": info.get("NewSerialNumber") or host,
    }


def _build_schema(defaults: dict[str, Any], include_host_auth: bool = True) -> vol.Schema:
    """Build voluptuous schema for user, reconfigure, and options steps."""
    fields: dict[Any, Any] = {}

    if include_host_auth:
        fields[vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "192.168.178.1"))] = str
        port_default = defaults.get(CONF_PORT)
        if port_default is not None:
            fields[vol.Optional(CONF_PORT, default=port_default)] = vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            )
        else:
            fields[vol.Optional(CONF_PORT)] = vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            )
        fields[vol.Required(CONF_USERNAME, default=defaults.get(CONF_USERNAME, ""))] = str
        fields[vol.Required(CONF_PASSWORD, default=defaults.get(CONF_PASSWORD, ""))] = str

    fields[vol.Required(CONF_USE_TLS, default=defaults.get(CONF_USE_TLS, DEFAULT_USE_TLS))] = bool
    fields[
        vol.Required(CONF_VERIFY_SSL, default=defaults.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))
    ] = bool
    fields[vol.Required(CONF_DSL_MODE, default=defaults.get(CONF_DSL_MODE, DEFAULT_DSL_MODE))] = (
        SelectSelector(
            SelectSelectorConfig(
                options=[DSL_MODE_AUTO, DSL_MODE_ENABLED, DSL_MODE_DISABLED],
                mode=SelectSelectorMode.DROPDOWN,
                translation_key="dsl_mode",
            )
        )
    )
    fields[
        vol.Optional(
            CONF_SCAN_INTERVAL, default=defaults.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )
    ] = NumberSelector(
        NumberSelectorConfig(min=5, max=3600, step=1, mode=NumberSelectorMode.BOX)
    )

    return vol.Schema(fields)


class FritzToolsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for FRITZ! Tools."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            use_tls = user_input.get(CONF_USE_TLS, DEFAULT_USE_TLS)
            verify_ssl = user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
            raw_port = user_input.get(CONF_PORT)
            effective_port = _resolve_port(raw_port, use_tls)
            username = user_input[CONF_USERNAME]
            password = user_input[CONF_PASSWORD]
            dsl_mode = user_input.get(CONF_DSL_MODE, DEFAULT_DSL_MODE)
            scan_interval = int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

            try:
                device_info = await self.hass.async_add_executor_job(
                    _test_connection,
                    host,
                    effective_port,
                    username,
                    password,
                    use_tls,
                    verify_ssl,
                )
            except FritzAuthorizationError:
                errors["base"] = "invalid_auth"
            except FritzConnectionException:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during FRITZ! Tools setup")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(device_info["serial"])
                self._abort_if_unique_id_configured()

                data = {
                    CONF_HOST: host,
                    CONF_PORT: raw_port,
                    CONF_USERNAME: username,
                    CONF_PASSWORD: password,
                    CONF_USE_TLS: use_tls,
                    CONF_VERIFY_SSL: verify_ssl,
                    CONF_DSL_MODE: dsl_mode,
                    CONF_SCAN_INTERVAL: scan_interval,
                }
                return self.async_create_entry(
                    title=f"{device_info['model']} ({host})",
                    data=data,
                )

        defaults = user_input or {}
        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(defaults, include_host_auth=True),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of an existing entry."""
        errors: dict[str, str] = {}
        reconfigure_entry = self._get_reconfigure_entry()
        current_data = {**reconfigure_entry.data, **reconfigure_entry.options}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            use_tls = user_input.get(CONF_USE_TLS, DEFAULT_USE_TLS)
            verify_ssl = user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
            raw_port = user_input.get(CONF_PORT)
            effective_port = _resolve_port(raw_port, use_tls)
            username = user_input[CONF_USERNAME]
            password = user_input[CONF_PASSWORD]
            dsl_mode = user_input.get(CONF_DSL_MODE, DEFAULT_DSL_MODE)
            scan_interval = int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

            try:
                device_info = await self.hass.async_add_executor_job(
                    _test_connection,
                    host,
                    effective_port,
                    username,
                    password,
                    use_tls,
                    verify_ssl,
                )
            except FritzAuthorizationError:
                errors["base"] = "invalid_auth"
            except FritzConnectionException:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during FRITZ! Tools reconfigure")
                errors["base"] = "unknown"
            else:
                new_data = {
                    CONF_HOST: host,
                    CONF_PORT: raw_port,
                    CONF_USERNAME: username,
                    CONF_PASSWORD: password,
                    CONF_USE_TLS: use_tls,
                    CONF_VERIFY_SSL: verify_ssl,
                    CONF_DSL_MODE: dsl_mode,
                    CONF_SCAN_INTERVAL: scan_interval,
                }
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    title=f"{device_info['model']} ({host})",
                    data=new_data,
                    options={},
                )

        defaults = user_input if user_input is not None else current_data
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_schema(defaults, include_host_auth=True),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> FritzToolsOptionsFlow:
        """Create the options flow for the gear icon."""
        return FritzToolsOptionsFlow()


class FritzToolsOptionsFlow(OptionsFlow):
    """Handle options flow (gear icon) for FRITZ! Tools."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}
        current_data = {**self.config_entry.data, **self.config_entry.options}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            use_tls = user_input.get(CONF_USE_TLS, DEFAULT_USE_TLS)
            verify_ssl = user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
            raw_port = user_input.get(CONF_PORT)
            effective_port = _resolve_port(raw_port, use_tls)
            username = user_input[CONF_USERNAME]
            password = user_input[CONF_PASSWORD]
            dsl_mode = user_input.get(CONF_DSL_MODE, DEFAULT_DSL_MODE)
            scan_interval = int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))

            try:
                device_info = await self.hass.async_add_executor_job(
                    _test_connection,
                    host,
                    effective_port,
                    username,
                    password,
                    use_tls,
                    verify_ssl,
                )
            except FritzAuthorizationError:
                errors["base"] = "invalid_auth"
            except FritzConnectionException:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected exception during FRITZ! Tools options")
                errors["base"] = "unknown"
            else:
                updated_data = {
                    CONF_HOST: host,
                    CONF_PORT: raw_port,
                    CONF_USERNAME: username,
                    CONF_PASSWORD: password,
                    CONF_USE_TLS: use_tls,
                    CONF_VERIFY_SSL: verify_ssl,
                    CONF_DSL_MODE: dsl_mode,
                    CONF_SCAN_INTERVAL: scan_interval,
                }
                self.hass.config_entries.async_update_entry(
                    self.config_entry,
                    title=f"{device_info['model']} ({host})",
                    data=updated_data,
                )
                return self.async_create_entry(title="", data={})

        defaults = user_input if user_input is not None else current_data
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(defaults, include_host_auth=True),
            errors=errors,
        )
