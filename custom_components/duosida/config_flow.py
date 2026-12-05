"""Config flow for the Duosida integration (local control)."""

from __future__ import annotations

import logging
from typing import Any

from .duosida_ev import (
    ChargerInfo,
    DiscoveredCharger,
    DuosidaError,
    discover_chargers,
    identify_charger,
)
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from .const import (
    ADJUST_INTERVALS,
    CONF_ADJUST_INTERVAL,
    CONF_DEVICE_ID,
    CONF_START_DELAY,
    CONF_STOP_DELAY,
    CONF_SURPLUS_ENTITY,
    CONF_SURPLUS_INVERT,
    CONF_SURPLUS_MAX_CURRENT,
    CONF_SURPLUS_TYPE,
    DEFAULT_ADJUST_INTERVAL,
    DEFAULT_START_DELAY,
    DEFAULT_STOP_DELAY,
    DOMAIN,
    MAX_CURRENT,
    MIN_CURRENT,
    NAME,
    SURPLUS_EXCESS,
    SURPLUS_GRID_EXPORT,
)

_LOGGER = logging.getLogger(__name__)

DISCOVERY_TIMEOUT = 3.0
IDENTIFY_TIMEOUT = 10.0


class DuosidaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a charger by its IP address, or pick one found on the network."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Options: the solar surplus sensor and its timings."""
        return DuosidaOptionsFlow()

    def __init__(self) -> None:
        """Initialize the flow."""
        self._discovered: list[DiscoveredCharger] | None = None

    # -------------------------------------------------------------- helpers

    def _configured_hosts(self) -> set[str]:
        return {
            entry.data[CONF_HOST]
            for entry in self._async_current_entries(include_ignore=False)
            if entry.data.get(CONF_HOST)
        }

    async def _async_discover(self) -> list[DiscoveredCharger]:
        """UDP broadcast only: never open a session to a charger that may be in use.

        The charger has a single TCP slot, and a second session can lock it.
        """
        try:
            found = await discover_chargers(timeout=DISCOVERY_TIMEOUT, identify=False)
        except (DuosidaError, OSError) as err:
            _LOGGER.debug("Discovery failed: %s", err)
            return []
        configured = self._configured_hosts()
        return [charger for charger in found if charger.host not in configured]

    async def _async_identify(self, host: str) -> tuple[ChargerInfo | None, str | None]:
        """Read the charger's id over a short session; return (info, error)."""
        if host in self._configured_hosts():
            # We already hold the session; opening another one is not safe.
            return None, "already_configured"
        try:
            info = await identify_charger(host, timeout=IDENTIFY_TIMEOUT)
        except DuosidaError as err:
            _LOGGER.debug("Cannot identify %s: %s", host, err)
            return None, "cannot_connect"
        except Exception:
            _LOGGER.exception("Unexpected error identifying %s", host)
            return None, "unknown"
        if not info.device_id:
            return None, "cannot_connect"
        return info, None

    async def _async_migrate_registry(self, entry: ConfigEntry, new_id: str) -> None:
        """Keep the cloud version's entities (history, automations, dashboards).

        The cloud version built entity unique ids as ``<cloud id>-<name>``, with
        the id from the Duosida account. Rewrite them to use the charger's own
        id, and move the device over as well. Only the prefix changes: the
        names are the same, so entity ids stay as they were.
        """
        old_id = entry.unique_id
        if not old_id or old_id == new_id:
            return
        prefix = f"{old_id}-"

        @callback
        def _migrate(registry_entry: er.RegistryEntry) -> dict[str, str] | None:
            if registry_entry.unique_id.startswith(prefix):
                return {"new_unique_id": f"{new_id}-{registry_entry.unique_id[len(prefix):]}"}
            return None

        await er.async_migrate_entries(self.hass, entry.entry_id, _migrate)

        device_registry = dr.async_get(self.hass)
        for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
            device_registry.async_update_device(
                device.id, new_identifiers={(DOMAIN, new_id)}
            )

    def _host_schema(self, suggested: str | None = None) -> vol.Schema:
        options = [
            SelectOptionDict(value=charger.host, label=f"{charger.host} ({charger.mac or '?'})")
            for charger in (self._discovered or [])
        ]
        selector: Any
        if options:
            selector = SelectSelector(
                SelectSelectorConfig(
                    options=options, custom_value=True, mode=SelectSelectorMode.DROPDOWN
                )
            )
        else:
            selector = TextSelector()
        key = (
            vol.Required(CONF_HOST, description={"suggested_value": suggested})
            if suggested
            else vol.Required(CONF_HOST)
        )
        return vol.Schema({key: selector})

    # ---------------------------------------------------------------- steps

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask for the charger's address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            info, error = await self._async_identify(host)
            if info is not None:
                await self.async_set_unique_id(info.device_id)
                # Also lets an old cloud entry with the same id pick up a host.
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(
                    title=f"{NAME} {info.device_id[-6:]}",
                    data={CONF_HOST: host, CONF_DEVICE_ID: info.device_id},
                )
            if error == "already_configured":
                return self.async_abort(reason="already_configured")
            errors["base"] = error or "unknown"

        if self._discovered is None:
            self._discovered = await self._async_discover()
        return self.async_show_form(
            step_id="user",
            data_schema=self._host_schema(user_input[CONF_HOST] if user_input else None),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """An entry from the cloud version has no address yet."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Turn an entry from the cloud version into a local one."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            info, error = await self._async_identify(host)
            if info is not None:
                if any(
                    other.unique_id == info.device_id and other.entry_id != entry.entry_id
                    for other in self._async_current_entries()
                ):
                    return self.async_abort(reason="already_configured")
                await self._async_migrate_registry(entry, info.device_id)
                self.hass.config_entries.async_update_entry(
                    entry,
                    # Replaces the old data: the cloud login is no longer used.
                    data={CONF_HOST: host, CONF_DEVICE_ID: info.device_id},
                    unique_id=info.device_id,
                )
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")
            errors["base"] = error or "unknown"

        if self._discovered is None:
            self._discovered = await self._async_discover()
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self._host_schema(entry.data.get(CONF_HOST)),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the charger's address, e.g. after the router gave it a new one."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            if host == entry.data.get(CONF_HOST):
                return self.async_abort(reason="reconfigure_successful")
            info, error = await self._async_identify(host)
            if info is not None:
                if entry.unique_id and info.device_id != entry.unique_id:
                    errors["base"] = "wrong_device"
                else:
                    return self.async_update_reload_and_abort(entry, data_updates={CONF_HOST: host})
            else:
                errors["base"] = error or "unknown"

        if self._discovered is None:
            self._discovered = await self._async_discover()
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self._host_schema(entry.data.get(CONF_HOST)),
            errors=errors,
        )


class DuosidaOptionsFlow(OptionsFlow):
    """Settings for charging from solar surplus."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick the surplus sensor and how to read it."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        current = self.config_entry.options
        seconds = NumberSelectorConfig(
            min=0, max=3600, step=10, unit_of_measurement="s", mode=NumberSelectorMode.BOX
        )
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SURPLUS_ENTITY,
                    description={"suggested_value": current.get(CONF_SURPLUS_ENTITY)},
                ): EntitySelector(EntitySelectorConfig(domain="sensor")),
                vol.Required(
                    CONF_SURPLUS_TYPE, default=current.get(CONF_SURPLUS_TYPE, SURPLUS_GRID_EXPORT)
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=[SURPLUS_GRID_EXPORT, SURPLUS_EXCESS],
                        translation_key="surplus_type",
                        mode=SelectSelectorMode.LIST,
                    )
                ),
                vol.Required(
                    CONF_SURPLUS_INVERT, default=current.get(CONF_SURPLUS_INVERT, False)
                ): BooleanSelector(),
                vol.Required(
                    CONF_ADJUST_INTERVAL,
                    default=str(current.get(CONF_ADJUST_INTERVAL, DEFAULT_ADJUST_INTERVAL)),
                ): SelectSelector(
                    SelectSelectorConfig(
                        options=list(ADJUST_INTERVALS),
                        translation_key="adjust_interval",
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(
                    CONF_START_DELAY, default=current.get(CONF_START_DELAY, DEFAULT_START_DELAY)
                ): NumberSelector(seconds),
                vol.Required(
                    CONF_STOP_DELAY, default=current.get(CONF_STOP_DELAY, DEFAULT_STOP_DELAY)
                ): NumberSelector(seconds),
                vol.Required(
                    CONF_SURPLUS_MAX_CURRENT,
                    default=current.get(CONF_SURPLUS_MAX_CURRENT, MAX_CURRENT),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_CURRENT,
                        max=MAX_CURRENT,
                        step=1,
                        unit_of_measurement="A",
                        mode=NumberSelectorMode.SLIDER,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
