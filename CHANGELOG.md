# Changelog

## 2.3.9
- Card, cloud mode: the "Total" tile now shows `sensor.<prefix>_totalconsumption` (the account's report) instead of `accEnergy`, whose value jumps around in the cloud data (tens of MWh, up and down). You can still pick any entity under *Entities (optional)*.

## 2.3.8
- Fixed: the dashboard card was missing ("Custom element not found: duosida-card") on installations where this integration is set up before the frontend. The integration looked once whether the frontend was ready and gave up if it was not; it now adds the card as soon as the frontend is ready, in either order.
- If the card is still not found, add the resource by hand: Settings, Dashboards, Resources, `/duosida/duosida-card.js`, type *JavaScript module*.

## 2.3.7
- The dashboard card now works with cloud entries too. Cloud mode has no charging switch, so the Start/Stop button presses `button.<prefix>_start_stop_charging`, and "running" is taken from the status. The status words of the cloud version ("Status.Charging", "Finished") are understood. Not available in cloud mode: the vehicle-connected sensor and the solar surplus controls.

## 2.3.6
- Surplus charging: optional **home battery power** sensor. Power the battery gives out is taken off the surplus, because it is not solar power (a hybrid inverter can export battery power, which made the "available" figure larger than the solar production). Power going into the battery is added, because the car can use it instead; the **offset** is how much of it the battery should keep. The sensor is positive while discharging by default; tick the new option if yours is positive while charging. W and kW are both understood. If the sensor is unavailable the battery counts as 0.
- The debug line of each decision now shows the battery power too.

## 2.3.5
- The charger resets its local session about every 15 minutes (the reset packets come from the charger itself). During the short reconnection, entities now keep their last values for up to 150 s instead of turning "unavailable". They carry the attribute `connection: reconnecting` meanwhile. After that they become unavailable as before. The surplus controller still waits for a live connection.
- The reconnection starts exactly when the waiting time is over, not at the next 15 s poll, so it takes about 30 s instead of 45 s.

## 2.3.4
- Waiting time between reconnection attempts is shorter (30, 45, then 60 s instead of 60, 120, then 300 s). A charger that closes the connection right after accepting it was kept "offline" for up to five minutes.
- A command (slider, start/stop, surplus control) now tries to connect at once instead of failing while the integration waits for its next attempt. If it connects, the entities come back immediately.

## 2.3.3
- Clearer wording for the surplus sensor type: "Grid export, measured while the charger runs (its draw is added back)" and "Free power, already calculated (used as it is)", with a longer explanation. Choosing the wrong one made the charger stay at the minimum current.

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
