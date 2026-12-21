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

## Local or cloud

When you add the integration you choose a mode:

- **Local** (recommended): talks to the charger on TCP port 9988. No account, fast, works without internet. If the charger is on another network (for example through a site-to-site VPN), enter its IP address manually, because automatic discovery does not cross routers.
- **Cloud**: uses your Duosida / DS Charge account, as the original integration did. Pick this if you only use the DS Charge app, or the charger cannot be reached locally. It polls the cloud, so it is slower, and the surplus charging and the extra local sensors are not available.

Cloud limitations: the client does not verify the cloud server's TLS certificate (inherited from the original code), and your account password is sent to the cloud service. An existing cloud entry stays in cloud mode; open *Reconfigure* on it to switch to local.

## Important: one connection at a time

The charger accepts a **single** local session. While Home Assistant is
connected, the orange app (or any other client, such as the `duosida` command
line tool) cannot connect, and the other way around. Close them before adding
the charger. After a dropped connection the charger keeps its slot busy for
about 30 s, so the integration waits before it reconnects (also after a reload
or an update of the integration). If the log says *charger did not identify
itself*, another client still holds the slot: close the orange app and wait a
few minutes; the integration keeps trying on its own. If it never recovers,
restart the charger once (power cycle).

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

If the card is not found ("Custom element not found: duosida-card"), restart Home
Assistant and refresh the browser. As a last resort add the resource by hand:
*Settings, Dashboards, Resources*, URL `/duosida/duosida-card.js`, type *JavaScript module*.

It works in local and in cloud mode. In cloud mode the Start/Stop button presses the
`start_stop_charging` button of the account, and there is no vehicle-connected
sensor and no solar surplus.

```yaml
type: custom:duosida-card
name: Garage charger        # optional
prefix: duosida             # entities are sensor.<prefix>_status, ...
show_controls: true         # current slider + start/stop button
show_stats: true
show_total: true
show_temperature: true
show_solar: true            # solar surplus switches, shown when they exist
solar_style: full           # full = panel with offset; compact = two small buttons in the header
solar_entity: sensor.pv_power      # optional: solar production (W or kW) -> small circle, bottom left
solar_max: 5                       # production (kW) that fills that circle
battery_entity: sensor.house_battery   # optional: house battery in % -> small circle, bottom right
```

<p align="center"><img src="docs/card-solar.png" alt="Card with solar surplus controls" width="300"> <img src="docs/card-animated.gif" alt="Charging animation" width="300"></p>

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

With `solar_entity` and/or `battery_entity` set, two small animated circles sit
beside the lower part of the charging ring: the sun turns faster and its ring
fills with the production; the battery fills like a liquid (red under 20 %,
amber under 50 %, green above). Tap either one for its history.

<p align="center"><img src="docs/card-satellites.png" alt="Card with solar production and house battery" width="300"></p>

**Vehicles.** List your cars, each with a binary sensor that says it is charging
and a sensor with its battery level. While the charger is charging and one car's
sensor is `on`, a pulsing circle with a car icon, the name you gave it and its
battery level appears at the top left of the ring (red under 20 %, amber under
50 %, green above):

```yaml
vehicles:
  - name: Tesla Model 3
    charging: binary_sensor.tesla_charging
    soc: sensor.tesla_battery
  - name: Renault Zoe
    charging: binary_sensor.zoe_charging
    soc: sensor.zoe_battery
```

With a single car and no `charging` sensor, the circle shows whenever the
charger is charging. The visual editor has an *Add vehicle* list for this (name, charging sensor,
battery sensor per car).

<p align="center"><img src="docs/card-vehicle.png" alt="Card showing the car being charged" width="300"></p>

Roles: `status power current voltage session today total temperature
max_current switch plugged`.

| Charging (light) | Paused | Compact |
|---|---|---|
| <img src="docs/card-charging-light.png" width="240"> | <img src="docs/card-paused.png" width="240"> | <img src="docs/card-compact.png" width="240"> |

## Solar surplus charging

Charge the car from the power your panels export, instead of the grid.

**Set up.** *Settings → Devices & services → Duosida → Configure*:

| Option | Meaning |
|---|---|
| Surplus power sensor | A sensor in W or kW (kW is converted). Empty = feature off. |
| What the sensor reports | *Power exported to the grid* (default): the charger's own draw is added back while it charges, because the grid meter already sees it. *Free power*: the value is already what you can use for charging. |
| Invert the sign | For meters that show export as a negative number. |
| Home battery power (optional) | A sensor in W or kW. Power the battery gives out is not solar surplus, so it is subtracted. Power going into the battery is added, since the car can take it; set the offset to the power the battery should keep. Positive = discharging by default. |
| Battery sensor is positive while charging | Tick it if your battery sensor uses the opposite sign. |
| Change the current every | 15, 30 or 60 seconds, or *on every sensor change* (never faster than every 5 s). Readings are averaged over the same time, none for *on change*. |
| Start after / Stop after | How long the surplus must be enough / too low before the charger is started / stopped (default 60 s / 300 s), so a passing cloud does nothing. |
| Never charge above | Upper limit for the current the controller sets (A). |

**Use it.** Three entities on the device (and on the card):

* `switch.duosida_surplus_adjust_current`: while charging, set the maximum
  current to what the available power allows (6 A up to your limit).
* `switch.duosida_surplus_start_stop`: start a session when the surplus has
  been enough (at least 6 A worth) for the start time, stop it when it has been
  too low for the stop time. It also applies to sessions you started by hand,
  so switch it off for manual charging.
* `number.duosida_surplus_offset` (W): power to keep back. `available = surplus − offset`;
  a negative offset lets part of the charging come from the grid.

`sensor.duosida_surplus_available` shows the power the controller works with
and `sensor.duosida_surplus_status` what it is doing (waiting, starting in …,
stopping in …, charging on surplus). Single phase: amps = watts ÷ line voltage.
The lower of the average and the latest reading is used, and the current is changed at most as often as you chose. A sensor
that goes unavailable holds the current settings; it never stops a session.
After starting or stopping, the controller waits 2 / 5 minutes before the next
start or stop. It does not start a car that paused itself (full), and after
its own stop (the charger then reports *Suspended* or *Finishing*) it restarts while the car stays plugged in; the same states without its stop are left alone.

Not tested on every firmware: how the charger reports its state after a stop
can differ. If it does not restart, send the diagnostics.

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
