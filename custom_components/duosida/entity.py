"""Base entity shared by all Duosida entities."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME
from .coordinator import DuosidaCoordinator


class DuosidaEntity(CoordinatorEntity[DuosidaCoordinator]):
    """Entity named like the cloud version's ("Duosida status", ...).

    Names and unique ids follow the old scheme on purpose: automations,
    dashboards and history keep working after the switch to local control.
    """

    _attr_has_entity_name = False
    # Entities that show a live value are unavailable while no fresh status
    # has arrived; settings and commands only need the connection.
    _requires_status = False
    # Settings kept in Home Assistant (not read from the charger) stay available.
    _always_available = False

    def __init__(self, coordinator: DuosidaCoordinator, suffix: str) -> None:
        """Name the entity ``Duosida <suffix>``."""
        super().__init__(coordinator)
        self._attr_name = f"{NAME} {suffix}"
        self._attr_unique_id = f"{coordinator.device_id}-{self._attr_name}"

    async def async_added_to_hass(self) -> None:
        """Record that this build provides the entity (see ``__init__``)."""
        await super().async_added_to_hass()
        self.coordinator.provided.add((self.platform.domain, self.unique_id))

    @property
    def device_info(self) -> DeviceInfo:
        """Describe the charger."""
        info = self.coordinator.client.info
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.device_id)},
            manufacturer=(info.manufacturer if info and info.manufacturer else NAME),
            model=(info.model or None) if info else None,
            name=f"{NAME} charger",
            serial_number=self.coordinator.device_id,
            sw_version=(info.firmware or None) if info else None,
        )

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Say so while the shown values are the last ones before a dropped connection."""
        data = self.coordinator.data
        if data is not None and data.holding and not data.connected:
            return {"connection": "reconnecting"}
        return None

    @property
    def available(self) -> bool:
        """Available while the charger is connected (and, if needed, talking)."""
        if self._always_available:
            return True
        data = self.coordinator.data
        if not super().available or data is None or not (data.connected or data.holding):
            return False
        return not self._requires_status or data.status is not None
