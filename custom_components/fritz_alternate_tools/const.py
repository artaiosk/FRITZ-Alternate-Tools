"""Constants for the FRITZ! Tools integration."""

from homeassistant.const import Platform

DOMAIN = "fritz_alternate_tools"

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONF_USE_TLS = "use_tls"
CONF_VERIFY_SSL = "verify_ssl"
CONF_DSL_MODE = "dsl_mode"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_PORT = 49000
DEFAULT_TLS_PORT = 49443
DEFAULT_SCAN_INTERVAL = 30
DEFAULT_USE_TLS = True
DEFAULT_VERIFY_SSL = False

DSL_MODE_AUTO = "auto"
DSL_MODE_ENABLED = "enabled"
DSL_MODE_DISABLED = "disabled"

DEFAULT_DSL_MODE = DSL_MODE_AUTO
