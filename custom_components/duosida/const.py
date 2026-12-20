"""Constants for the Duosida integration."""

from collections.abc import Mapping
from typing import Any, Final

DOMAIN: Final = "duosida"
NAME: Final = "Duosida"

# Stored in the config entry; the charger itself listens on this TCP port.
CONF_DEVICE_ID: Final = "device_id"
DEFAULT_PORT: Final = 9988

# The charger pushes a status about every 10 s. The coordinator's own tick is
# only a watchdog: it reconnects when the session is gone.
UPDATE_INTERVAL_SECONDS: Final = 15
STATUS_WAIT_SECONDS: Final = 15
# A status older than this is not shown (the charger stopped talking).
STATUS_STALE_SECONDS: Final = 90

# The charger has one TCP session slot, which stays busy for ~30 s after a
# close, and fast reconnects have been refused for minutes. Be patient.
# After a lost connection the last values stay visible this long (the charger
# resets its session about every 15 minutes and is back within a minute).
OUTAGE_GRACE_SECONDS: Final = 150
RECONNECT_AFTER_DROP_SECONDS: Final = 30
RECONNECT_BACKOFF_SECONDS: Final = (30, 45, 60)

# The settings pull is flaky on the charger, so it is best effort and in the
# background.
CONFIG_REFRESH_SECONDS: Final = 600
CONFIG_RETRY_SECONDS: Final = 60

# Field numbers in the charger's settings read. 3 (max current) is verified in
# the library. 10 (VendorDirectWorkMode, 1 = on) was found by changing only
# that setting in the Duosida app on firmware V2.5 and comparing two reads.
CONFIG_FIELD_DIRECT_WORK_MODE: Final = 10
# 28 (StopTransactionOnEVSideDisconnect, 1 = on) the same way, on the same unit.
CONFIG_FIELD_STOP_ON_DISCONNECT: Final = 28

MIN_CURRENT: Final = 6
MAX_CURRENT: Final = 32

# --- Solar surplus charging (options of the config entry) -------------------
CONF_SURPLUS_ENTITY: Final = "surplus_entity"
CONF_SURPLUS_TYPE: Final = "surplus_type"
CONF_SURPLUS_INVERT: Final = "surplus_invert"
CONF_BATTERY_ENTITY: Final = "battery_entity"
CONF_BATTERY_INVERT: Final = "battery_invert"
CONF_START_DELAY: Final = "start_delay"
CONF_STOP_DELAY: Final = "stop_delay"
CONF_SURPLUS_MAX_CURRENT: Final = "surplus_max_current"
CONF_ADJUST_INTERVAL: Final = "adjust_interval"

# The sensor reports what the house exports to the grid. The charger's own
# draw is already subtracted from that while it charges, so it is added back.
SURPLUS_GRID_EXPORT: Final = "grid_export"
# The sensor reports the power that is free for charging, as is.
SURPLUS_EXCESS: Final = "excess"

DEFAULT_START_DELAY: Final = 60
DEFAULT_STOP_DELAY: Final = 300
SURPLUS_TICK_SECONDS: Final = 15
# How often the charger's current may be changed: 15, 30 or 60 seconds, or at
# every change of the surplus sensor.
ADJUST_ON_CHANGE: Final = "on_change"
ADJUST_INTERVALS: Final = ("15", "30", "60", ADJUST_ON_CHANGE)
DEFAULT_ADJUST_INTERVAL: Final = "30"
# Even "on change" never writes to the charger faster than this.
ADJUST_FLOOR_SECONDS: Final = 5
# After starting or stopping on our own, wait before the next such decision.
# Seconds after a change of current during which the readings are not used
# (meter and charger report the new power with a delay).
SURPLUS_SETTLE_SECONDS: Final = 12
SURPLUS_START_COOLDOWN: Final = 120
SURPLUS_STOP_COOLDOWN: Final = 300


# --- Modes -------------------------------------------------------------------
# An entry is either local (a charger address on the network) or cloud (the
# Duosida / DS Charge account). Entries made by the cloud-only versions carry
# no mode, only the account login.
CONF_MODE: Final = "mode"
MODE_LOCAL: Final = "local"
MODE_CLOUD: Final = "cloud"


def is_cloud(data: Mapping[str, Any]) -> bool:
    """Whether a config entry's data describes a cloud (account) entry."""
    if data.get(CONF_MODE) == MODE_CLOUD:
        return True
    return CONF_MODE not in data and "host" not in data and "username" in data
