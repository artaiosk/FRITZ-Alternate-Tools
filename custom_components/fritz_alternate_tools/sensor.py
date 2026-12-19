"""Sensor platform for FRITZ! Tools."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfDataRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import FritzToolsConfigEntry
from .coordinator import FritzToolsCoordinator
from .entity import FritzToolsEntity


@dataclass(frozen=True, kw_only=True)
class FritzSensorEntityDescription(SensorEntityDescription):
    """Describes FRITZ! Tools sensor entity."""

    value_fn: Callable[[dict[str, Any]], Any]


DSL_SENSORS: tuple[FritzSensorEntityDescription, ...] = (
    FritzSensorEntityDescription(
        key="dsl_curr_downstream",
        translation_key="dsl_curr_downstream",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:download-network",
        value_fn=lambda data: data.get("dsl", {}).get("curr_down_mbps"),
    ),
    FritzSensorEntityDescription(
        key="dsl_curr_upstream",
        translation_key="dsl_curr_upstream",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:upload-network",
        value_fn=lambda data: data.get("dsl", {}).get("curr_up_mbps"),
    ),
    FritzSensorEntityDescription(
        key="dsl_max_downstream",
        translation_key="dsl_max_downstream",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-down-bold-circle-outline",
        value_fn=lambda data: data.get("dsl", {}).get("max_down_mbps"),
    ),
    FritzSensorEntityDescription(
        key="dsl_max_upstream",
        translation_key="dsl_max_upstream",
        native_unit_of_measurement=UnitOfDataRate.MEGABITS_PER_SECOND,
        device_class=SensorDeviceClass.DATA_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-up-bold-circle-outline",
        value_fn=lambda data: data.get("dsl", {}).get("max_up_mbps"),
    ),
)

DIAGNOSTIC_SENSORS: tuple[FritzSensorEntityDescription, ...] = (
    FritzSensorEntityDescription(
        key="uptime",
        translation_key="uptime",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:clock-start",
        value_fn=lambda data: data.get("boot_time"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FritzToolsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up FRITZ! Tools sensors based on a config entry."""
    coordinator = entry.runtime_data
    entities: list[FritzToolsSensor] = []

    if coordinator.data.get("dsl_available"):
        for description in DSL_SENSORS:
            entities.append(FritzToolsSensor(coordinator, description))

    for description in DIAGNOSTIC_SENSORS:
        entities.append(FritzToolsSensor(coordinator, description))

    async_add_entities(entities)


class FritzToolsSensor(FritzToolsEntity, SensorEntity):
    """Representation of a FRITZ! Tools sensor."""

    entity_description: FritzSensorEntityDescription

    def __init__(
        self,
        coordinator: FritzToolsCoordinator,
        description: FritzSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the state of the sensor."""
        if not self.coordinator.data:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
