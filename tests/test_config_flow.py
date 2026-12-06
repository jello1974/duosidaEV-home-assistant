"""Config flow tests: local or cloud, discovery, manual address, cloud to local, reconfigure."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from custom_components.duosida.duosida_ev import ChargerInfo, DiscoveredCharger, DuosidaConnectionError
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.duosida import async_setup_entry as REAL_SETUP_ENTRY
from custom_components.duosida.const import CONF_DEVICE_ID, CONF_MODE, DOMAIN
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_DEVICE, CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .fake_charger import DEVICE_ID

INFO = ChargerInfo(device_id=DEVICE_ID, model="DUOSIDA Mode3@32A", manufacturer="UCHEN")
FOUND = DiscoveredCharger(host="192.168.1.50", mac="aa:bb:cc:dd:ee:ff")


@pytest.fixture(autouse=True)
def no_setup():
    """Keep the flows from really connecting after the entry is created."""
    with patch("custom_components.duosida.async_setup_entry", return_value=True) as mock:
        yield mock


@pytest.fixture
def discover():
    """Patch the UDP discovery."""
    with patch(
        "custom_components.duosida.config_flow.discover_chargers",
        new=AsyncMock(return_value=[FOUND]),
    ) as mock:
        yield mock


@pytest.fixture
def identify():
    """Patch the TCP identification."""
    with patch(
        "custom_components.duosida.config_flow.identify_charger",
        new=AsyncMock(return_value=INFO),
    ) as mock:
        yield mock


async def start_local(hass: HomeAssistant) -> dict:
    """Open the flow and choose local control."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["local", "cloud"]
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "local"}
    )


async def test_user_flow_with_discovery(hass: HomeAssistant, discover, identify) -> None:
    """A discovered charger can be picked; the id becomes the unique id."""
    result = await start_local(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "local"
    # Discovery must not open TCP sessions: a charger in use has one slot.
    assert discover.await_args.kwargs["identify"] is False

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.50"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Duosida 345678"
    assert result["data"] == {
        CONF_MODE: "local",
        CONF_HOST: "192.168.1.50",
        CONF_DEVICE_ID: DEVICE_ID,
    }
    assert result["result"].unique_id == DEVICE_ID


async def test_user_flow_manual_address_after_error(hass: HomeAssistant, discover) -> None:
    """An unreachable address shows an error and can be corrected."""
    discover.return_value = []
    with patch(
        "custom_components.duosida.config_flow.identify_charger",
        new=AsyncMock(side_effect=DuosidaConnectionError("refused")),
    ):
        result = await start_local(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: "10.0.0.9"}
        )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    with patch(
        "custom_components.duosida.config_flow.identify_charger",
        new=AsyncMock(return_value=INFO),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: "10.0.0.10"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_HOST] == "10.0.0.10"


async def test_same_charger_twice_updates_the_address(
    hass: HomeAssistant, discover, identify
) -> None:
    """The same charger id on a new address is not added twice."""
    existing = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DEVICE_ID,
        data={CONF_HOST: "192.168.1.40", CONF_DEVICE_ID: DEVICE_ID},
    )
    existing.add_to_hass(hass)

    result = await start_local(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.50"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert existing.data[CONF_HOST] == "192.168.1.50"


async def test_never_opens_a_second_session_to_a_configured_host(
    hass: HomeAssistant, discover, identify
) -> None:
    """A host we already hold a session to is refused without touching it."""
    MockConfigEntry(
        domain=DOMAIN,
        unique_id=DEVICE_ID,
        data={CONF_HOST: "192.168.1.50", CONF_DEVICE_ID: DEVICE_ID},
    ).add_to_hass(hass)

    result = await start_local(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.50"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    identify.assert_not_called()


async def test_cloud_entry_is_moved_to_local_by_reconfigure(
    hass: HomeAssistant, discover, identify, no_setup
) -> None:
    """An entry created by the cloud version asks for an address and keeps its place."""
    legacy = MockConfigEntry(
        domain=DOMAIN,
        unique_id="cloud-id-1",
        title="My charger",
        data={"username": "me@example.com", "password": "secret", "device": {"id": "cloud-id-1"}},
    )
    legacy.add_to_hass(hass)

    # What the cloud version registered: unique id "<cloud id>-<name>", and a
    # device identified by the account's serial number.
    entities = er.async_get(hass)
    status = entities.async_get_or_create(
        "sensor", DOMAIN, "cloud-id-1-Duosida status", config_entry=legacy,
        suggested_object_id="duosida_status",
    )
    other = entities.async_get_or_create(
        "sensor", "other_integration", "cloud-id-1-Duosida status", suggested_object_id="foreign"
    )
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=legacy.entry_id, identifiers={(DOMAIN, "SN-OLD")}
    )

    result = await legacy.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "switch_local"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.50"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "switched_to_local"
    # The cloud login is gone; the entry now identifies the charger by its id.
    assert legacy.data == {
        CONF_MODE: "local",
        CONF_HOST: "192.168.1.50",
        CONF_DEVICE_ID: DEVICE_ID,
    }
    assert legacy.unique_id == DEVICE_ID
    # Same entity id (so history and automations survive), new unique id.
    migrated = entities.async_get("sensor.duosida_status")
    assert migrated is not None and migrated.id == status.id
    assert migrated.unique_id == f"{DEVICE_ID}-Duosida status"
    # Entities of other integrations are left alone.
    assert entities.async_get(other.entity_id).unique_id == "cloud-id-1-Duosida status"
    # The device keeps its place and now carries the charger's id.
    moved = dr.async_get(hass).async_get(device.id)
    assert moved is not None and moved.identifiers == {(DOMAIN, DEVICE_ID)}


async def test_reconfigure_changes_the_address(hass: HomeAssistant, discover, identify) -> None:
    """The address can be changed for the same charger only."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=DEVICE_ID,
        data={CONF_HOST: "192.168.1.40", CONF_DEVICE_ID: DEVICE_ID},
    )
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    identify.return_value = ChargerInfo(device_id="9999999999999999999")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.77"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "wrong_device"}

    identify.return_value = INFO
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.168.1.77"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_HOST] == "192.168.1.77"


async def test_legacy_cloud_entry_stays_cloud(hass: HomeAssistant, no_setup) -> None:
    """An entry made by the cloud-only version keeps working as a cloud entry."""
    legacy = MockConfigEntry(
        domain=DOMAIN,
        unique_id="cloud-id-1",
        data={CONF_USERNAME: "me@example.com", CONF_PASSWORD: "secret", CONF_DEVICE: {"id": 1}},
    )
    legacy.add_to_hass(hass)
    no_setup.side_effect = REAL_SETUP_ENTRY
    with patch(
        "custom_components.duosida.cloud.async_setup_entry", new=AsyncMock(return_value=True)
    ) as cloud_setup:
        assert await hass.config_entries.async_setup(legacy.entry_id)
    cloud_setup.assert_awaited_once()
    assert legacy.state is ConfigEntryState.LOADED
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)


async def test_cloud_flow_creates_a_cloud_entry(hass: HomeAssistant) -> None:
    """Choosing the cloud asks for the account and stores it with the device."""
    device = {"id": 4242, "pileName": "Garage", "chargePointSerialNumber": "SN-1"}
    fake = AsyncMock()
    fake.async_connect.return_value = True
    fake.async_discover.return_value = [device]
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "cloud"}
    )
    assert result["step_id"] == "cloud"
    with patch("custom_components.duosida.config_flow.Duosida", return_value=fake):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: "me@example.com", CONF_PASSWORD: "secret"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Garage"
    assert result["data"] == {
        CONF_MODE: "cloud",
        CONF_USERNAME: "me@example.com",
        CONF_PASSWORD: "secret",
        CONF_DEVICE: device,
    }
    assert result["result"].unique_id == "4242"


async def test_cloud_flow_errors_and_choice_of_charger(hass: HomeAssistant) -> None:
    """A wrong password says so; an account with two chargers lets you pick."""
    devices = [
        {"id": 1, "pileName": "Garage", "chargePointSerialNumber": "A"},
        {"id": 2, "pileName": "Work", "chargePointSerialNumber": "B"},
    ]
    fake = AsyncMock()
    fake.async_connect.return_value = False
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "cloud"}
    )
    with patch("custom_components.duosida.config_flow.Duosida", return_value=fake):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: "me@example.com", CONF_PASSWORD: "bad"}
        )
        assert result["errors"] == {"base": "invalid_auth"}
        fake.async_connect.return_value = True
        fake.async_discover.return_value = devices
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: "me@example.com", CONF_PASSWORD: "good"}
        )
    assert result["step_id"] == "cloud_select"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device": "Work - B"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == "2"


async def test_cloud_reauth_asks_for_the_login_again(hass: HomeAssistant) -> None:
    """A refused login is fixed by entering the account again, not an address."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="4242",
        data={CONF_MODE: "cloud", CONF_USERNAME: "me@example.com", CONF_PASSWORD: "old",
              CONF_DEVICE: {"id": 4242}},
    )
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    fake = AsyncMock()
    fake.async_connect.return_value = True
    with patch("custom_components.duosida.config_flow.Duosida", return_value=fake):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: "me@example.com", CONF_PASSWORD: "new"}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_PASSWORD] == "new"
    assert entry.data[CONF_DEVICE] == {"id": 4242}


async def test_options_flow_depends_on_the_mode(hass: HomeAssistant) -> None:
    """Cloud entries get the polling interval, local ones the surplus options."""
    cloud = MockConfigEntry(
        domain=DOMAIN,
        unique_id="4242",
        data={CONF_MODE: "cloud", CONF_USERNAME: "u", CONF_PASSWORD: "p", CONF_DEVICE: {"id": 1}},
    )
    cloud.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(cloud.entry_id)
    assert result["step_id"] == "scan"
    local = MockConfigEntry(
        domain=DOMAIN, unique_id=DEVICE_ID, data={CONF_HOST: "1.2.3.4", CONF_DEVICE_ID: DEVICE_ID}
    )
    local.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(local.entry_id)
    assert result["step_id"] == "init"
