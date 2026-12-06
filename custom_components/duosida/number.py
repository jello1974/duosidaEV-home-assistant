"""Numbers for the Duosida charger."""

from __future__ import annotations

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberMode,
    RestoreNumber,
)
from homeassistant.const import EntityCategory, UnitOfElectricCurrent, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MAX_CURRENT, MIN_CURRENT
from .cloud import number as cloud_number
from .const import is_cloud
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator
from .entity import DuosidaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuosidaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the numbers."""
    if is_cloud(entry.data):
        await cloud_number.async_setup_entry(hass, entry, async_add_entities)
        return
    async_add_entities(
        [DuosidaMaxCurrent(entry.runtime_data), DuosidaSurplusOffset(entry.runtime_data)]
    )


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


class DuosidaSurplusOffset(DuosidaEntity, RestoreNumber):
    """Watts kept back from the surplus (negative: allowed to come from the grid)."""

    _attr_icon = "mdi:plus-minus-variant"
    _attr_device_class = NumberDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_native_min_value = -10000
    _attr_native_max_value = 10000
    _attr_native_step = 50
    _attr_mode = NumberMode.BOX
    _always_available = True

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the number."""
        super().__init__(coordinator, "surplus offset")

    @property
    def native_value(self) -> float:
        """Return the offset."""
        return self.coordinator.surplus.offset

    async def async_added_to_hass(self) -> None:
        """Restore the offset from before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self.coordinator.surplus.offset = float(last.native_value)

    async def async_set_native_value(self, value: float) -> None:
        """Set the offset."""
        self.coordinator.surplus.offset = float(value)
        self.coordinator.surplus.settings_changed()
        self.async_write_ha_state()
