"""Charge from solar surplus: follow a power sensor, start and stop on it.

Three things are switched by the user (entities, see switch.py / number.py):

* *adjust*  - while charging, set the charger's maximum current to what the
  available power allows (never below 6 A, never above the configured limit);
* *start/stop* - start a session once the available power has been enough for
  ``start_delay`` seconds, stop it once it has been too low for ``stop_delay``;
* *offset* - watts kept back (positive) or allowed to come from the grid
  (negative): ``available = surplus - offset``.

Single phase: ``amps = available W / line voltage``.
"""

from __future__ import annotations

from collections import deque
from datetime import timedelta
import logging
import math
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval

from .const import (
    ADJUST_FLOOR_SECONDS,
    ADJUST_ON_CHANGE,
    CONF_ADJUST_INTERVAL,
    CONF_START_DELAY,
    CONF_STOP_DELAY,
    CONF_BATTERY_ENTITY,
    CONF_BATTERY_INVERT,
    CONF_SURPLUS_ENTITY,
    CONF_SURPLUS_INVERT,
    CONF_SURPLUS_MAX_CURRENT,
    CONF_SURPLUS_TYPE,
    DEFAULT_ADJUST_INTERVAL,
    DEFAULT_START_DELAY,
    DEFAULT_STOP_DELAY,
    MAX_CURRENT,
    MIN_CURRENT,
    SURPLUS_EXCESS,
    SURPLUS_GRID_EXPORT,
    SURPLUS_SETTLE_SECONDS,
    SURPLUS_START_COOLDOWN,
    SURPLUS_STOP_COOLDOWN,
    SURPLUS_TICK_SECONDS,
)
from .duosida_ev import ChargerState

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from .coordinator import DuosidaCoordinator

_LOGGER = logging.getLogger(__name__)

# Status values of ``sensor.duosida_surplus_status`` (translated in the UI).
STATUS_OFF = "off"
STATUS_NO_SENSOR = "no_sensor"
STATUS_SENSOR_UNAVAILABLE = "sensor_unavailable"
STATUS_CHARGER_UNAVAILABLE = "charger_unavailable"
STATUS_NO_CAR = "no_car"
STATUS_NOT_READY = "not_ready"
STATUS_LOW = "low_surplus"
STATUS_STARTING = "starting_soon"
STATUS_CHARGING = "charging"
STATUS_STOPPING = "stopping_soon"
STATUS_COOLDOWN = "cooldown"
STATUSES = [
    STATUS_OFF,
    STATUS_NO_SENSOR,
    STATUS_SENSOR_UNAVAILABLE,
    STATUS_CHARGER_UNAVAILABLE,
    STATUS_NO_CAR,
    STATUS_NOT_READY,
    STATUS_LOW,
    STATUS_STARTING,
    STATUS_CHARGING,
    STATUS_STOPPING,
    STATUS_COOLDOWN,
]

# The car says it is full / paused, or the charger is out of order: do not
# start a session on a surplus.
_NO_START = frozenset(
    {
        ChargerState.UNAVAILABLE,
        ChargerState.FAULTED,
        ChargerState.RESERVED,
    }
)


# Plugged in, not charging: restart only if the surplus controller stopped it.
_RESTART_STATES = frozenset({ChargerState.SUSPENDED_EV, ChargerState.FINISHING})


def amps_for(power_w: float, volts: float, limit: int) -> tuple[int, int]:
    """Whole amps the power allows, and that value kept between 6 A and ``limit``.

    The first number may be below 6 A (not enough to charge at all).
    """
    raw = math.floor(power_w / volts) if volts > 0 else 0
    return raw, max(MIN_CURRENT, min(limit, raw))


class SurplusController:
    """Reads the surplus sensor and drives the charger."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, coordinator: DuosidaCoordinator
    ) -> None:
        """Read the options; nothing runs until :meth:`async_start`."""
        self.hass = hass
        self._entry = entry
        self._coordinator = coordinator
        # Set by the entities (and restored by them after a restart).
        self.adjust_enabled = False
        self.auto_enabled = False
        self.offset = 0.0
        self._unsub: CALLBACK_TYPE | None = None
        self._unsub_sensor: CALLBACK_TYPE | None = None
        self._load_options(entry.options)

        # What the sensors show.
        self.status = STATUS_OFF
        self.available_w: float | None = None
        self.target_amps: int | None = None
        self.seconds_left: int | None = None

        self._samples: deque[tuple[float, float]] = deque()
        self._start_since: float | None = None
        self._low_since: float | None = None
        self._cooldown_until = 0.0
        self._last_write = -1000.0
        # After a change of current the meter and the charger report the new
        # power at different moments: readings taken before this time are not
        # used, or the same watts would be counted twice (and the current swings).
        self._settle_until = 0.0
        self._stopped_by_us = False
        self._busy = False

    def _load_options(self, options: Any) -> None:
        self.entity_id: str | None = options.get(CONF_SURPLUS_ENTITY) or None
        self.kind: str = options.get(CONF_SURPLUS_TYPE, SURPLUS_GRID_EXPORT)
        self.invert: bool = bool(options.get(CONF_SURPLUS_INVERT, False))
        # Optional home battery power. What the battery gives out is not solar
        # surplus, so it is taken off. What it takes in is available for the car;
        # the offset is how much of it the battery should keep.
        self.battery_entity: str | None = options.get(CONF_BATTERY_ENTITY) or None
        self.battery_invert: bool = bool(options.get(CONF_BATTERY_INVERT, False))
        self.battery_w: float = 0.0
        self.start_delay = float(options.get(CONF_START_DELAY, DEFAULT_START_DELAY))
        self.stop_delay = float(options.get(CONF_STOP_DELAY, DEFAULT_STOP_DELAY))
        self.max_amps = max(
            MIN_CURRENT, min(MAX_CURRENT, int(options.get(CONF_SURPLUS_MAX_CURRENT, MAX_CURRENT)))
        )

        interval = str(options.get(CONF_ADJUST_INTERVAL, DEFAULT_ADJUST_INTERVAL))
        self.on_change = interval == ADJUST_ON_CHANGE
        # Minimum time between two changes of the charger's current, and the
        # window the readings are averaged over (none when following each change).
        self.adjust_gap = float(ADJUST_FLOOR_SECONDS if self.on_change else interval)
        self.window = 0.0 if self.on_change else self.adjust_gap
        # Never longer than the user's own minimum time between two changes.
        self.settle = min(float(SURPLUS_SETTLE_SECONDS), self.adjust_gap)

    # ------------------------------------------------------------- lifecycle

    def _now(self) -> float:
        return time.monotonic()

    def apply_options(self, options: Any) -> None:
        """Take new options without a reload; the charger's session stays open."""
        self.async_stop()
        self._load_options(options)
        self.async_start()
        self.settings_changed()

    def async_start(self) -> None:
        """Begin following the sensor."""
        self._unsub = async_track_time_interval(
            self.hass, self._async_interval, timedelta(seconds=SURPLUS_TICK_SECONDS)
        )
        if self.on_change and self.entity_id:
            self._unsub_sensor = async_track_state_change_event(
                self.hass, [self.entity_id], self._async_sensor_changed
            )

    def async_stop(self) -> None:
        """Stop following the sensor."""
        if self._unsub is not None:
            self._unsub()
            self._unsub = None
        if self._unsub_sensor is not None:
            self._unsub_sensor()
            self._unsub_sensor = None

    async def _async_sensor_changed(self, _event: Any) -> None:
        await self.async_tick()

    async def _async_interval(self, _now: Any) -> None:
        await self.async_tick()

    def settings_changed(self) -> None:
        """A switch or the offset changed: re-evaluate right away."""
        self._samples.clear()
        self._start_since = None
        self._low_since = None
        self._entry.async_create_background_task(
            self.hass, self.async_tick(), name="duosida surplus"
        )

    # --------------------------------------------------------------- reading

    def _read_sensor_w(self, entity_id: str | None = None, invert: bool | None = None) -> float | None:
        entity_id = entity_id or self.entity_id
        if not entity_id:
            return None
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", ""):
            return None
        try:
            value = float(state.state)
        except ValueError:
            return None
        unit = state.attributes.get("unit_of_measurement")
        if unit == "kW":
            value *= 1000
        elif unit == "MW":
            value *= 1_000_000
        return -value if (self.invert if invert is None else invert) else value

    # ------------------------------------------------------------------ tick

    async def async_tick(self) -> None:
        """One decision round; safe to call at any time."""
        if self._busy:
            return
        self._busy = True
        try:
            await self._async_decide()
        except HomeAssistantError as err:
            _LOGGER.warning("Surplus charging: the charger refused a command: %s", err)
            self._cooldown_until = self._now() + 60
        finally:
            self._busy = False
            self._coordinator.async_update_listeners()

    def _set(self, status: str, *, seconds: float | None = None) -> None:
        self.status = status
        self.seconds_left = None if seconds is None else max(0, math.ceil(seconds))

    async def _async_decide(self) -> None:
        now = self._now()
        coordinator = self._coordinator
        data = coordinator.data
        self.target_amps = None
        self.seconds_left = None

        if not (self.adjust_enabled or self.auto_enabled):
            self.available_w = None
            self._samples.clear()
            self._start_since = self._low_since = None
            self._set(STATUS_OFF)
            return
        if not self.entity_id:
            self.available_w = None
            self._set(STATUS_NO_SENSOR)
            return
        if data is None or not data.connected or data.status is None:
            self._samples.clear()
            self._start_since = self._low_since = None
            self._set(STATUS_CHARGER_UNAVAILABLE)
            return

        if now < self._settle_until and data.state is ChargerState.CHARGING:
            # Our own change of current is still showing up in the readings.
            self._set(STATUS_CHARGING)
            return

        raw = self._read_sensor_w()
        if raw is None:
            # Hold the last settings: a sensor blip must not stop a session.
            self._set(STATUS_SENSOR_UNAVAILABLE)
            return

        state = data.state
        charging = state is ChargerState.CHARGING
        status = data.status
        sensor_w = raw
        if self.kind == SURPLUS_GRID_EXPORT and charging:
            raw += status.power or 0.0
        # Battery discharge is not solar surplus (taken off), battery charging is
        # available for the car (added). A missing reading counts as 0.
        self.battery_w = 0.0
        if self.battery_entity:
            reading = self._read_sensor_w(self.battery_entity, False)
            if reading is not None:
                # Normalised: positive = discharging, negative = charging.
                self.battery_w = -reading if self.battery_invert else reading
        available = raw - self.battery_w - self.offset
        self._samples.append((now, available))
        while len(self._samples) > 1 and now - self._samples[0][0] > self.window:
            self._samples.popleft()
        self.available_w = round(available)

        # Be careful both ways: use the lower of the average and the newest value.
        average = sum(value for _, value in self._samples) / len(self._samples)
        smooth = min(average, available)
        volts = status.voltage if status.voltage and status.voltage > 100 else 230.0
        raw_amps, target = amps_for(smooth, volts, self.max_amps)
        self.target_amps = target if raw_amps >= MIN_CURRENT else None
        _LOGGER.debug(
            "Surplus: sensor %.0f W + charger %.0f W - battery %.0f W - offset %.0f W = %.0f W "
            "(smoothed %.0f W at %.0f V) -> %s A, charger limit %s A, state %s",
            sensor_w,
            (status.power or 0.0) if (self.kind == SURPLUS_GRID_EXPORT and charging) else 0.0,
            self.battery_w,
            self.offset,
            available,
            smooth,
            volts,
            raw_amps,
            coordinator.max_current,
            state,
        )

        if not status.vehicle_connected:
            self._stopped_by_us = False

        if charging:
            await self._async_while_charging(now, raw_amps, target)
        else:
            await self._async_while_idle(now, raw_amps, target, state)

    async def _async_while_charging(self, now: float, raw_amps: int, target: int) -> None:
        coordinator = self._coordinator
        self._start_since = None
        too_low = raw_amps < MIN_CURRENT

        if self.adjust_enabled and (
            coordinator.max_current != target and now - self._last_write >= self.adjust_gap - 1
        ):
            await coordinator.async_set_max_current(target)
            self._last_write = now
            self._settle_until = now + self.settle
            self._samples.clear()

        if self.auto_enabled and too_low:
            if self._low_since is None:
                self._low_since = now
            waited = now - self._low_since
            if waited >= self.stop_delay:
                _LOGGER.info("Surplus too low for %s s: stopping the charge", int(waited))
                await coordinator.async_stop_charging()
                self._stopped_by_us = True
                self._cooldown_until = now + SURPLUS_STOP_COOLDOWN
                self._low_since = None
                self._set(STATUS_COOLDOWN)
                return
            self._set(STATUS_STOPPING, seconds=self.stop_delay - waited)
            return
        self._low_since = None
        self._set(STATUS_CHARGING)

    async def _async_while_idle(
        self, now: float, raw_amps: int, target: int, state: ChargerState | None
    ) -> None:
        coordinator = self._coordinator
        self._low_since = None
        if not self.auto_enabled:
            # Only adjusting: nothing to do until a session runs.
            self._start_since = None
            self._set(STATUS_LOW if raw_amps < MIN_CURRENT else STATUS_NOT_READY)
            return
        status = coordinator.data.status
        if not status.vehicle_connected:
            self._start_since = None
            self._set(STATUS_NO_CAR)
            return
        # After our own stop the charger shows "Suspended" or "Finishing" with the
        # car still plugged: starting again is expected then. The same states
        # without our stop mean the car is full or paused: leave it.
        if state in _NO_START:
            blocked = True
        elif state in _RESTART_STATES:
            blocked = not self._stopped_by_us
        else:
            blocked = False
        if blocked:
            self._start_since = None
            self._set(STATUS_NOT_READY)
            return
        if raw_amps < MIN_CURRENT:
            self._start_since = None
            self._set(STATUS_LOW)
            return
        if now < self._cooldown_until:
            self._start_since = None
            self._set(STATUS_COOLDOWN, seconds=self._cooldown_until - now)
            return
        if self._start_since is None:
            self._start_since = now
        waited = now - self._start_since
        if waited < self.start_delay:
            self._set(STATUS_STARTING, seconds=self.start_delay - waited)
            return
        _LOGGER.info("Surplus enough for %s s: starting the charge at %s A", int(waited), target)
        if self.adjust_enabled:
            await coordinator.async_set_max_current(target)
            self._last_write = now
        await coordinator.async_start_charging()
        self._settle_until = now + self.settle * 2
        self._samples.clear()
        self._start_since = None
        self._stopped_by_us = False
        self._cooldown_until = now + SURPLUS_START_COOLDOWN
        self._set(STATUS_CHARGING)
