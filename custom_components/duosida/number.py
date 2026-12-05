"""Numbers for the Duosida charger."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity
from homeassistant.const import EntityCategory, UnitOfElectricCurrent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MAX_CURRENT, MIN_CURRENT
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator
from .entity import DuosidaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuosidaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the numbers."""
    async_add_entities([DuosidaMaxCurrent(entry.runtime_data)])


class DuosidaMaxCurrent(DuosidaEntity, NumberEntity):
    """Maximum charging current the charger allows, 6-32 A."""

    _attr_icon = "mdi:transmission-tower"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_device_class = NumberDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_native_min_value = MIN_CURRENT
    _attr_native_max_value = MAX_CURRENT
    _attr_native_step = 1

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the number."""
        super().__init__(coordinator, "set maximal current")

    @property
    def native_value(self) -> float | None:
        """Return the current limit, once known."""
        return self.coordinator.data.max_current

    async def async_set_native_value(self, value: float) -> None:
        """Set the limit."""
        await self.coordinator.async_set_max_current(value)
