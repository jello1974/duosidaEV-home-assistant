"""The Duosida EV Charger integration (local control)."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from .duosida_ev import DuosidaClient
import voluptuous as vol

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_DEVICE_ID, CONF_HOST, CONF_PORT, Platform
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, ServiceValidationError
from homeassistant.setup import async_when_setup_or_start
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.typing import ConfigType

from . import cloud
from .cloud.const import COORDINATOR as CLOUD_COORDINATOR
from .const import DEFAULT_PORT, DOMAIN, is_cloud
from .coordinator import DuosidaConfigEntry, DuosidaCoordinator
from .surplus import SurplusController

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = f"/{DOMAIN}/duosida-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "duosida-card.js"

SERVICE_SET_DEVICE_CHARGING_POWER = "set_device_charging_power"
ATTR_VALUE = "value"
SET_DEVICE_CHARGING_POWER_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_DEVICE_ID): cv.string,
        vol.Required(ATTR_VALUE): vol.Coerce(float),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the service and serve the dashboard card."""
    await _async_register_card(hass)

    async def async_set_device_charging_power(call: ServiceCall) -> None:
        device = dr.async_get(hass).async_get(call.data[ATTR_DEVICE_ID])
        entry = None
        if device is not None:
            for entry_id in device.config_entries:
                candidate = hass.config_entries.async_get_entry(entry_id)
                if candidate is not None and candidate.domain == DOMAIN:
                    entry = candidate
                    break
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            raise ServiceValidationError("That device is not a loaded Duosida charger")
        if is_cloud(entry.data):
            cloud_coordinator = hass.data[DOMAIN][entry.unique_id][CLOUD_COORDINATOR]
            await cloud_coordinator.device.set_device_max_current(call.data[ATTR_VALUE])
            return
        coordinator: DuosidaCoordinator = entry.runtime_data
        await coordinator.async_set_max_current(call.data[ATTR_VALUE])

    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_DEVICE_CHARGING_POWER,
        async_set_device_charging_power,
        schema=SET_DEVICE_CHARGING_POWER_SCHEMA,
    )
    return True


def _card_hash() -> str:
    return hashlib.md5(CARD_FILE.read_bytes(), usedforsecurity=False).hexdigest()[:12]


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve ``duosida-card`` and load it on every dashboard, no resource needed."""
    if "http" not in hass.config.components:
        return
    # The address carries a hash of the file, so a changed card is never served from cache.
    version = await hass.async_add_executor_job(_card_hash)
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=False)]
    )

    async def _load_card(_hass: HomeAssistant, _component: str) -> None:
        add_extra_js_url(hass, f"{CARD_URL}?v={version}")

    # The frontend may be set up before or after this integration: do it when
    # it is ready, or at once if it already is. (Checking once and giving up
    # left the card out whenever this integration came first.)
    async_when_setup_or_start(hass, "frontend", _load_card)


async def async_setup_entry(hass: HomeAssistant, entry: DuosidaConfigEntry) -> bool:
    """Connect to the charger (local) or to the account (cloud)."""
    if is_cloud(entry.data):
        return await cloud.async_setup_entry(hass, entry, PLATFORMS)

    host = entry.data.get(CONF_HOST)
    if not host:
        raise ConfigEntryAuthFailed("This entry has no charger address; enter it to continue")

    # A charger that is slow to answer the handshake is not the same as one that
    # is busy; give it a few seconds more than the library default.
    client = DuosidaClient(host, entry.data.get(CONF_PORT, DEFAULT_PORT), timeout=10.0)
    coordinator = DuosidaCoordinator(hass, entry, client)
    await coordinator.async_load_stored_data()
    try:
        # Never raises for an unreachable charger: the entry loads and the
        # coordinator reconnects patiently (see ``_async_update_data``).
        await coordinator.async_refresh()
    except Exception:
        await coordinator.async_shutdown()
        raise

    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.async_shutdown)
    coordinator.surplus = SurplusController(hass, entry, coordinator)
    entry.async_on_unload(coordinator.surplus.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # Only now: the switches have restored their state.
    coordinator.surplus.async_start()
    coordinator.surplus.settings_changed()
    _tidy_entity_registry(hass, entry, coordinator)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: DuosidaConfigEntry) -> None:
    """Apply new surplus options without reloading: a reload closes the charger's session."""
    if entry.state is ConfigEntryState.LOADED:
        entry.runtime_data.surplus.apply_options(entry.options)


# What the cloud version had and the local protocol cannot provide (unique id
# suffix after "<device id>-Duosida ").
_CLOUD_ONLY = frozenset(
    {
        "station name",
        "current2",
        "current3",
        "Voltage2",
        "Voltage3",
        "totalConsumption",
        "levelDetection",
        "set display brightness",
    }
)
_SURPLUS_PREFIX = "surplus "


@callback
def _tidy_entity_registry(
    hass: HomeAssistant, entry: DuosidaConfigEntry, coordinator: DuosidaCoordinator
) -> None:
    """Disable what the local version lacks; switch the surplus entities back on.

    An entry moved over from the cloud version carries entities the local
    protocol has no value for. They would sit there as "unavailable";
    disabling them hides the noise and keeps their history. Only that fixed
    list is touched, never something merely absent from a given start-up.
    Entities the user disabled are left as they are; the surplus entities
    are enabled again if an earlier build had disabled them.
    """
    registry = er.async_get(hass)
    prefix = f"{coordinator.device_id}-Duosida "
    for registry_entry in er.async_entries_for_config_entry(registry, entry.entry_id):
        unique_id = registry_entry.unique_id
        if not unique_id.startswith(prefix):
            continue
        name = unique_id[len(prefix) :]
        if (
            name.startswith(_SURPLUS_PREFIX)
            and registry_entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        ):
            _LOGGER.info("Enabling %s", registry_entry.entity_id)
            registry.async_update_entity(registry_entry.entity_id, disabled_by=None)
        elif name in _CLOUD_ONLY and registry_entry.disabled_by is None:
            _LOGGER.info("Disabling %s: the local version does not provide it", registry_entry.entity_id)
            registry.async_update_entity(
                registry_entry.entity_id, disabled_by=er.RegistryEntryDisabler.INTEGRATION
            )


async def async_unload_entry(hass: HomeAssistant, entry: DuosidaConfigEntry) -> bool:
    """Unload the platforms; the session closes through the unload hook."""
    if is_cloud(entry.data):
        return await cloud.async_unload_entry(hass, entry, PLATFORMS)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
