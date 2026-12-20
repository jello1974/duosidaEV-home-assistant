"""Solar surplus charging: sensor in, charger commands out."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.duosida.const import (
    CONF_ADJUST_INTERVAL,
    CONF_START_DELAY,
    CONF_STOP_DELAY,
    CONF_SURPLUS_ENTITY,
    CONF_SURPLUS_INVERT,
    CONF_SURPLUS_MAX_CURRENT,
    CONF_SURPLUS_TYPE,
    DOMAIN,
    SURPLUS_EXCESS,
)
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .fake_charger import MESSAGES, FakeCharger
from .test_integration import settle, state

SENSOR = "sensor.grid_export"


class Clock:
    """A controllable monotonic clock."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


async def prepare(hass, entry: MockConfigEntry, charger: FakeCharger, status: str, **options):
    """Set up with surplus options; return controller, clock and command mocks."""
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry,
        options={CONF_SURPLUS_ENTITY: SENSOR, CONF_START_DELAY: 60, CONF_STOP_DELAY: 300, **options},
    )
    charger.after_boot = (MESSAGES[status],)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await settle(hass)
    coordinator = entry.runtime_data
    controller = coordinator.surplus
    clock = Clock()
    controller._now = clock
    mocks = {
        "set": AsyncMock(),
        "start": AsyncMock(),
        "stop": AsyncMock(),
    }
    patches = [
        patch.object(coordinator, "async_set_max_current", mocks["set"]),
        patch.object(coordinator, "async_start_charging", mocks["start"]),
        patch.object(coordinator, "async_stop_charging", mocks["stop"]),
    ]
    for p in patches:
        p.start()
    return controller, clock, mocks, patches


def stop_patches(patches) -> None:
    for p in patches:
        p.stop()


async def test_adjust_adds_back_the_charger_draw_and_uses_the_offset(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Charging at 3322.8 W / 219.6 V; 1000 W still exported -> 4322.8 W -> 19 A."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_charging")
    try:
        hass.states.async_set(SENSOR, "1000", {"unit_of_measurement": "W"})
        controller.adjust_enabled = True
        await controller.async_tick()
        assert controller.available_w == 4323
        mocks["set"].assert_awaited_once_with(19)
        assert state(hass, "sensor.duosida_surplus_available") == "4323"
        assert state(hass, "sensor.duosida_surplus_status") == "charging"

        # An offset of 500 W keeps that much back: 3822.8 W -> 17 A (after the 30 s pause).
        controller.offset = 500
        controller._samples.clear()
        clock.now += 31
        await controller.async_tick()
        mocks["set"].assert_awaited_with(17)
    finally:
        stop_patches(patches)


async def test_kw_unit_and_inverted_sign(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """-2.0 kW with the sign inverted is 2000 W exported (plus the charger's own draw)."""
    controller, _, mocks, patches = await prepare(
        hass, entry, charger, "status_charging", **{CONF_SURPLUS_INVERT: True}
    )
    try:
        hass.states.async_set(SENSOR, "-2.0", {"unit_of_measurement": "kW"})
        controller.adjust_enabled = True
        await controller.async_tick()
        assert controller.available_w == round(2000 + 3322.8)
    finally:
        stop_patches(patches)


async def test_excess_type_does_not_add_the_charger_back(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """With "free power" the sensor value is used as it is."""
    controller, _, mocks, patches = await prepare(
        hass, entry, charger, "status_charging", **{CONF_SURPLUS_TYPE: SURPLUS_EXCESS}
    )
    try:
        hass.states.async_set(SENSOR, "2900", {"unit_of_measurement": "W"})
        controller.adjust_enabled = True
        await controller.async_tick()
        assert controller.available_w == 2900
        mocks["set"].assert_awaited_once_with(13)  # 2900 / 219.6
    finally:
        stop_patches(patches)


async def test_current_is_limited_to_the_configured_maximum(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """A big surplus never asks for more than the limit."""
    controller, _, mocks, patches = await prepare(
        hass, entry, charger, "status_charging", **{CONF_SURPLUS_MAX_CURRENT: 10}
    )
    try:
        hass.states.async_set(SENSOR, "9000", {"unit_of_measurement": "W"})
        controller.adjust_enabled = True
        await controller.async_tick()
        mocks["set"].assert_awaited_once_with(10)
    finally:
        stop_patches(patches)


async def test_stops_only_after_the_delay_and_not_on_a_sensor_blip(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Too little power: count down, hold on a blip, stop when the time is up."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_charging")
    try:
        controller.auto_enabled = True
        controller.adjust_enabled = True
        # 3000 W imported: 322.8 W is left even with the charger's draw added back.
        hass.states.async_set(SENSOR, "-3000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert controller.status == "stopping_soon"
        assert controller.seconds_left == 300
        mocks["stop"].assert_not_awaited()
        # A short pause at 6 A was requested instead of staying at the old current.
        mocks["set"].assert_awaited_once_with(6)

        clock.now += 200
        hass.states.async_set(SENSOR, "unavailable")
        await controller.async_tick()
        assert controller.status == "sensor_unavailable"
        mocks["stop"].assert_not_awaited()

        clock.now += 50
        hass.states.async_set(SENSOR, "-3000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert controller.status == "stopping_soon"
        mocks["stop"].assert_not_awaited()

        clock.now += 301
        await controller.async_tick()
        mocks["stop"].assert_awaited_once()
        assert controller.status == "cooldown"
    finally:
        stop_patches(patches)


async def test_recovering_surplus_cancels_the_stop(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """If the sun comes back before the delay ends nothing is stopped."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_charging")
    try:
        controller.auto_enabled = True
        hass.states.async_set(SENSOR, "-3000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        clock.now += 200
        hass.states.async_set(SENSOR, "3000", {"unit_of_measurement": "W"})
        controller._samples.clear()
        await controller.async_tick()
        assert controller.status == "charging"
        clock.now += 400
        await controller.async_tick()
        mocks["stop"].assert_not_awaited()
    finally:
        stop_patches(patches)


async def test_starts_after_the_delay_when_the_car_is_ready(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Plugged in, not charging, 4 kW free for a minute: set the current and start."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_finishing")
    try:
        controller.auto_enabled = True
        controller.adjust_enabled = True
        controller._stopped_by_us = True  # our own earlier stop leaves "Finishing"
        hass.states.async_set(SENSOR, "4000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert controller.status == "starting_soon"
        mocks["start"].assert_not_awaited()

        clock.now += 61
        await controller.async_tick()
        volts = entry.runtime_data.data.status.voltage
        mocks["set"].assert_awaited_once_with(int(4000 // volts))
        mocks["start"].assert_awaited_once()

        # Right after: no second start, just the cool-down.
        clock.now += 15
        await controller.async_tick()
        mocks["start"].assert_awaited_once()
    finally:
        stop_patches(patches)


async def test_does_not_start_a_finished_session_it_did_not_stop(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """"Finishing" with the car full is not a reason to start again."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_finishing")
    try:
        controller.auto_enabled = True
        hass.states.async_set(SENSOR, "4000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        clock.now += 600
        await controller.async_tick()
        assert controller.status == "not_ready"
        mocks["start"].assert_not_awaited()
    finally:
        stop_patches(patches)


async def test_no_start_without_a_car_or_with_a_paused_car(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """No car: wait. A car that paused itself (full): leave it."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_available")
    try:
        controller.auto_enabled = True
        hass.states.async_set(SENSOR, "4000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert controller.status == "no_car"
        mocks["start"].assert_not_awaited()
    finally:
        stop_patches(patches)


async def test_nothing_happens_while_switched_off_or_without_a_sensor(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Both switches off: no commands, status off. Enabled but no sensor: says so."""
    controller, _, mocks, patches = await prepare(hass, entry, charger, "status_charging")
    try:
        hass.states.async_set(SENSOR, "5000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert controller.status == "off"
        mocks["set"].assert_not_awaited()

        controller.adjust_enabled = True
        controller.entity_id = None
        await controller.async_tick()
        assert controller.status == "no_sensor"
        mocks["set"].assert_not_awaited()
    finally:
        stop_patches(patches)


async def test_switches_and_offset_entities_drive_the_controller(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """The dashboard entities flip the controller's settings."""
    await prepare(hass, entry, charger, "status_available")
    controller = entry.runtime_data.surplus
    assert state(hass, "switch.duosida_surplus_adjust_current") == "off"
    assert state(hass, "switch.duosida_surplus_start_stop") == "off"

    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.duosida_surplus_adjust_current"}, blocking=True
    )
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.duosida_surplus_offset", "value": 300}, blocking=True
    )
    assert controller.adjust_enabled is True
    assert controller.offset == 300
    assert state(hass, "number.duosida_surplus_offset") == "300.0"
    assert state(hass, "switch.duosida_surplus_adjust_current") == "on"


async def test_options_flow_saves_the_settings(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The options form stores the sensor and timings."""
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    with patch("custom_components.duosida.async_setup_entry", return_value=True):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            {
                CONF_SURPLUS_ENTITY: SENSOR,
                CONF_SURPLUS_TYPE: "grid_export",
                CONF_SURPLUS_INVERT: True,
                CONF_START_DELAY: 120,
                CONF_STOP_DELAY: 600,
                CONF_SURPLUS_MAX_CURRENT: 16,
            },
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_SURPLUS_ENTITY] == SENSOR
    assert entry.options[CONF_SURPLUS_INVERT] is True
    assert entry.options[CONF_STOP_DELAY] == 600


async def test_restarts_from_suspended_only_after_its_own_stop(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """"Suspended" after our stop is restarted; the same state on its own is left alone."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_suspended_ev")
    try:
        controller.auto_enabled = True
        hass.states.async_set(SENSOR, "4000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        clock.now += 120
        await controller.async_tick()
        assert controller.status == "not_ready"
        mocks["start"].assert_not_awaited()

        controller._stopped_by_us = True
        await controller.async_tick()
        assert controller.status == "starting_soon"
        clock.now += 61
        await controller.async_tick()
        mocks["start"].assert_awaited_once()
    finally:
        stop_patches(patches)


async def test_change_interval_is_respected(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """With 60 s the current is not touched again after 31 s, but is after 60 s."""
    controller, clock, mocks, patches = await prepare(
        hass, entry, charger, "status_charging", **{CONF_ADJUST_INTERVAL: "60"}
    )
    try:
        controller.adjust_enabled = True
        hass.states.async_set(SENSOR, "1000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert mocks["set"].await_count == 1

        hass.states.async_set(SENSOR, "-1000", {"unit_of_measurement": "W"})
        clock.now += 31
        await controller.async_tick()
        assert mocks["set"].await_count == 1

        clock.now += 30
        await controller.async_tick()
        assert mocks["set"].await_count == 2
    finally:
        stop_patches(patches)


async def test_on_change_follows_every_sensor_update(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """"On change": a new sensor value is acted on at once, with a 5 s floor."""
    controller, clock, mocks, patches = await prepare(
        hass, entry, charger, "status_charging", **{CONF_ADJUST_INTERVAL: "on_change"}
    )
    try:
        controller.adjust_enabled = True
        hass.states.async_set(SENSOR, "1000", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        assert mocks["set"].await_count == 1
        first = mocks["set"].await_args.args[0]

        hass.states.async_set(SENSOR, "2000", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        assert mocks["set"].await_count == 1  # inside the 5 s floor

        clock.now += 6
        hass.states.async_set(SENSOR, "2500", {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        assert mocks["set"].await_count == 2
        assert mocks["set"].await_args.args[0] > first
    finally:
        stop_patches(patches)


async def test_readings_right_after_a_change_are_not_used(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """A late meter must not make the same watts count twice and swing the current."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_charging")
    try:
        controller.adjust_enabled = True
        hass.states.async_set(SENSOR, "2500", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert mocks["set"].await_count == 1
        assert controller._settle_until > clock.now
        # Still inside the settle time: a new reading changes nothing.
        clock.now += 5
        hass.states.async_set(SENSOR, "4000", {"unit_of_measurement": "W"})
        await controller.async_tick()
        assert mocks["set"].await_count == 1
        # After it the controller acts again.
        clock.now += 40
        await controller.async_tick()
        assert mocks["set"].await_count == 2
    finally:
        stop_patches(patches)


async def test_battery_discharge_is_not_counted_as_surplus(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Battery discharge is taken off the surplus, battery charging is added."""
    controller, clock, mocks, patches = await prepare(hass, entry, charger, "status_charging")
    try:
        controller.adjust_enabled = True
        hass.states.async_set(SENSOR, "2500", {"unit_of_measurement": "W"})
        await controller.async_tick()
        plain = controller.available_w
        assert controller.battery_w == 0

        controller.battery_entity = "sensor.battery_power"
        controller.battery_invert = False
        hass.states.async_set("sensor.battery_power", "0.6", {"unit_of_measurement": "kW"})
        clock.now += 40
        await controller.async_tick()
        assert controller.battery_w == 600
        assert controller.available_w == plain - 600

        # Sign the other way round: positive means charging, so this is a discharge.
        controller.battery_invert = True
        hass.states.async_set("sensor.battery_power", "-600", {"unit_of_measurement": "W"})
        clock.now += 40
        await controller.async_tick()
        assert controller.battery_w == 600

        # Power going into the battery is available for the car (the offset
        # says how much of it the battery keeps).
        hass.states.async_set("sensor.battery_power", "600", {"unit_of_measurement": "W"})
        clock.now += 40
        await controller.async_tick()
        assert controller.battery_w == -600
        assert controller.available_w == plain + 600
    finally:
        stop_patches(patches)
