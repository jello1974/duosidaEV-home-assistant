"""Cloud mode: the Duosida (DS Charge app) account, polled over the internet.

This is the original cloud integration, kept for chargers that cannot be
reached locally (for instance on another network). Entity names and unique
ids are the ones that version used.
"""

from __future__ import annotations

import datetime as dt
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_DEVICE, CONF_PASSWORD, CONF_SCAN_INTERVAL, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady

from .const import COORDINATOR, DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN
from .coordinator import DeviceDataUpdateCoordinator
from .duosida import DeviceAttribute, Duosida

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, platforms: list[str]) -> bool:
    """Log in to the cloud, build the coordinator and load the platforms."""
    duosida = Duosida()
    try:
        response = await duosida.async_connect(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
    except Exception as error:
        _LOGGER.exception("Could not reach the Duosida cloud")
        raise ConfigEntryNotReady from error
    if not response:
        _LOGGER.error(
            "Failed to log in to Duosida for device: %s",
            entry.data[CONF_DEVICE].get(DeviceAttribute.PILE_NAME),
        )
        raise ConfigEntryAuthFailed

    device_id = entry.data[CONF_DEVICE].get(DeviceAttribute.ID)
    device = await duosida.async_hello(device_id)
    if device is None:
        return False
    device.config_attributes = await duosida.api.async_get_device_config(device_id)
    device.detail_attributes = await duosida.api.async_get_device_detail(device_id)
    if device.detail_attributes["txStop"] != "null":
        device.consumption_sequence_last_changed_utc = dt.datetime.now(dt.timezone.utc) - dt.timedelta(
            hours=1
        )

    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS)
    coordinator = DeviceDataUpdateCoordinator(
        hass, device, scan_interval, COORDINATOR, device.async_update_state
    )
    hass.data.setdefault(DOMAIN, {}).setdefault(entry.unique_id, {COORDINATOR: {}})
    hass.data[DOMAIN][entry.unique_id][COORDINATOR] = coordinator
    await coordinator.async_config_entry_first_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, platforms)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """The scan interval changed: reload (the cloud has no session to protect)."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry, platforms: list[str]) -> bool:
    """Unload the platforms and forget the coordinator."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, platforms)
    if unload_ok:
        hass.data.get(DOMAIN, {}).pop(entry.unique_id, None)
    return unload_ok
