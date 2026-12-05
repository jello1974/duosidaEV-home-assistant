"""Constants for the Duosida integration."""

from typing import Final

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
RECONNECT_AFTER_DROP_SECONDS: Final = 30
RECONNECT_BACKOFF_SECONDS: Final = (60, 120, 300)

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
