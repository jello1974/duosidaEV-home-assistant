"""Sensors for the Duosida charger."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .duosida_ev import ChargerState

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType

from .cloud import sensor as cloud_sensor
from .const import is_cloud
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator, DuosidaData
from .entity import DuosidaEntity
from .surplus import STATUSES


@dataclass(frozen=True, kw_only=True)
class DuosidaSensorDescription(SensorEntityDescription):
    """Describes a Duosida sensor."""

    suffix: str
    value_fn: Callable[[DuosidaCoordinator, DuosidaData], StateType]
    requires_status: bool = True


def _model(coordinator: DuosidaCoordinator, _: DuosidaData) -> str | None:
    info = coordinator.client.info
    return (info.model or None) if info else None


def _firmware(coordinator: DuosidaCoordinator, _: DuosidaData) -> str | None:
    info = coordinator.client.info
    return (info.firmware or None) if info else None


SENSORS: tuple[DuosidaSensorDescription, ...] = (
    DuosidaSensorDescription(
        key="station_temp",
        suffix="station temp",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda c, d: d.status.temperature if d.status else None,
    ),
    DuosidaSensorDescription(
        key="status",
        suffix="status",
        device_class=SensorDeviceClass.ENUM,
        options=[state.value for state in ChargerState],
        icon="mdi:ev-station",
        value_fn=lambda c, d: d.state.value if d.state else None,
    ),
    DuosidaSensorDescription(
        key="current",
        suffix="current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda c, d: d.status.current if d.status else None,
    ),
    DuosidaSensorDescription(
        key="voltage",
        suffix="Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda c, d: d.status.voltage if d.status else None,
    ),
    DuosidaSensorDescription(
        key="power",
        suffix="Power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=0,
        value_fn=lambda c, d: d.status.power if d.status else None,
    ),
    # The charger's own energy register: use this one for the Energy dashboard.
    DuosidaSensorDescription(
        key="acc_energy",
        suffix="accEnergy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c, d: d.status.total_energy if d.status else None,
    ),
    # Energy of the current session; the charger resets it when the car unplugs.
    DuosidaSensorDescription(
        key="acc_energy2",
        suffix="accEnergy2",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c, d: d.status.session_energy if d.status else None,
    ),
    DuosidaSensorDescription(
        key="today_consumption",
        suffix="todayConsumption",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=2,
        value_fn=lambda c, d: d.today_energy,
    ),
    DuosidaSensorDescription(
        key="max_current",
        suffix="maxCurrent",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        requires_status=False,
        value_fn=lambda c, d: d.max_current,
    ),
    DuosidaSensorDescription(
        key="cp_voltage",
        suffix="CP voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        suggested_display_precision=1,
        value_fn=lambda c, d: d.status.cp_voltage if d.status else None,
    ),
    DuosidaSensorDescription(
        key="model",
        suffix="charge point model",
        entity_category=EntityCategory.DIAGNOSTIC,
        requires_status=False,
        value_fn=_model,
    ),
    DuosidaSensorDescription(
        key="serial",
        suffix="charge point serial number",
        entity_category=EntityCategory.DIAGNOSTIC,
        requires_status=False,
        value_fn=lambda c, d: c.device_id,
    ),
    DuosidaSensorDescription(
        key="firmware",
        suffix="charge point firmware version",
        entity_category=EntityCategory.DIAGNOSTIC,
        requires_status=False,
        value_fn=_firmware,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuosidaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensors."""
    if is_cloud(entry.data):
        await cloud_sensor.async_setup_entry(hass, entry, async_add_entities)
        return
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(DuosidaSensor(coordinator, description) for description in SENSORS),
            DuosidaSurplusPower(coordinator),
            DuosidaSurplusStatus(coordinator),
        ]
    )


class DuosidaSensor(DuosidaEntity, SensorEntity):
    """A value reported by the charger."""

    entity_description: DuosidaSensorDescription

    def __init__(
        self, coordinator: DuosidaCoordinator, description: DuosidaSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.suffix)
        self.entity_description = description
        self._requires_status = description.requires_status

    @property
    def native_value(self) -> StateType:
        """Return the value."""
        data = self.coordinator.data
        if data is None or (self._requires_status and data.status is None):
            return None
        return self.entity_description.value_fn(self.coordinator, data)


class DuosidaSurplusPower(DuosidaEntity, SensorEntity):
    """Power available for charging after the offset (what the controller works with)."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_icon = "mdi:solar-power"
    _always_available = True

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "surplus available")

    @property
    def native_value(self) -> float | None:
        """Return the available power, W."""
        return self.coordinator.surplus.available_w


class DuosidaSurplusStatus(DuosidaEntity, SensorEntity):
    """What the surplus controller is doing right now."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUSES
    _attr_translation_key = "surplus_status"
    _attr_icon = "mdi:solar-panel"
    _always_available = True

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "surplus status")

    @property
    def native_value(self) -> str:
        """Return the controller status."""
        return self.coordinator.surplus.status

    @property
    def extra_state_attributes(self) -> dict[str, int | str | None]:
        """Return the target current and any running countdown."""
        surplus = self.coordinator.surplus
        attrs: dict[str, int | str | None] = {
            "target_current": surplus.target_amps,
            "seconds_left": surplus.seconds_left,
        }
        attrs.update(super().extra_state_attributes or {})
        return attrs
