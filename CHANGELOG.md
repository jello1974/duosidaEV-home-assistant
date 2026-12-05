# Changelog

## 2.0.0
- Local control over TCP 9988 (the "orange" Duosida app protocol); no cloud account or internet needed.
- Bundled `duosida-ev` library (MIT), nothing to install from PyPI.
- Config flow with UDP discovery or manual IP; cloud entries migrate with entity ids and history kept.
- `directWorkMode` and `stopTranOnEVSideDiscon` switches read back from the charger.
- New animated Lovelace card `custom:duosida-card`, registered automatically.
- Entities the local protocol cannot provide are disabled automatically.
