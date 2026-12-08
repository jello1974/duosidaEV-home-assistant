# Changelog

## 2.3.2
- Surplus charging: after every change of the charger's current the readings are ignored for a short time (12 s, or the minimum time between changes if that is shorter). The meter and the charger report the new power at different moments, so the same watts were counted twice and the current swung up and down.
- The readings collected before a change are dropped, so the average only contains values taken at the same current.
- The decision is written to the debug log on every round: sensor, charger power, offset, available power, resulting amps. Use it with `custom_components.duosida: debug` when reporting a problem.

## 2.3.1
- Card editor: new collapsible "Entities (optional)" section with a picker for every entity the card uses. Empty pickers keep the automatic match by prefix, so you can override just one entity. Same as `entities:` in YAML.

## 2.3.0
- Cloud mode is back as an option. Adding the integration now asks: **Local** (TCP 9988, no account) or **Cloud** (Duosida / DS Charge account, polling as in the original integration).
- Existing cloud entries keep working as cloud entries. Use *Reconfigure* on an entry to move it to local control.
- Cloud mode is a port of the original integration and has not been exercised against the real cloud here. As in the original, the cloud client does not verify the server's TLS certificate, and your password is sent to the cloud service.
- New logo: plug with a cloud badge, tagline "Local · Cloud".
- Local mode needs the charger's IP when it is on another network (UDP discovery does not cross routers or a VPN).

## 2.2.1
- Card editor: the list of vehicles is now edited with its own rows (name, charging sensor, battery sensor) and Add / Remove buttons, on any Home Assistant version.

## 2.2.0
- Card: list of vehicles (name, charging sensor, battery %); the one that is charging gets a pulsing circle with its name and battery level.
- Fixed: surplus switches could end up disabled. Only the fixed list of cloud-only entities is disabled now, and surplus entities an earlier build had disabled are enabled again.

## 2.1.3
- Card: when the surplus switches are asked for but not found, the card shows which entity ids it looked for.

## 2.1.2
- Card address now carries a hash of the file, so a changed card is never served from the browser cache.
- Card version shown in the console now matches the release.

## 2.1.1
- Card: optional solar production and house battery sensors shown as two small animated circles beside the charging ring (`solar_entity`, `solar_max`, `battery_entity`).
- Card: narrow cards no longer overflow.
- Card: `solar_style: compact` puts the two surplus switches as small round buttons in the header (sun = adjust current, power = start/stop).
- Saving the options no longer reloads the integration: a reload closed the charger's only local session, and the charger then refused the new one ("charger did not identify itself") until it was restarted.
- An unreachable charger no longer makes Home Assistant retry the setup after 5, 10, 20 s; the entry stays loaded (entities unavailable) and reconnects on its own slower schedule.
- After the integration closes its session (reload, update), it waits 30 s before reconnecting.
- Handshake timeout raised from 5 to 10 s.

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
