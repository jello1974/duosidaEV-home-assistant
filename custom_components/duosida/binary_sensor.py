"""Binary sensors for the Duosida charger."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .cloud import binary_sensor as cloud_binary_sensor
from .const import is_cloud
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator
from .entity import DuosidaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuosidaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    if is_cloud(entry.data):
        await cloud_binary_sensor.async_setup_entry(hass, entry, async_add_entities)
        return
    async_add_entities([DuosidaVehicleConnected(entry.runtime_data)])


class DuosidaVehicleConnected(DuosidaEntity, BinarySensorEntity):
    """Whether a car is plugged in (from the control pilot voltage)."""

    _attr_device_class = BinarySensorDeviceClass.PLUG
    _requires_status = True

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, "vehicle connected")

    @property
    def is_on(self) -> bool | None:
        """Return true if a vehicle is plugged in."""
        status = self.coordinator.data.status
        return status.vehicle_connected if status else None
