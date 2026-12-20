"""Coordinator holding the persistent local connection to one charger.

The charger accepts a single TCP session and pushes its state, so one
``DuosidaClient`` stays connected for the life of the config entry. Pushes are
forwarded to the entities at once; the coordinator's periodic tick only
watches the connection and reconnects, patiently, when it is lost.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging
import time
from typing import TYPE_CHECKING, Any

from .duosida_ev import (
    ChargerState,
    ChargerStatus,
    ConnectorStatus,
    DuosidaClient,
    DuosidaError,
)

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DEVICE_ID,
    CONFIG_FIELD_DIRECT_WORK_MODE,
    CONFIG_FIELD_STOP_ON_DISCONNECT,
    CONFIG_REFRESH_SECONDS,
    CONFIG_RETRY_SECONDS,
    DOMAIN,
    MAX_CURRENT,
    MIN_CURRENT,
    OUTAGE_GRACE_SECONDS,
    RECONNECT_AFTER_DROP_SECONDS,
    RECONNECT_BACKOFF_SECONDS,
    STATUS_STALE_SECONDS,
    STATUS_WAIT_SECONDS,
    UPDATE_INTERVAL_SECONDS,
)

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from .surplus import SurplusController

STORAGE_VERSION = 1

# When each charger's session was last closed by this process. A charger keeps
# its single slot busy for a while after a close, so a reload that reconnects
# at once would be turned away (and a refused attempt can keep the slot busy).
_CLOSED_AT: dict[str, float] = {}

# States in which a charging session is under way, as the cloud version of the
# integration defined them (it treated Available, SuspendedEV and Finished as
# "not charging").
_RUNNING_STATES = frozenset(
    {ChargerState.PREPARING, ChargerState.CHARGING, ChargerState.SUSPENDED_EVSE}
)


@dataclass(frozen=True, slots=True)
class DuosidaData:
    """One snapshot of what the charger last told us."""

    connected: bool
    status: ChargerStatus | None
    connector: ConnectorStatus | None
    max_current: int | None
    today_energy: float | None
    direct_work_mode: bool | None
    stop_on_disconnect: bool | None
    # Connection lost a moment ago: the last values are still shown.
    holding: bool = False

    @property
    def state(self) -> ChargerState | None:
        """Newest known connector state.

        ``StatusNotification`` arrives the moment the state changes; the
        periodic status follows within ~10 s, so take whichever is newer.
        """
        status, connector = self.status, self.connector
        if status is None:
            return None
        if connector is not None and connector.received_at >= status.received_at:
            return connector.state
        return status.state

    @property
    def session_running(self) -> bool | None:
        """Whether a charging session is under way (``None`` if unknown)."""
        state = self.state
        if state is None:
            return None
        return state in _RUNNING_STATES


class DuosidaCoordinator(DataUpdateCoordinator[DuosidaData]):
    """Keeps the connection alive and turns pushes into entity updates."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: DuosidaClient) -> None:
        """Set up the coordinator; nothing touches the network yet."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_DEVICE_ID]}",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        self.client = client
        self.device_id: str = entry.data[CONF_DEVICE_ID]
        self.max_current: int | None = None
        # Read back from the charger's settings; ``None`` until the first read.
        self.direct_work_mode: bool | None = None
        self.stop_on_disconnect: bool | None = None
        # Last full settings read, kept for diagnostics only.
        self.configuration: Any = None
        # (domain, unique_id) of every entity this build adds to Home Assistant.
        self.provided: set[tuple[str, str]] = set()
        # Set up by ``__init__`` before the platforms load.
        self.surplus: SurplusController | None = None

        self._failures = 0
        self._next_attempt = 0.0
        closed = _CLOSED_AT.get(client.host)
        if closed is not None:
            self._next_attempt = closed + RECONNECT_AFTER_DROP_SECONDS
        self._outage_logged = False
        self._was_connected = False
        self._last_up: float | None = None
        self._retry_cancel: Any = None
        self._config_due = 0.0
        self._config_task: Any = None

        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{self.device_id}"
        )
        self._day: str | None = None
        self._day_baseline: float | None = None

        self._remove_listener = client.add_listener(self._handle_client_event)

    # ------------------------------------------------------------ lifecycle

    async def async_load_stored_data(self) -> None:
        """Load the energy counter the day started with."""
        stored = await self._store.async_load()
        if stored:
            self._day = stored.get("day")
            self._day_baseline = stored.get("baseline")

    async def async_shutdown(self) -> None:
        """Stop polling, forget the listener and close the session gracefully."""
        await super().async_shutdown()
        self._cancel_retry()
        self._remove_listener()
        await self.client.disconnect()
        _CLOSED_AT[self.client.host] = time.monotonic()
        if self._day_baseline is not None:
            await self._store.async_save(self._store_data())

    # ----------------------------------------------------------- data flow

    @callback
    def _handle_client_event(self) -> None:
        """The charger pushed something, or the connection changed."""
        connected = self.client.connected
        if self._was_connected and not connected:
            # The slot stays busy for a while after a close; don't hurry back.
            self._failures = 0
            self._next_attempt = time.monotonic() + RECONNECT_AFTER_DROP_SECONDS
            self._schedule_retry(RECONNECT_AFTER_DROP_SECONDS)
            _LOGGER.warning(
                "Lost the connection to the charger at %s; will try again in %s s",
                self.client.host,
                RECONNECT_AFTER_DROP_SECONDS,
            )
        self._was_connected = connected
        self.async_set_updated_data(self._snapshot())

    async def _async_update_data(self) -> DuosidaData:
        """Watchdog tick: make sure we are connected and have a status."""
        if not self.client.connected:
            try:
                await self._async_connect()
            except UpdateFailed as err:
                # Stay loaded with unavailable entities and keep trying on our own
                # schedule: failing the setup would make Home Assistant retry after
                # 5, 10, 20 s, which keeps a busy charger busy.
                if not self._outage_logged:
                    _LOGGER.warning("%s; will keep trying", err)
                    self._outage_logged = True
                else:
                    _LOGGER.debug("%s", err)
                return self._snapshot()
        if self.client.status is None:
            try:
                await self.client.wait_for_status(timeout=STATUS_WAIT_SECONDS)
            except DuosidaError as err:
                # Entities stay unknown until the first push arrives.
                _LOGGER.debug("No status yet: %s", err)
        self._maybe_refresh_configuration()
        return self._snapshot()

    async def _async_connect(self, *, force: bool = False) -> None:
        if not force and time.monotonic() < self._next_attempt:
            raise UpdateFailed("Waiting before reconnecting to the charger")
        try:
            await self.client.connect()
        except DuosidaError as err:
            delay = RECONNECT_BACKOFF_SECONDS[
                min(self._failures, len(RECONNECT_BACKOFF_SECONDS) - 1)
            ]
            self._failures += 1
            self._next_attempt = time.monotonic() + delay
            self._schedule_retry(delay)
            raise UpdateFailed(
                f"Cannot connect to the charger at {self.client.host}: {err}"
            ) from err
        self._failures = 0
        self._next_attempt = 0.0
        self._cancel_retry()
        self._was_connected = True
        if self._outage_logged:
            _LOGGER.info("Reconnected to the charger at %s", self.client.host)
        self._outage_logged = False
        # Settings may have changed while we were away (e.g. by the cloud app).
        self._config_due = 0.0

    def _cancel_retry(self) -> None:
        if self._retry_cancel is not None:
            self._retry_cancel()
            self._retry_cancel = None

    def _schedule_retry(self, delay: float) -> None:
        """Try again when the waiting time is over, not at the next 15 s tick."""
        self._cancel_retry()

        @callback
        def _retry(_now: Any) -> None:
            self._retry_cancel = None
            self.config_entry.async_create_background_task(
                self.hass, self.async_request_refresh(), name=f"{DOMAIN} reconnect"
            )

        self._retry_cancel = async_call_later(self.hass, delay + 0.5, _retry)

    def _snapshot(self) -> DuosidaData:
        client = self.client
        status = client.status
        now = time.monotonic()
        if client.connected:
            self._last_up = now
        holding = (
            not client.connected
            and status is not None
            and self._last_up is not None
            and now - self._last_up <= OUTAGE_GRACE_SECONDS
        )
        if (
            not holding
            and status is not None
            and (dt_util.utcnow() - status.received_at).total_seconds() > STATUS_STALE_SECONDS
        ):
            status = None
        return DuosidaData(
            connected=client.connected,
            status=status,
            connector=client.connector_status,
            max_current=self.max_current,
            today_energy=self._today_energy(status.total_energy if status else None),
            direct_work_mode=self.direct_work_mode,
            stop_on_disconnect=self.stop_on_disconnect,
            holding=holding,
        )

    # ----------------------------------------------------- today's energy

    def _store_data(self) -> dict[str, Any]:
        return {"day": self._day, "baseline": self._day_baseline}

    def _today_energy(self, total: float | None) -> float | None:
        """Energy since midnight, from the charger's own energy register."""
        if total is None:
            return None
        today = dt_util.now().date().isoformat()
        if self._day != today or self._day_baseline is None or total < self._day_baseline:
            self._day = today
            self._day_baseline = total
            self._store.async_delay_save(self._store_data, 30)
        return round(total - self._day_baseline, 3)

    # --------------------------------------------- settings read (best effort)

    @callback
    def _maybe_refresh_configuration(self) -> None:
        task = self._config_task
        if (task is not None and not task.done()) or time.monotonic() < self._config_due:
            return
        self._config_task = self.config_entry.async_create_background_task(
            self.hass,
            self._async_read_configuration(),
            name=f"{DOMAIN} read configuration {self.device_id}",
        )

    async def _async_read_configuration(self) -> None:
        """Read the maximum current back; the charger often ignores the pull."""
        try:
            configuration = await self.client.get_configuration()
        except DuosidaError as err:
            _LOGGER.debug("Could not read the configuration: %s", err)
            self._config_due = time.monotonic() + CONFIG_RETRY_SECONDS
            return
        self._config_due = time.monotonic() + CONFIG_REFRESH_SECONDS
        self.configuration = configuration
        value = configuration.max_current
        if value is not None and MIN_CURRENT <= value <= MAX_CURRENT:
            self.max_current = round(value)
        direct = configuration.raw.get(CONFIG_FIELD_DIRECT_WORK_MODE)
        if isinstance(direct, int) and direct in (0, 1):
            self.direct_work_mode = bool(direct)
        stop = configuration.raw.get(CONFIG_FIELD_STOP_ON_DISCONNECT)
        if isinstance(stop, int) and stop in (0, 1):
            self.stop_on_disconnect = bool(stop)
        self.async_set_updated_data(self._snapshot())

    # ------------------------------------------------------------- commands

    async def _async_command(self, command: Any) -> None:
        if not self.client.connected:
            # Someone asked for something: try now instead of waiting for the
            # next scheduled attempt. A success also brings the entities back.
            try:
                await self._async_connect(force=True)
            except UpdateFailed as err:
                command.close()  # never awaited: avoid the warning
                raise HomeAssistantError(f"The charger is not reachable: {err}") from err
        try:
            await command
        except DuosidaError as err:
            raise HomeAssistantError(f"The charger did not accept the command: {err}") from err

    async def async_set_max_current(self, amps: float) -> None:
        """Set the maximum charging current, clamped to 6-32 A."""
        amps = max(MIN_CURRENT, min(MAX_CURRENT, round(amps)))
        await self._async_command(self.client.set_max_current(amps))
        self.max_current = amps
        self.async_set_updated_data(self._snapshot())

    async def async_start_charging(self) -> None:
        """Ask the charger to start a session."""
        await self._async_command(self.client.start_charging())

    async def async_stop_charging(self) -> None:
        """Ask the charger to stop the session."""
        await self._async_command(self.client.stop_charging())

    async def async_toggle_charging(self) -> None:
        """Stop a running session, otherwise start one."""
        if self.data is not None and self.data.session_running:
            await self.async_stop_charging()
        else:
            await self.async_start_charging()

    async def async_set_direct_work_mode(self, enabled: bool) -> None:
        """Plug and charge without authorization."""
        await self._async_command(self.client.set_direct_work_mode(enabled))
        self.direct_work_mode = enabled
        self.async_set_updated_data(self._snapshot())

    async def async_set_stop_on_disconnect(self, enabled: bool) -> None:
        """End the session when the car unplugs."""
        await self._async_command(self.client.set_stop_on_disconnect(enabled))
        self.stop_on_disconnect = enabled
        self.async_set_updated_data(self._snapshot())


DuosidaConfigEntry = ConfigEntry[DuosidaCoordinator]
