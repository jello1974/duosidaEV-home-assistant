"""Switches for the Duosida charger."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .cloud import switch as cloud_switch
from .const import is_cloud
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator, DuosidaData
from .entity import DuosidaEntity


@dataclass(frozen=True, kw_only=True)
class DuosidaSettingSwitchDescription(SwitchEntityDescription):
    """Describes a charger setting that can only be written."""

    suffix: str
    setter: Callable[[DuosidaCoordinator, bool], Awaitable[None]]
    # Reads the value from the charger when it reports it; otherwise the
    # switch shows what was last written.
    value_fn: Callable[[DuosidaData], bool | None] | None = None


SETTING_SWITCHES: tuple[DuosidaSettingSwitchDescription, ...] = (
    DuosidaSettingSwitchDescription(
        key="direct_work_mode",
        suffix="directWorkMode",
        icon="mdi:current-dc",
        setter=lambda c, on: c.async_set_direct_work_mode(on),
        value_fn=lambda d: d.direct_work_mode,
    ),
    DuosidaSettingSwitchDescription(
        key="stop_on_disconnect",
        suffix="stopTranOnEVSideDiscon",
        icon="mdi:pipe-disconnected",
        setter=lambda c, on: c.async_set_stop_on_disconnect(on),
        value_fn=lambda d: d.stop_on_disconnect,
    ),
    # levelDetection (CheckCpN12V) is not here: the charger rejects that key
    # over the local protocol (REJECTED), so it can only be set in the cloud app.
)


class DuosidaSurplusSwitch(DuosidaEntity, SwitchEntity, RestoreEntity):
    """Turns one part of the solar surplus charging on or off (kept across restarts)."""

    _always_available = True

    def __init__(self, coordinator: DuosidaCoordinator, suffix: str, icon: str, attr: str) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, suffix)
        self._attr_icon = icon
        self._attr = attr

    @property
    def is_on(self) -> bool:
        """Whether this part is enabled."""
        return bool(getattr(self.coordinator.surplus, self._attr))

    async def async_added_to_hass(self) -> None:
        """Restore the state from before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state == STATE_ON:
            setattr(self.coordinator.surplus, self._attr, True)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable."""
        setattr(self.coordinator.surplus, self._attr, True)
        self.coordinator.surplus.settings_changed()
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable."""
        setattr(self.coordinator.surplus, self._attr, False)
        self.coordinator.surplus.settings_changed()
        self.async_write_ha_state()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DuosidaConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the switches."""
    if is_cloud(entry.data):
        await cloud_switch.async_setup_entry(hass, entry, async_add_entities)
        return
    coordinator = entry.runtime_data
    async_add_entities(
        [
            DuosidaChargingSwitch(coordinator),
            DuosidaSurplusSwitch(
                coordinator, "surplus adjust current", "mdi:solar-power", "adjust_enabled"
            ),
            DuosidaSurplusSwitch(
                coordinator, "surplus start stop", "mdi:solar-power-variant", "auto_enabled"
            ),
            *(DuosidaSettingSwitch(coordinator, description) for description in SETTING_SWITCHES),
        ]
    )


class DuosidaChargingSwitch(DuosidaEntity, SwitchEntity):
    """Start or stop a charging session."""

    _attr_icon = "mdi:ev-station"
    _requires_status = True

    def __init__(self, coordinator: DuosidaCoordinator) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, "charging")

    @property
    def is_on(self) -> bool | None:
        """Return true while a session is under way."""
        return self.coordinator.data.session_running

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start charging."""
        await self.coordinator.async_start_charging()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop charging."""
        await self.coordinator.async_stop_charging()


class DuosidaSettingSwitch(DuosidaEntity, SwitchEntity, RestoreEntity):
    """A setting the charger accepts but never reports back.

    Shown as a normal toggle; the state is what we last wrote, restored across
    restarts. (``assumed_state`` would turn it into two buttons.)
    """

    entity_description: DuosidaSettingSwitchDescription

    def __init__(
        self, coordinator: DuosidaCoordinator, description: DuosidaSettingSwitchDescription
    ) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, description.suffix)
        self.entity_description = description
        # The charger does not report these back, and the UI draws two buttons
        # instead of a toggle while the state is unknown. So start from "off"
        # and follow what we write (and what was restored after a restart).
        self._attr_is_on = False

    @property
    def is_on(self) -> bool:
        """What the charger reports, else the last value written."""
        value_fn = self.entity_description.value_fn
        if value_fn is not None and (value := value_fn(self.coordinator.data)) is not None:
            return value
        return bool(self._attr_is_on)

    async def async_added_to_hass(self) -> None:
        """Restore the last written value."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None and last.state in (
            STATE_ON,
            STATE_OFF,
        ):
            self._attr_is_on = last.state == STATE_ON

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the setting on."""
        await self.entity_description.setter(self.coordinator, True)
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the setting off."""
        await self.entity_description.setter(self.coordinator, False)
        self._attr_is_on = False
        self.async_write_ha_state()
