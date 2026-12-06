"""Fixtures for the Duosida tests."""

from __future__ import annotations

from collections.abc import AsyncGenerator, Generator

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.duosida.const import CONF_DEVICE_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT

from .fake_charger import DEVICE_ID, FakeCharger


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> Generator[None]:
    """Let Home Assistant load custom_components/duosida."""
    yield


@pytest.fixture(autouse=True)
def forget_closed_sessions() -> Generator[None]:
    """Each test starts as if no session had just been closed."""
    from custom_components.duosida import coordinator

    coordinator._CLOSED_AT.clear()
    yield
    coordinator._CLOSED_AT.clear()


@pytest.fixture
async def charger(socket_enabled: None) -> AsyncGenerator[FakeCharger]:
    """A fake charger listening on a random local port (loopback only)."""
    async with FakeCharger() as fake:
        yield fake


@pytest.fixture
def entry(charger: FakeCharger) -> MockConfigEntry:
    """A local config entry pointing at the fake charger."""
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=DEVICE_ID,
        title="Duosida 345678",
        data={CONF_HOST: "127.0.0.1", CONF_PORT: charger.port, CONF_DEVICE_ID: DEVICE_ID},
    )
