"""Buttons for the Duosida charger."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .cloud import button as cloud_button
from .const import is_cloud
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator
from .entity import DuosidaEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuosidaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the buttons."""
    if is_cloud(entry.data):
        await cloud_button.async_setup_entry(hass, entry, async_add_entities)
        return
    async_add_entities([DuosidaStartStopButton(entry.runtime_data)])


class DuosidaStartStopButton(DuosidaEntity, ButtonEntity):
    """Stops a running session, otherwise starts one (as in the cloud version)."""

    _attr_icon = "mdi:play-pause"

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the button."""
        super().__init__(coordinator, "start_stop_charging")

    async def async_press(self) -> None:
        """Toggle charging."""
        await self.coordinator.async_toggle_charging()
