"""Diagnostics for the Duosida integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .const import CONF_DEVICE_ID, is_cloud
from .coordinator import DuosidaConfigEntry

TO_REDACT = {CONF_HOST, CONF_DEVICE_ID, "device_id"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DuosidaConfigEntry
) -> dict[str, Any]:
    """Return diagnostics. The charger's settings dump holds Wi-Fi data: not included."""
    if is_cloud(entry.data):
        return {"mode": "cloud"}
    coordinator = entry.runtime_data
    data = coordinator.data
    info = coordinator.client.info
    connector = data.connector
    return async_redact_data(
        {
            "entry": dict(entry.data),
            "connected": data.connected,
            "info": {
                "device_id": info.device_id,
                "model": info.model,
                "manufacturer": info.manufacturer,
                "firmware": info.firmware,
            }
            if info
            else None,
            "status": data.status.to_dict() if data.status else None,
            "connector": {
                "state": connector.state.value,
                "raw_state": connector.raw_state,
                "error_code": connector.error_code,
                "received_at": connector.received_at.isoformat(),
            }
            if connector
            else None,
            # Raw settings by field number, with the fields that may hold Wi-Fi
            # name and passwords hidden by the library. Compare with the app to
            # find which field is which setting.
            "configuration": {
                str(number): value if isinstance(value, int | float | str) else repr(value)
                for number, value in coordinator.configuration.redacted().items()
            }
            if coordinator.configuration is not None
            else None,
            "max_current": data.max_current,
            "today_energy": data.today_energy,
            "surplus": {
                "options": dict(entry.options),
                "adjust": coordinator.surplus.adjust_enabled,
                "auto": coordinator.surplus.auto_enabled,
                "offset": coordinator.surplus.offset,
                "status": coordinator.surplus.status,
                "available_w": coordinator.surplus.available_w,
                "target_amps": coordinator.surplus.target_amps,
            },
        },
        TO_REDACT,
    )
