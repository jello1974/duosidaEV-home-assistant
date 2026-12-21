"""Run the integration against a fake charger that speaks the real protocol."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock, patch

from custom_components.duosida.duosida_ev import ChargerConfiguration, DuosidaClient
from custom_components.duosida.duosida_ev.protocol import Action
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.duosida.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util

from .fake_charger import DEVICE_ID, MESSAGES, FakeCharger, status_body


async def settle(hass: HomeAssistant) -> None:
    """Let pushed messages reach the entities."""
    await asyncio.sleep(0.05)
    await hass.async_block_till_done(wait_background_tasks=True)


async def setup_entry(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger, status: str
) -> None:
    """Set the entry up with a status already waiting on the first connection."""
    charger.after_boot = (MESSAGES[status],)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await settle(hass)
    assert entry.state is ConfigEntryState.LOADED


def state(hass: HomeAssistant, entity_id: str) -> str:
    """The state string of an entity."""
    found = hass.states.get(entity_id)
    assert found is not None, entity_id
    return found.state


async def test_entities_show_the_charging_status(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Values from a real captured status push reach the old entity ids."""
    await setup_entry(hass, entry, charger, "status_charging")

    assert state(hass, "sensor.duosida_status") == "Charging"
    assert float(state(hass, "sensor.duosida_voltage")) == pytest.approx(219.6, abs=0.01)
    assert float(state(hass, "sensor.duosida_current")) == pytest.approx(15.13, abs=0.01)
    assert float(state(hass, "sensor.duosida_power")) == pytest.approx(3322.8, abs=0.1)
    assert float(state(hass, "sensor.duosida_accenergy")) == pytest.approx(26.8075, abs=1e-3)
    assert float(state(hass, "sensor.duosida_accenergy2")) == pytest.approx(1.1358, abs=1e-3)
    assert float(state(hass, "sensor.duosida_station_temp")) == 29.0
    assert state(hass, "sensor.duosida_todayconsumption") == "0.0"
    assert state(hass, "binary_sensor.duosida_vehicle_connected") == "on"
    assert state(hass, "switch.duosida_charging") == "on"
    # Read back in the background from the (fake) charger's configuration.
    assert float(state(hass, "sensor.duosida_maxcurrent")) == 16
    assert float(state(hass, "number.duosida_set_maximal_current")) == 16
    assert state(hass, "sensor.duosida_charge_point_model") == "DUOSIDA Mode3@32A"
    assert state(hass, "sensor.duosida_charge_point_serial_number") == DEVICE_ID


async def test_entity_ids_and_unique_ids_match_the_cloud_version(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Automations and history written for the cloud version keep working."""
    await setup_entry(hass, entry, charger, "status_available")
    registry = er.async_get(hass)
    expected = {
        ("sensor", "Duosida status"): "sensor.duosida_status",
        ("sensor", "Duosida Power"): "sensor.duosida_power",
        ("sensor", "Duosida maxCurrent"): "sensor.duosida_maxcurrent",
        ("sensor", "Duosida accEnergy2"): "sensor.duosida_accenergy2",
        ("number", "Duosida set maximal current"): "number.duosida_set_maximal_current",
        ("button", "Duosida start_stop_charging"): "button.duosida_start_stop_charging",
        ("switch", "Duosida directWorkMode"): "switch.duosida_directworkmode",
    }
    for (domain, name), entity_id in expected.items():
        assert registry.async_get_entity_id(domain, DOMAIN, f"{DEVICE_ID}-{name}") == entity_id


async def test_pushes_update_without_polling(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """A new status and a StatusNotification show up at once; the newer wins."""
    await setup_entry(hass, entry, charger, "status_charging")
    assert state(hass, "sensor.duosida_status") == "Charging"

    charger.push(MESSAGES["status_available"])
    await settle(hass)
    assert state(hass, "sensor.duosida_status") == "Available"
    assert float(state(hass, "sensor.duosida_power")) == 0
    assert state(hass, "binary_sensor.duosida_vehicle_connected") == "off"
    assert state(hass, "switch.duosida_charging") == "off"

    # The notification is newer than the last periodic status.
    charger.push(MESSAGES["status_notification_preparing"])
    await settle(hass)
    assert state(hass, "sensor.duosida_status") == "Preparing"
    assert state(hass, "switch.duosida_charging") == "on"

    charger.push(MESSAGES["status_suspended_ev"])
    await settle(hass)
    assert state(hass, "sensor.duosida_status") == "SuspendedEV"
    assert state(hass, "switch.duosida_charging") == "off"


async def test_set_max_current_from_number_and_service(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """The number and the old service both write VendorMaxWorkCurrent."""
    await setup_entry(hass, entry, charger, "status_charging")

    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.duosida_set_maximal_current", "value": 12},
        blocking=True,
    )
    request = await charger.expect(Action.CHANGE_CONFIGURATION.request)
    assert b"VendorMaxWorkCurrent" in request.body
    assert request.body.endswith(b"12") or b"12" in request.body
    assert float(state(hass, "number.duosida_set_maximal_current")) == 12
    assert float(state(hass, "sensor.duosida_maxcurrent")) == 12

    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, DEVICE_ID)})
    assert device is not None
    # The forum automations compute out-of-range values; they are clamped.
    await hass.services.async_call(
        DOMAIN,
        "set_device_charging_power",
        {"device_id": device.id, "value": 40},
        blocking=True,
    )
    assert float(state(hass, "sensor.duosida_maxcurrent")) == 32
    await hass.services.async_call(
        DOMAIN,
        "set_device_charging_power",
        {"device_id": device.id, "value": 2.2},
        blocking=True,
    )
    assert float(state(hass, "sensor.duosida_maxcurrent")) == 6


async def test_service_rejects_unknown_device(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """A device that is not a loaded Duosida charger is a validation error."""
    await setup_entry(hass, entry, charger, "status_available")
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "set_device_charging_power",
            {"device_id": "nope", "value": 10},
            blocking=True,
        )


async def test_rejected_command_raises_and_keeps_state(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """If the charger says no, the user sees an error and the value stays."""
    await setup_entry(hass, entry, charger, "status_charging")
    charger.answers[Action.CHANGE_CONFIGURATION.request] = lambda f: status_body(1)

    with pytest.raises(HomeAssistantError, match="did not accept"):
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": "number.duosida_set_maximal_current", "value": 10},
            blocking=True,
        )
    assert float(state(hass, "number.duosida_set_maximal_current")) == 16


async def test_start_stop_button_and_charging_switch(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """The button toggles like the cloud one; the switch starts and stops."""
    await setup_entry(hass, entry, charger, "status_charging")

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.duosida_start_stop_charging"}, blocking=True
    )
    await charger.expect(Action.REMOTE_STOP_TRANSACTION.request)

    charger.push(MESSAGES["status_available"])
    await settle(hass)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.duosida_start_stop_charging"}, blocking=True
    )
    await charger.expect(Action.REMOTE_START_TRANSACTION.request)

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.duosida_charging"}, blocking=True
    )
    await charger.expect(Action.REMOTE_STOP_TRANSACTION.request)
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.duosida_charging"}, blocking=True
    )
    await charger.expect(Action.REMOTE_START_TRANSACTION.request)


async def test_setting_switch_writes_and_is_assumed(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Write-only settings show what was last written."""
    await setup_entry(hass, entry, charger, "status_available")
    # Both are read from the charger's settings (the captured ones say direct
    # work mode on, stop on disconnect off). Never "unknown": the UI would
    # draw two buttons instead of a toggle.
    assert state(hass, "switch.duosida_directworkmode") == "on"
    assert state(hass, "switch.duosida_stoptranonevsidediscon") == "off"
    # No assumed_state either.
    for entity_id in ("switch.duosida_directworkmode", "switch.duosida_stoptranonevsidediscon"):
        assert "assumed_state" not in hass.states.get(entity_id).attributes

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.duosida_directworkmode"}, blocking=True
    )
    request = await charger.expect(Action.CHANGE_CONFIGURATION.request)
    assert b"VendorDirectWorkMode" in request.body
    assert state(hass, "switch.duosida_directworkmode") == "off"

    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.duosida_stoptranonevsidediscon"}, blocking=True
    )
    request = await charger.expect(Action.CHANGE_CONFIGURATION.request)
    assert b"StopTransactionOnEVSideDisconnect" in request.body
    assert state(hass, "switch.duosida_stoptranonevsidediscon") == "off"


async def test_direct_work_mode_follows_the_charger(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Settings field 10 drives the switch, also when changed in the Duosida app."""
    direct = "switch.duosida_directworkmode"
    stop = "switch.duosida_stoptranonevsidediscon"
    read = AsyncMock(return_value=ChargerConfiguration(raw={3: 12.0, 10: 0, 28: 1}))
    with patch.object(DuosidaClient, "get_configuration", read):
        await setup_entry(hass, entry, charger, "status_available")
        assert (state(hass, direct), state(hass, stop)) == ("off", "on")
        assert float(state(hass, "sensor.duosida_maxcurrent")) == 12

        # Changed in the app while HA was away: the next read shows it.
        read.return_value = ChargerConfiguration(raw={3: 12.0, 10: 1, 28: 0})
        await entry.runtime_data._async_read_configuration()
        await settle(hass)
        assert (state(hass, direct), state(hass, stop)) == ("on", "off")

        # A value we do not understand leaves the last known one in place.
        read.return_value = ChargerConfiguration(raw={3: 12.0, 10: 7, 28: 9})
        await entry.runtime_data._async_read_configuration()
        await settle(hass)
        assert (state(hass, direct), state(hass, stop)) == ("on", "off")


async def test_disabled_by_default_entities(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Unverified or optional entities are registered but disabled."""
    await setup_entry(hass, entry, charger, "status_available")
    registry = er.async_get(hass)
    # Display brightness is not offered at all (the charger rejects it locally).
    assert registry.async_get_entity_id("select", DOMAIN, f"{DEVICE_ID}-Duosida set display brightness") is None
    # levelDetection is not offered at all: the charger rejects it locally.
    assert registry.async_get_entity_id("switch", DOMAIN, f"{DEVICE_ID}-Duosida levelDetection") is None
    for domain, name in (
        ("sensor", "Duosida CP voltage"),
    ):
        entity_id = registry.async_get_entity_id(domain, DOMAIN, f"{DEVICE_ID}-{name}")
        assert entity_id is not None, name
        reg = registry.async_get(entity_id)
        assert reg is not None and reg.disabled_by is er.RegistryEntryDisabler.INTEGRATION


async def test_entities_the_local_version_lacks_are_disabled(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Leftovers from the cloud version are disabled, not left "unavailable"."""
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    leftovers = [
        registry.async_get_or_create(
            domain, DOMAIN, f"{DEVICE_ID}-Duosida {name}", config_entry=entry
        )
        for domain, name in (
            ("sensor", "totalConsumption"),
            ("sensor", "current2"),
            ("switch", "levelDetection"),
            ("number", "set display brightness"),
            ("select", "set display brightness"),
        )
    ]
    # One the user disabled stays as the user left it.
    by_user = registry.async_get_or_create(
        "sensor", DOMAIN, f"{DEVICE_ID}-Duosida Voltage2", config_entry=entry,
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    await setup_entry(hass, entry, charger, "status_available")

    for leftover in leftovers:
        found = registry.async_get(leftover.entity_id)
        assert found is not None, leftover.entity_id  # history is kept
        assert found.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registry.async_get(by_user.entity_id).disabled_by is er.RegistryEntryDisabler.USER
    # What we do provide is untouched.
    status = registry.async_get("sensor.duosida_status")
    assert status is not None and status.disabled_by is None


async def test_connection_loss_and_patient_reconnect(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """A drop keeps the last values for a while, then entities go unavailable and recover."""
    await setup_entry(hass, entry, charger, "status_charging")
    coordinator = entry.runtime_data
    assert charger.connections == 1

    await charger.drop()
    await settle(hass)
    # Right after the drop the last values stay, marked as reconnecting.
    assert state(hass, "sensor.duosida_power") != "unavailable"
    attrs = hass.states.get("sensor.duosida_power").attributes
    assert attrs["connection"] == "reconnecting"

    # Too early: the coordinator waits instead of hammering the charger.
    await coordinator.async_refresh()
    await settle(hass)
    assert charger.connections == 1

    # Once the grace time is over the entities are unavailable.
    coordinator._last_up -= 1000
    await coordinator.async_refresh()
    await settle(hass)
    assert state(hass, "sensor.duosida_power") == "unavailable"
    assert state(hass, "number.duosida_set_maximal_current") == "unavailable"

    # After the wait it reconnects, and the status comes back with the boot.
    charger.after_boot = (MESSAGES["status_available"],)
    coordinator._next_attempt = 0.0
    await coordinator.async_refresh()
    await settle(hass)
    assert charger.connections == 2
    assert state(hass, "sensor.duosida_status") == "Available"
    assert state(hass, "sensor.duosida_power") == "0.0"


async def test_stale_status_is_not_shown(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """If the charger goes silent, live values become unavailable."""
    await setup_entry(hass, entry, charger, "status_charging")
    coordinator = entry.runtime_data

    later = dt_util.utcnow() + timedelta(seconds=200)
    with patch("custom_components.duosida.coordinator.dt_util.utcnow", return_value=later):
        await coordinator.async_refresh()
        await settle(hass)
        assert state(hass, "sensor.duosida_power") == "unavailable"
        assert state(hass, "binary_sensor.duosida_vehicle_connected") == "unavailable"
        # Settings and identity only need the connection.
        assert float(state(hass, "number.duosida_set_maximal_current")) == 16
        assert state(hass, "sensor.duosida_charge_point_model") == "DUOSIDA Mode3@32A"


async def test_unload_closes_the_session(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Unloading ends the TCP session gracefully."""
    await setup_entry(hass, entry, charger, "status_available")
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
    for _ in range(40):
        if charger.closures:
            break
        await asyncio.sleep(0.05)
    assert charger.closures == ["eof"]


async def test_unreachable_charger_keeps_the_entry_loaded(
    hass: HomeAssistant, socket_enabled: None
) -> None:
    """An unreachable charger must not make Home Assistant retry the setup in seconds.

    The entry loads with unavailable entities; the coordinator reconnects on its
    own, slower schedule (a busy charger stays busy while it is being hammered).
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DEVICE_ID,
        data={"host": "127.0.0.1", "port": 1, "device_id": DEVICE_ID},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert state(hass, "sensor.duosida_status") == "unavailable"
    assert entry.runtime_data._next_attempt > 0


async def test_reload_waits_before_reconnecting(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """After our session is closed the slot is given time to free up."""
    await setup_entry(hass, entry, charger, "status_available")
    assert state(hass, "sensor.duosida_status") == "Available"
    assert await hass.config_entries.async_unload(entry.entry_id)
    charger.after_boot = (MESSAGES["status_available"],)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await settle(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert state(hass, "sensor.duosida_status") == "unavailable"


async def test_options_change_does_not_reload(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Saving the surplus options keeps the charger's session."""
    await setup_entry(hass, entry, charger, "status_available")
    runtime = entry.runtime_data
    hass.config_entries.async_update_entry(entry, options={"surplus_entity": "sensor.x"})
    await hass.async_block_till_done()
    assert entry.runtime_data is runtime
    assert runtime.surplus.entity_id == "sensor.x"
    assert state(hass, "sensor.duosida_status") == "Available"


async def test_today_energy_follows_the_register(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Energy today is the register minus its value at the start of the day."""
    await setup_entry(hass, entry, charger, "status_available")
    assert float(state(hass, "sensor.duosida_todayconsumption")) == 0.0
    # The register was 29.5275 kWh at the start; the next status reads 26.8x.
    # A register that goes down is treated as a new baseline, never negative.
    charger.push(MESSAGES["status_charging"])
    await settle(hass)
    assert float(state(hass, "sensor.duosida_todayconsumption")) == 0.0
    charger.push(MESSAGES["status_finishing"])
    await settle(hass)
    assert float(state(hass, "sensor.duosida_todayconsumption")) == pytest.approx(
        26.81333 - 26.80750, abs=1e-3
    )


async def test_diagnostics_are_redacted(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """Diagnostics hide the address and the charger's id."""
    from custom_components.duosida.diagnostics import async_get_config_entry_diagnostics

    await setup_entry(hass, entry, charger, "status_charging")
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entry"]["host"] == "**REDACTED**"
    assert result["entry"]["device_id"] == "**REDACTED**"
    assert result["info"]["device_id"] == "**REDACTED**"
    assert result["status"]["state"] == "Charging"
    assert result["configuration"]["3"] == 16.0
    assert DEVICE_ID not in str(result)


async def test_dashboard_card_is_served(hass, entry) -> None:
    """The bundled card file exists and is registered with the HTTP server."""
    from custom_components.duosida import CARD_FILE, CARD_URL

    assert CARD_FILE.is_file()
    assert CARD_URL == "/duosida/duosida-card.js"
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    paths = [getattr(r, "canonical", "") for r in hass.http.app.router.resources()]
    assert CARD_URL in paths


async def test_surplus_entities_disabled_by_an_earlier_build_are_enabled_again(
    hass: HomeAssistant, entry: MockConfigEntry, charger: FakeCharger
) -> None:
    """A surplus entity left disabled by the integration is switched back on."""
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    stuck = registry.async_get_or_create(
        "switch", DOMAIN, f"{DEVICE_ID}-Duosida surplus start stop", config_entry=entry,
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )
    chosen = registry.async_get_or_create(
        "switch", DOMAIN, f"{DEVICE_ID}-Duosida surplus adjust current", config_entry=entry,
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    await setup_entry(hass, entry, charger, "status_available")
    assert registry.async_get(stuck.entity_id).disabled_by is None
    assert registry.async_get(chosen.entity_id).disabled_by is er.RegistryEntryDisabler.USER


async def test_command_reconnects_at_once_when_the_poll_is_waiting() -> None:
    """A command does not wait for the next scheduled attempt."""
    from custom_components.duosida.coordinator import DuosidaCoordinator  # noqa: PLC0415

    coordinator = AsyncMock(spec=DuosidaCoordinator)
    coordinator.client = AsyncMock()
    coordinator.client.connected = False
    connected = AsyncMock()
    coordinator._async_connect = connected

    async def command() -> None:
        return None

    await DuosidaCoordinator._async_command(coordinator, command())
    connected.assert_awaited_once_with(force=True)


async def test_card_is_loaded_whichever_comes_first(hass, entry) -> None:
    """The card is added to the frontend even if the frontend is set up later."""
    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
    from homeassistant.const import EVENT_COMPONENT_LOADED
    from homeassistant.setup import async_setup_component as setup_component

    entry.add_to_hass(hass)
    assert await setup_component(hass, "http", {})
    assert await setup_component(hass, "duosida", {})
    await hass.async_block_till_done()
    # The frontend comes after the integration (its own setup is not run here).
    hass.data[DATA_EXTRA_MODULE_URL] = set()
    hass.config.components.add("frontend")
    hass.bus.async_fire(EVENT_COMPONENT_LOADED, {"component": "frontend"})
    await hass.async_block_till_done()
    assert any("/duosida/duosida-card.js" in url for url in hass.data[DATA_EXTRA_MODULE_URL])
