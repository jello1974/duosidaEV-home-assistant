# Changelog

## 2.1.0
- Choose how often the current is changed: 15 / 30 / 60 s or on every sensor change.
- Restart after its own stop also from the "Suspended" state.
- Solar surplus charging: surplus sensor (W/kW), adjust current to the surplus, start/stop on the surplus with delays, offset, current limit.
- New entities: two switches, an offset number, surplus available and surplus status sensors.
- Options flow for the surplus sensor and timings; the card shows the surplus controls.

## 2.0.0
- Local control over TCP 9988 (the "orange" Duosida app protocol); no cloud account or internet needed.
- Bundled `duosida-ev` library (MIT), nothing to install from PyPI.
- Config flow with UDP discovery or manual IP; cloud entries migrate with entity ids and history kept.
- `directWorkMode` and `stopTranOnEVSideDiscon` switches read back from the charger.
- New animated Lovelace card `custom:duosida-card`, registered automatically.
- Entities the local protocol cannot provide are disabled automatically.
