<p align="center"><img src="custom_components/duosida/brand/logo.png" alt="Duosida" height="110"></p>

<p align="center">
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Custom-orange.svg" alt="HACS Custom"></a>
  <img src="https://img.shields.io/badge/IoT%20class-local__push-22d3a0" alt="local push">
  <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT">
</p>

<p align="center"><img src="docs/overview.png" alt="Duosida card: available, charging, paused"></p>

# Duosida EV Charger for Home Assistant: local control

Controls a Duosida charger **over your own network**, the way the orange
("local") Duosida app does. No cloud account, no internet needed.

It uses the [`duosida-ev`](https://github.com/americodias/duosida-ev) library
(MIT, Americo Dias), which talks to the charger on TCP port 9988. A copy of it
(v0.2.3) is **bundled** in `custom_components/duosida/duosida_ev`, so nothing
is installed from PyPI and the integration also installs without internet.

## Important: one connection at a time

The charger accepts a **single** local session. While Home Assistant is
connected, the orange app (or any other client, such as the `duosida` command
line tool) cannot connect, and the other way around. Close them before adding
the charger. After a dropped connection the charger keeps its slot busy for
about 30 s, so the integration waits before it reconnects.

## Install

### HACS (recommended)

1. HACS → ⋮ → *Custom repositories* → add
   `https://github.com/jello1974/duosidaEV-home-assistant`, category *Integration*.
2. Download **Duosida EV Charger (local)** and restart Home Assistant.
3. Continue with step 3 below.

### Manual

1. Copy `custom_components/duosida` into your Home Assistant `config` folder
   (or add this repository to HACS as a custom repository).
2. Restart Home Assistant.
3. *Settings → Devices & services → Add integration → Duosida*. Chargers on
   the same network are offered in a list; otherwise type the IP address.
   Give the charger a fixed address in your router.

### Coming from the cloud version

An existing cloud entry asks for the charger's IP address (the "Repair" / reauth
prompt). Entity ids, history and automations are kept: the entities and the
device are migrated, and the account login is dropped.

## What you get

Same names as the cloud version (`sensor.duosida_status`,
`sensor.duosida_power`, `number.duosida_set_maximal_current`,
`button.duosida_start_stop_charging`, …), plus:

* `switch.duosida_charging` — start / stop a session
* `binary_sensor.duosida_vehicle_connected`
* `sensor.duosida_cp_voltage` (disabled by default)

`sensor.duosida_accenergy` is the charger's own energy register: use it in the
Energy dashboard. The service `duosida.set_device_charging_power` still works
(6–32 A, values outside are clamped).

Values are **pushed** by the charger about every 10 s; there is no polling.


## Dashboard card

The integration ships an animated card and loads it by itself, no resource to
add. Edit a dashboard, *Add card*, pick **Duosida EV Charger**, or use YAML:

```yaml
type: custom:duosida-card
name: Garage charger        # optional
prefix: duosida             # entities are sensor.<prefix>_status, ...
show_controls: true         # current slider + start/stop button
show_stats: true
show_total: true
show_temperature: true
```

<p align="center"><img src="docs/card-animated.gif" alt="Charging animation" width="300"></p>

The ring shows the live power against what the set maximum current allows;
the colour follows the charger state (charging, paused, available, offline).
Tap the header for the status history. Light and dark themes, English and
Romanian, and `prefers-reduced-motion` is respected. If your entity ids
differ, map them one by one:

```yaml
type: custom:duosida-card
entities:
  status: sensor.my_charger_status
  power: sensor.my_charger_power
  switch: switch.my_charger_charging
```

Roles: `status power current voltage session today total temperature
max_current switch plugged`.

| Charging (light) | Paused | Compact |
|---|---|---|
| <img src="docs/card-charging-light.png" width="240"> | <img src="docs/card-paused.png" width="240"> | <img src="docs/card-compact.png" width="240"> |

## Not in this version

* `station name`, `current2/3`, `Voltage2/3`, `totalConsumption`: the cloud API
  had them, the local protocol does not report them (single phase values only).
* Display brightness (`VendorLEDStrength`): the charger answers REJECTED over
  the local protocol on firmware V2.5, and the Duosida local app has no such
  setting either, so there is no entity for it. Use the cloud app.
* `directWorkMode` (settings field 10) and `stopTranOnEVSideDiscon` (field 28)
  are read back from the charger, so the switches follow changes made in the
  Duosida app. The fields were found by changing one setting at a time in the
  app on firmware V2.5 and comparing two reads (the integration's diagnostics
  include the raw settings). Other firmware may number them differently; if a
  switch looks wrong, compare the diagnostics before and after a change.
* `levelDetection` (`CheckCpN12V`): the charger answers REJECTED to it over the
  local protocol, so there is no switch for it. Use the cloud app if you need
  to change it.

## Tests

```
pip install -r requirements_test.txt
pytest
```

The tests run the integration against a fake charger that speaks the real
protocol, using messages captured from a real device (from the `duosida-ev`
project, MIT).
