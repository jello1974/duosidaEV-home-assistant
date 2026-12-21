/*
 * Duosida charger card for Home Assistant.
 * Bundled with the Duosida integration and registered by it automatically.
 * Plain web component, no dependencies. MIT licensed.
 */

const CARD_VERSION = "2.3.9";

const STRINGS = {
  en: {
    Available: "Available",
    Preparing: "Preparing",
    Charging: "Charging",
    SuspendedEVSE: "Paused by charger",
    SuspendedEV: "Paused by car",
    Finishing: "Finishing",
    Reserved: "Reserved",
    Unavailable: "Unavailable",
    Faulted: "Fault",
    unknown: "No data",
    offline: "Charger offline",
    power: "Power",
    current: "Current",
    voltage: "Voltage",
    session: "This session",
    today: "Today",
    total: "Total",
    temperature: "Temperature",
    max_current: "Maximum current",
    start: "Start charging",
    stop: "Stop charging",
    plugged: "Car connected",
    unplugged: "No car",
    ev_hint: "Plug in the car to begin",
    connect_car: "Plug in the car",
    solar: "Solar surplus",
    solar_adjust: "Adjust current",
    solar_auto: "Start / stop",
    solar_offset: "Offset",
    solar_available: "available",
    st_off: "Off",
    st_no_sensor: "No surplus sensor set",
    st_sensor_unavailable: "Sensor unavailable",
    st_charger_unavailable: "Charger not connected",
    st_no_car: "No car connected",
    st_not_ready: "Car not ready",
    st_low_surplus: "Surplus too low",
    st_starting_soon: "Starting in",
    st_charging: "Charging on surplus",
    st_stopping_soon: "Stopping in",
    st_cooldown: "Waiting before next change",
    editor_solar: "Show solar surplus",
    editor_solar_style: "Solar surplus buttons",
    editor_vehicles: "Vehicles (each with a charging sensor and a battery % sensor)",
    add_vehicle: "Add vehicle",
    remove_vehicle: "Remove",
    vehicle_name: "Name",
    vehicle_charging: "Charging (binary sensor)",
    vehicle_soc: "Battery level (%)",
    solar_missing: "Surplus switches not found. Set their ids under entities (surplus_adjust, surplus_auto). Looked for:",
    editor_solar_entity: "Solar production sensor (optional)",
    editor_battery_entity: "House battery sensor, % (optional)",
    editor_solar_max: "Solar production at full ring (kW)",
    solar_prod: "Solar production",
    house_battery: "House battery",
    style_full: "Full panel",
    style_compact: "Two small buttons in the header",
    editor_name: "Name (optional)",
    editor_prefix: "Entity prefix (sensor.<prefix>_status ...)",
    editor_entities: "Entities (optional)",
    editor_entities_hint: "Leave empty to find them automatically from the prefix. Pick an entity only to override one.",
    ent_status: "Status", ent_power: "Power", ent_current: "Current", ent_voltage: "Voltage",
    ent_session: "Session energy", ent_today: "Today's energy", ent_total: "Total energy",
    ent_temperature: "Temperature", ent_max_current: "Maximal current (number)",
    ent_switch: "Charging switch", ent_plugged: "Vehicle connected",
    ent_surplus_status: "Surplus status", ent_surplus_available: "Surplus available",
    ent_surplus_adjust: "Surplus: adjust current switch", ent_surplus_auto: "Surplus: start/stop switch",
    ent_surplus_offset: "Surplus offset (number)",
    editor_controls: "Show controls",
    editor_stats: "Show statistics",
    editor_total: "Show total energy",
    editor_temp: "Show temperature",
  },
  ro: {
    Available: "Disponibilă",
    Preparing: "Pregătire",
    Charging: "Se încarcă",
    SuspendedEVSE: "Oprită de stație",
    SuspendedEV: "Oprită de mașină",
    Finishing: "Se finalizează",
    Reserved: "Rezervată",
    Unavailable: "Indisponibilă",
    Faulted: "Eroare",
    unknown: "Fără date",
    offline: "Stație offline",
    power: "Putere",
    current: "Curent",
    voltage: "Tensiune",
    session: "Sesiune",
    today: "Azi",
    total: "Total",
    temperature: "Temperatură",
    max_current: "Curent maxim",
    start: "Pornește încărcarea",
    stop: "Oprește încărcarea",
    plugged: "Mașină conectată",
    unplugged: "Fără mașină",
    ev_hint: "Conectează mașina pentru a începe",
    connect_car: "Conectează mașina",
    solar: "Surplus solar",
    solar_adjust: "Reglează curentul",
    solar_auto: "Pornire / oprire",
    solar_offset: "Offset",
    solar_available: "disponibil",
    st_off: "Oprit",
    st_no_sensor: "Senzor de surplus nesetat",
    st_sensor_unavailable: "Senzor indisponibil",
    st_charger_unavailable: "Stație neconectată",
    st_no_car: "Nicio mașină conectată",
    st_not_ready: "Mașina nu e gata",
    st_low_surplus: "Surplus prea mic",
    st_starting_soon: "Pornește în",
    st_charging: "Încarcă din surplus",
    st_stopping_soon: "Se oprește în",
    st_cooldown: "Așteaptă următoarea schimbare",
    editor_solar: "Arată surplusul solar",
    editor_solar_style: "Butoane surplus solar",
    editor_vehicles: "Autoturisme (fiecare cu senzor de încărcare și senzor de baterie %)",
    add_vehicle: "Adaugă autoturism",
    remove_vehicle: "Șterge",
    vehicle_name: "Nume",
    vehicle_charging: "Încarcă (senzor binar)",
    vehicle_soc: "Nivel baterie (%)",
    solar_missing: "Comutatoarele de surplus nu au fost găsite. Setează-le la entities (surplus_adjust, surplus_auto). S-au căutat:",
    editor_solar_entity: "Senzor producție solară (opțional)",
    editor_battery_entity: "Senzor baterie casă, % (opțional)",
    editor_solar_max: "Producție solară la cerc plin (kW)",
    solar_prod: "Producție solară",
    house_battery: "Baterie casă",
    style_full: "Panou complet",
    style_compact: "Două butoane mici în antet",
    editor_name: "Nume (opțional)",
    editor_prefix: "Prefix entități (sensor.<prefix>_status ...)",
    editor_entities: "Entități (opțional)",
    editor_entities_hint: "Lasă gol ca să fie găsite automat după prefix. Alege o entitate doar ca să o înlocuiești pe una.",
    ent_status: "Status", ent_power: "Putere", ent_current: "Curent", ent_voltage: "Tensiune",
    ent_session: "Energie sesiune", ent_today: "Energie azi", ent_total: "Energie totală",
    ent_temperature: "Temperatură", ent_max_current: "Curent maxim (number)",
    ent_switch: "Comutator încărcare", ent_plugged: "Vehicul conectat",
    ent_surplus_status: "Status surplus", ent_surplus_available: "Surplus disponibil",
    ent_surplus_adjust: "Surplus: comutator ajustare curent", ent_surplus_auto: "Surplus: comutator pornire/oprire",
    ent_surplus_offset: "Offset surplus (number)",
    editor_controls: "Arată controalele",
    editor_stats: "Arată statisticile",
    editor_total: "Arată energia totală",
    editor_temp: "Arată temperatura",
  },
};

// accent colours per charger state: [from, to, glow]
const PALETTE = {
  Charging: ["#22d3a0", "#38bdf8", "rgba(56,189,248,.45)"],
  Preparing: ["#fbbf24", "#38bdf8", "rgba(251,191,36,.35)"],
  Finishing: ["#a78bfa", "#38bdf8", "rgba(167,139,250,.35)"],
  SuspendedEVSE: ["#fbbf24", "#f59e0b", "rgba(251,191,36,.35)"],
  SuspendedEV: ["#fbbf24", "#f59e0b", "rgba(251,191,36,.35)"],
  Reserved: ["#a78bfa", "#818cf8", "rgba(129,140,248,.3)"],
  Available: ["#64748b", "#94a3b8", "rgba(148,163,184,.2)"],
  Unavailable: ["#6b7280", "#6b7280", "rgba(107,114,128,.15)"],
  Faulted: ["#f87171", "#ef4444", "rgba(248,113,113,.4)"],
  unknown: ["#6b7280", "#6b7280", "rgba(107,114,128,.15)"],
};

const DEFAULT_ENTITIES = {
  status: "sensor.{p}_status",
  power: "sensor.{p}_power",
  current: "sensor.{p}_current",
  voltage: "sensor.{p}_voltage",
  session: "sensor.{p}_accenergy2",
  today: "sensor.{p}_todayconsumption",
  total: "sensor.{p}_accenergy",
  temperature: "sensor.{p}_station_temp",
  max_current: "number.{p}_set_maximal_current",
  switch: "switch.{p}_charging",
  plugged: "binary_sensor.{p}_vehicle_connected",
  surplus_status: "sensor.{p}_surplus_status",
  surplus_available: "sensor.{p}_surplus_available",
  surplus_adjust: "switch.{p}_surplus_adjust_current",
  surplus_auto: "switch.{p}_surplus_start_stop",
  surplus_offset: "number.{p}_surplus_offset",
};

const ICON_BATT =
  "M16,20H8V6H16M16.67,4H15V2H9V4H7.33A1.33,1.33 0 0,0 6,5.33V20.67C6,21.4 6.6,22 7.33,22H16.67A1.33,1.33 0 0,0 18,20.67V5.33C18,4.6 17.4,4 16.67,4Z";
const ICON_POWER =
  "M16.56,5.44L15.11,6.89C16.84,7.94 18,9.83 18,12A6,6 0 0,1 12,18A6,6 0 0,1 6,12C6,9.83 7.16,7.94 8.88,6.88L7.44,5.44C5.36,6.88 4,9.28 4,12A8,8 0 0,0 12,20A8,8 0 0,0 20,12C20,9.28 18.64,6.88 16.56,5.44M13,3H11V13H13";
const ICON_SUN =
  "M12,7A5,5 0 0,1 17,12A5,5 0 0,1 12,17A5,5 0 0,1 7,12A5,5 0 0,1 12,7M12,9A3,3 0 0,0 9,12A3,3 0 0,0 12,15A3,3 0 0,0 15,12A3,3 0 0,0 12,9M12,2L14.39,5.42C13.65,5.15 12.84,5 12,5C11.16,5 10.35,5.15 9.61,5.42L12,2M3.34,7L7.5,6.65C6.9,7.16 6.36,7.78 5.94,8.5C5.5,9.24 5.25,10 5.11,10.79L3.34,7M3.36,17L5.12,13.23C5.26,14 5.53,14.78 5.95,15.5C6.37,16.24 6.91,16.86 7.5,17.37L3.36,17M20.65,7L18.88,10.79C18.74,10 18.47,9.23 18.05,8.5C17.63,7.78 17.1,7.15 16.5,6.64L20.65,7M20.64,17L16.5,17.36C17.09,16.85 17.62,16.22 18.04,15.5C18.46,14.77 18.73,14 18.87,13.21L20.64,17M12,22L9.59,18.56C10.33,18.83 11.14,19 12,19C12.82,19 13.63,18.83 14.37,18.56L12,22Z";
const ICON_PLUG =
  "M16,7V3H14V7H10V3H8V7C7,7 6,8 6,9V14.5L9.5,18V21H14.5V18L18,14.5V9C18,8 17,7 16,7Z";
const ICON_BOLT = "M11,15H6L13,1V9H18L11,23V15Z";
const ICON_TEMP =
  "M15,13V5A3,3 0 0,0 9,5V13A5,5 0 1,0 15,13M12,4A1,1 0 0,1 13,5V8H11V5A1,1 0 0,1 12,4Z";
const ICON_SINE =
  "M16.5,21C13.5,21 12.31,16.76 11.05,12.19C10.28,9.4 9.35,6 7.5,6C4.08,6 3.03,11.94 3,12H1C1.03,11.75 2.18,4 7.5,4C10.5,4 11.69,8.24 12.95,12.81C13.72,15.6 14.65,19 16.5,19C19.92,19 20.97,13.06 21,13H23C22.97,13.25 21.82,21 16.5,21Z";
const ICON_CAR =
  "M5,11L6.5,6.5H17.5L19,11M17.5,16A1.5,1.5 0 0,1 16,14.5A1.5,1.5 0 0,1 17.5,13A1.5,1.5 0 0,1 19,14.5A1.5,1.5 0 0,1 17.5,16M6.5,16A1.5,1.5 0 0,1 5,14.5A1.5,1.5 0 0,1 6.5,13A1.5,1.5 0 0,1 8,14.5A1.5,1.5 0 0,1 6.5,16M18.92,6C18.72,5.42 18.16,5 17.5,5H6.5C5.84,5 5.28,5.42 5.08,6L3,12V20A1,1 0 0,0 4,21H5A1,1 0 0,0 6,20V19H18V20A1,1 0 0,0 19,21H20A1,1 0 0,0 21,20V12L18.92,6Z";

const STYLE = `
  :host { display: block; }
  ha-card {
    position: relative; overflow: hidden; padding: 16px 16px 18px;
    background:
      radial-gradient(120% 80% at 50% -10%, var(--glow, transparent), transparent 60%),
      var(--ha-card-background, var(--card-background-color, #1c1c1c));
    transition: background .8s ease;
    --a: #64748b; --b: #94a3b8;
  }
  .head { display: flex; align-items: center; gap: 10px; cursor: pointer; }
  .logo {
    width: 38px; height: 38px; border-radius: 12px; flex: none;
    display: grid; place-items: center; color: #fff;
    background: linear-gradient(135deg, var(--a), var(--b));
    box-shadow: 0 4px 14px var(--glow, transparent);
    transition: background .6s, box-shadow .6s;
  }
  .logo svg { width: 22px; height: 22px; fill: currentColor; }
  .title { flex: 1; min-width: 0; }
  .title b, .title span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .title b { display: block; font-size: 16px; font-weight: 600; color: var(--primary-text-color); }
  .title span { font-size: 12px; color: var(--secondary-text-color); display: flex; align-items: center; gap: 4px; }
  .title span svg { width: 14px; height: 14px; fill: currentColor; }
  .mini { display: none; gap: 6px; }
  .mini.show { display: flex; }
  .mbtn { width: 32px; height: 32px; border-radius: 50%; padding: 0; display: grid; place-items: center; cursor: pointer;
    background: transparent; border: 1px solid var(--divider-color); color: var(--secondary-text-color);
    transition: background .25s, color .25s, border-color .25s; }
  .mbtn svg { width: 18px; height: 18px; fill: currentColor; }
  .mbtn.on { background: #fbbf24; border-color: #fbbf24; color: #1f1300; }
  .mbtn[disabled] { opacity: .4; cursor: default; }
  .pill {
    display: inline-flex; align-items: center; gap: 7px; padding: 5px 11px;
    border-radius: 999px; font-size: 12.5px; font-weight: 600; white-space: nowrap;
    color: var(--a); background: color-mix(in srgb, var(--a) 15%, transparent);
    border: 1px solid color-mix(in srgb, var(--a) 35%, transparent);
  }
  .pill i { width: 8px; height: 8px; border-radius: 50%; background: var(--a); position: relative; }
  .live .pill i::after {
    content: ""; position: absolute; inset: 0; border-radius: 50%; background: var(--a);
    animation: ping 1.6s cubic-bezier(0,0,.2,1) infinite;
  }

  .hero { position: relative; display: grid; place-items: center; margin: 6px 0 2px; }
  svg.ring { width: min(100%, 250px); height: auto; overflow: visible; }
  .track { fill: none; stroke: var(--divider-color, rgba(127,127,127,.25)); stroke-width: 12; opacity: .55; }
  .arc {
    fill: none; stroke: url(#g); stroke-width: 12; stroke-linecap: round;
    transition: stroke-dashoffset 1.1s cubic-bezier(.2,.8,.2,1);
    filter: drop-shadow(0 0 7px var(--glow, transparent));
  }
  .flow {
    fill: none; stroke: color-mix(in srgb, var(--b) 55%, var(--primary-text-color)); stroke-width: 2.5; stroke-linecap: round; opacity: 0;
    stroke-dasharray: 2 16; transform-origin: 120px 120px;
  }
  .live .flow { opacity: .85; animation: flow 1.4s linear infinite; }
  .halo { fill: none; stroke: url(#g); stroke-width: 1.5; opacity: 0; transform-origin: 120px 120px; }
  .live .halo { animation: halo 2.8s ease-out infinite; }
  .live .halo.h2 { animation-delay: 1.4s; }
  .waiting .arc { animation: breathe 2.6s ease-in-out infinite; }
  ha-card { container-type: inline-size; }
  .sat { position: absolute; bottom: 4px; width: 64px; height: 64px; border-radius: 50%; cursor: pointer;
    background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
  .sat.left { left: 0; } .sat.right { right: 0; }
  .sat > svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
  .sat .st { fill: none; stroke: var(--divider-color, rgba(127,127,127,.3)); stroke-width: 4; opacity: .6; }
  .sat .sa { fill: none; stroke: #fbbf24; stroke-width: 4; stroke-linecap: round;
    transition: stroke-dashoffset 1.2s cubic-bezier(.2,.8,.2,1); }
  .sat .sc { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; gap: 1px; text-align: center; pointer-events: none; }
  .sat .sc span { font-size: 12px; font-weight: 700; color: var(--primary-text-color); font-variant-numeric: tabular-nums; line-height: 1; }
  .sat .sc svg.sun { width: 21px; height: 21px; fill: #fbbf24; transform-origin: 50% 50%; animation: spin var(--sd, 30s) linear infinite; }
  .sat.sol.off .sun { animation: none; opacity: .4; }
  .sat.sol.on { animation: glow 3s ease-in-out infinite; }
  .sat .lvl { transition: transform 1.4s cubic-bezier(.2,.8,.2,1); }
  .sat .wave { animation: wave 3.2s linear infinite; }
  .sat .wave.w2 { animation-duration: 4.6s; animation-direction: reverse; opacity: .45; }
  .sat.bat .sc span { text-shadow: 0 1px 3px rgba(0,0,0,.55); color: #fff; font-size: 13px; }
  .sat.bat .ico { width: 14px; height: 14px; fill: #fff; opacity: .9; filter: drop-shadow(0 1px 2px rgba(0,0,0,.5)); }
  @container (max-width: 300px) { .sat { transform: scale(.78); transform-origin: bottom; } }
  .sat.veh { left: 0; top: 12px; bottom: auto; width: 72px; height: 72px; background: transparent; transform-origin: top left; animation: pop .5s cubic-bezier(.2,.9,.3,1.3); }
  .sat.veh::before, .sat.veh::after { content: ""; position: absolute; inset: 0; border-radius: 50%; border: 2px solid var(--vc, #22d3a0);
    animation: vping 2.4s ease-out infinite; opacity: 0; }
  .sat.veh::after { animation-delay: 1.2s; }
  .sat.veh .vbg { position: absolute; inset: 0; border-radius: 50%; background: color-mix(in srgb, var(--vc, #22d3a0) 14%, var(--card-background-color, #1c1c1c)); }
  .sat.veh .sa { stroke: var(--vc, #22d3a0); }
  .sat.veh .sc svg.car { width: 20px; height: 20px; fill: var(--vc, #22d3a0); animation: bob 2s ease-in-out infinite; }
  .sat.veh .sc span { font-size: 13px; }
  .vname { position: absolute; top: 100%; left: 50%; transform: translateX(-50%); margin-top: 4px; max-width: 120px; font-size: 11px; font-weight: 600;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--secondary-text-color); pointer-events: none; }
  @container (max-width: 300px) { .sat.veh { transform: scale(.78); } }
  .core { position: absolute; text-align: center; line-height: 1; pointer-events: none; }
  .core .val { font-size: 46px; font-weight: 700; letter-spacing: -1.5px; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .core .unit { font-size: 14px; font-weight: 600; color: var(--secondary-text-color); margin-top: 6px; letter-spacing: 1px; }
  .core .sub { max-width: 150px; font-size: 12px; color: var(--secondary-text-color); margin-top: 10px; display: flex; gap: 5px; justify-content: center; align-items: center; }
  .core .sub svg { width: 15px; height: 15px; fill: var(--a); }
  .live .core .sub svg.bolt { animation: zap 1.2s ease-in-out infinite; }

  .stats { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  .tile {
    flex: 1 1 100px; min-width: 0; padding: 10px 11px 9px; border-radius: 14px;
    background: color-mix(in srgb, var(--primary-text-color) 5%, transparent);
    border: 1px solid color-mix(in srgb, var(--primary-text-color) 7%, transparent);
  }
  .tile label {
    display: flex; align-items: center; gap: 5px; font-size: 10.5px; color: var(--secondary-text-color);
    text-transform: uppercase; letter-spacing: .5px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .tile label svg { width: 13px; height: 13px; fill: var(--a); flex: none; }
  .tile div { font-size: 17px; font-weight: 650; margin-top: 4px; color: var(--primary-text-color); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .tile small { font-size: 11px; font-weight: 500; color: var(--secondary-text-color); margin-left: 3px; }

  .controls { margin-top: 14px; display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .amps { display: flex; align-items: center; gap: 10px; }
  .amps .lbl { font-size: 12px; color: var(--secondary-text-color); flex: none; }
  .amps .lbl b { display: block; font-size: 17px; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .amps button.step {
    width: 34px; height: 34px; border-radius: 50%; border: 1px solid var(--divider-color);
    background: transparent; color: var(--primary-text-color); font-size: 18px; cursor: pointer; flex: none;
    transition: transform .15s, background .2s;
  }
  .amps button.step:active { transform: scale(.9); background: color-mix(in srgb, var(--a) 20%, transparent); }
  input[type=range] {
    -webkit-appearance: none; appearance: none; flex: 1; height: 6px; border-radius: 6px; outline: none; min-width: 0;
    background: linear-gradient(90deg, var(--a), var(--b)) 0 / var(--fill, 50%) 100% no-repeat, var(--divider-color);
  }
  input[type=range]::-webkit-slider-thumb {
    -webkit-appearance: none; width: 20px; height: 20px; border-radius: 50%; background: #fff;
    border: 3px solid var(--a); box-shadow: 0 2px 6px rgba(0,0,0,.35); cursor: pointer;
  }
  input[type=range]::-moz-range-thumb {
    width: 14px; height: 14px; border-radius: 50%; background: #fff; border: 3px solid var(--a); cursor: pointer;
  }
  .go {
    position: relative; overflow: hidden; border: 0; border-radius: 16px; padding: 14px;
    font-size: 15px; font-weight: 650; color: #fff; cursor: pointer; letter-spacing: .2px;
    background: linear-gradient(135deg, var(--a), var(--b));
    box-shadow: 0 6px 18px var(--glow, transparent);
    transition: transform .15s, box-shadow .3s, opacity .3s;
  }
  .go:active { transform: scale(.98); }
  .go[disabled] { opacity: .45; cursor: default; box-shadow: none; }
  .go.stop { background: linear-gradient(135deg, #f87171, #ef4444); box-shadow: 0 6px 18px rgba(239,68,68,.35); }
  .go::after {
    content: ""; position: absolute; top: 0; bottom: 0; width: 40%; left: -60%;
    background: linear-gradient(100deg, transparent, rgba(255,255,255,.28), transparent);
  }
  .live .go.stop::after { animation: sheen 3.2s ease-in-out infinite; }
  .solar { margin-top: 14px; padding: 12px; border-radius: 16px;
    background: color-mix(in srgb, #fbbf24 8%, transparent);
    border: 1px solid color-mix(in srgb, #fbbf24 22%, transparent); display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .solar .top { display: flex; align-items: center; gap: 8px; }
  .solar .top svg { width: 20px; height: 20px; fill: #fbbf24; flex: none; }
  .solar.on .top svg { animation: spin 14s linear infinite; }
  .solar .top b { font-size: 13px; color: var(--primary-text-color); }
  .solar .top span { margin-left: auto; font-size: 12px; color: var(--secondary-text-color); text-align: right; }
  .chips { display: flex; gap: 8px; flex-wrap: wrap; }
  .chip { flex: 1 1 120px; padding: 9px 10px; border-radius: 12px; font-size: 13px; font-weight: 600; cursor: pointer;
    color: var(--secondary-text-color); background: transparent; border: 1px solid var(--divider-color);
    transition: background .25s, color .25s, border-color .25s; }
  .chip.on { color: #1f1300; background: #fbbf24; border-color: #fbbf24; }
  .chip[disabled] { opacity: .4; cursor: default; }
  .off-row { display: flex; align-items: center; gap: 10px; font-size: 12px; color: var(--secondary-text-color); }
  .off-row b { flex: 1; text-align: center; font-size: 15px; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .off-row button { width: 30px; height: 30px; border-radius: 50%; border: 1px solid var(--divider-color); background: transparent;
    color: var(--primary-text-color); cursor: pointer; font-size: 16px; }
  .offline { text-align: center; color: var(--secondary-text-color); font-size: 13px; margin-top: 6px; }

  @keyframes vping { 0% { transform: scale(1); opacity: .65; } 100% { transform: scale(1.55); opacity: 0; } }
  @keyframes bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-1.5px); } }
  @keyframes pop { from { opacity: 0; transform: scale(.5); } }
  @keyframes wave { to { transform: translateX(-64px); } }
  @keyframes glow { 0%, 100% { box-shadow: 0 0 0 0 rgba(251,191,36,0); } 50% { box-shadow: 0 0 16px 2px rgba(251,191,36,.35); } }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes flow { to { stroke-dashoffset: -72; } }
  @keyframes halo { 0% { opacity: .5; transform: scale(.86); } 100% { opacity: 0; transform: scale(1.14); } }
  @keyframes ping { 75%, 100% { transform: scale(2.6); opacity: 0; } }
  @keyframes zap { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
  @keyframes breathe { 0%, 100% { opacity: .55; } 50% { opacity: 1; } }
  @keyframes sheen { 0%, 55% { left: -60%; } 100% { left: 130%; } }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
  }
`;

function fmt(n, digits) {
  return Number(n).toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

class DuosidaCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = null;
    this._hass = null;
    this._drag = false;
    this._built = false;
  }

  static getConfigElement() {
    return document.createElement("duosida-card-editor");
  }

  static getStubConfig() {
    return { type: "custom:duosida-card", prefix: "duosida" };
  }

  setConfig(config) {
    this._config = {
      prefix: "duosida",
      show_controls: true,
      show_stats: true,
      show_total: true,
      show_temperature: true,
      show_solar: true,
      entities: {},
      ...config,
    };
    this._built = false;
    this._solarBuilt = false;
    this._miniBuilt = false;
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._config) this._render();
  }

  getCardSize() {
    return this._config && this._config.show_controls ? 7 : 5;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4, rows: "auto" };
  }

  _t(key) {
    const lang = ((this._hass && this._hass.language) || "en").slice(0, 2);
    return (STRINGS[lang] || STRINGS.en)[key] || STRINGS.en[key] || key;
  }

  _id(role) {
    const own = this._config.entities && this._config.entities[role];
    if (own) return own;
    const p = this._config.prefix;
    // Cloud: the "accEnergy" counter jumps around; the report total is the real one.
    if (role === "total" && this._hass && this._cloudButton()) {
      const report = `sensor.${p}_totalconsumption`;
      if (this._hass.states[report]) return report;
    }
    const plain = DEFAULT_ENTITIES[role].replace("{p}", p);
    // entities created next to the device name: switch.duosida_charger_duosida_charging
    const named = DEFAULT_ENTITIES[role].replace("{p}_", `${p}_charger_${p}_`);
    if (this._hass && !this._hass.states[plain] && this._hass.states[named]) return named;
    return plain;
  }

  // Cloud entries have no charging switch: they have a start/stop button instead.
  _cloudButton() {
    if (this._state("switch")) return null;
    const own = this._config.entities && this._config.entities.switch;
    if (own && own.startsWith("button.")) return this._hass.states[own] ? own : null;
    const id = `button.${this._config.prefix}_start_stop_charging`;
    return this._hass.states[id] ? id : null;
  }

  // The status as the card knows it. The cloud version words it a little
  // differently ("Status.Charging", "Finished"); the local one uses OCPP names.
  _statusName() {
    const st = this._state("status");
    if (!st) return "unknown";
    let v = String(st.state).replace(/^Status\./, "");
    if (v === "Finished") v = "Finishing";
    return v;
  }

  _state(role) {
    return this._hass.states[this._id(role)];
  }

  _num(role) {
    const s = this._state(role);
    if (!s || s.state === "unavailable" || s.state === "unknown") return null;
    const v = Number(s.state);
    return Number.isFinite(v) ? v : null;
  }

  _fire(type, detail) {
    this.dispatchEvent(new CustomEvent(type, { detail, bubbles: true, composed: true }));
  }

  _build() {
    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="head" id="head">
          <div class="logo"><svg viewBox="0 0 24 24"><path d="${ICON_PLUG}"/></svg></div>
          <div class="title"><b id="name"></b><span id="plug"></span></div>
          <div class="mini" id="mini">
            <button class="mbtn" id="madj"><svg viewBox="0 0 24 24"><path d="${ICON_SUN}"/></svg></button>
            <button class="mbtn" id="mauto"><svg viewBox="0 0 24 24"><path d="${ICON_POWER}"/></svg></button>
          </div>
          <div class="pill"><i></i><em id="pilltxt" style="font-style:normal"></em></div>
        </div>
        <div class="hero">
          <svg class="ring" viewBox="0 0 240 240" aria-hidden="true">
            <defs>
              <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
                <stop id="g0" offset="0" stop-color="#64748b"/>
                <stop id="g1" offset="1" stop-color="#94a3b8"/>
              </linearGradient>
            </defs>
            <circle class="halo" cx="120" cy="120" r="104"/>
            <circle class="halo h2" cx="120" cy="120" r="104"/>
            <circle class="track" cx="120" cy="120" r="104"/>
            <circle class="arc" id="arc" cx="120" cy="120" r="104"
              transform="rotate(-90 120 120)" stroke-dasharray="653.45" stroke-dashoffset="653.45"/>
            <circle class="flow" cx="120" cy="120" r="88"/>
          </svg>
          <div class="sat veh" id="s-veh" style="display:none">
            <div class="vbg"></div>
            <svg viewBox="0 0 72 72"><circle class="st" cx="36" cy="36" r="32"/>
              <circle class="sa" id="v-arc" cx="36" cy="36" r="32" transform="rotate(-90 36 36)" stroke-dasharray="201.06" stroke-dashoffset="201.06"/></svg>
            <div class="sc"><svg class="car" viewBox="0 0 24 24"><path d="${ICON_CAR}"/></svg><span id="v-val">--</span></div>
            <div class="vname" id="v-name"></div>
          </div>
          <div class="sat left sol off" id="s-solar" style="display:none">
            <svg viewBox="0 0 64 64"><circle class="st" cx="32" cy="32" r="28"/>
              <circle class="sa" id="s-arc" cx="32" cy="32" r="28" transform="rotate(-90 32 32)" stroke-dasharray="175.93" stroke-dashoffset="175.93"/></svg>
            <div class="sc"><svg class="sun" viewBox="0 0 24 24"><path d="${ICON_SUN}"/></svg><span id="s-val">--</span></div>
          </div>
          <div class="sat right bat" id="s-batt" style="display:none">
            <svg viewBox="0 0 64 64"><defs><clipPath id="bc"><circle cx="32" cy="32" r="30"/></clipPath></defs>
              <g clip-path="url(#bc)"><g class="lvl" id="b-level" style="transform:translateY(64px)">
                <g class="wave w2"><path id="b-wave2" d="M0 5Q16 -1 32 5T64 5T96 5T128 5V80H0Z" fill="var(--bc,#22d3a0)"/></g>
                <g class="wave"><path d="M0 6Q16 0 32 6T64 6T96 6T128 6V80H0Z" fill="var(--bc,#22d3a0)" opacity=".85"/></g>
              </g></g>
              <circle class="st" cx="32" cy="32" r="30" style="stroke-width:3"/></svg>
            <div class="sc"><svg class="ico" viewBox="0 0 24 24"><path d="${ICON_BATT}"/></svg><span id="b-val">--</span></div>
          </div>
          <div class="core">
            <div class="val" id="val">--</div>
            <div class="unit" id="unit">kW</div>
            <div class="sub" id="sub"></div>
          </div>
        </div>
        <div class="stats" id="stats"></div>
        <div class="controls" id="controls"></div>
        <div class="solar" id="solar" style="display:none"></div>
      </ha-card>`;
    this.shadowRoot.getElementById("head").addEventListener("click", () => {
      this._fire("hass-more-info", { entityId: this._id("status") });
    });
    this._built = true;
    this._statsKey = null;
    this._controlsKey = null;
  }

  _render() {
    if (!this._built) this._build();
    const root = this.shadowRoot;
    const card = root.querySelector("ha-card");
    const cfg = this._config;

    const statusObj = this._state("status");
    const raw = statusObj ? this._statusName() : "unknown";
    const offline = !statusObj || raw === "unavailable";
    const key = offline ? "unknown" : PALETTE[raw] ? raw : "unknown";
    const [a, b, glow] = PALETTE[key];
    card.style.setProperty("--a", a);
    card.style.setProperty("--b", b);
    card.style.setProperty("--glow", glow);
    root.getElementById("g0").setAttribute("stop-color", a);
    root.getElementById("g1").setAttribute("stop-color", b);

    const charging = key === "Charging";
    const waiting = key === "SuspendedEV" || key === "SuspendedEVSE" || key === "Preparing";
    card.classList.toggle("live", charging);
    card.classList.toggle("waiting", waiting);

    // header
    root.getElementById("name").textContent = cfg.name || "Duosida";
    root.getElementById("pilltxt").textContent = offline
      ? this._t("offline")
      : this._t(raw === "unknown" ? "unknown" : raw);
    const plugged = this._state("plugged");
    const isPlugged = plugged && plugged.state === "on";
    const plugEl = root.getElementById("plug");
    if (plugged && plugged.state !== "unavailable") {
      plugEl.innerHTML = `<svg viewBox="0 0 24 24"><path d="${ICON_CAR}"/></svg>${this._t(
        isPlugged ? "plugged" : "unplugged"
      )}`;
    } else {
      plugEl.textContent = "";
    }

    // gauge
    const powerObj = this._state("power");
    let watts = this._num("power");
    if (watts !== null && powerObj && powerObj.attributes.unit_of_measurement === "kW") {
      watts *= 1000;
    }
    const maxA = this._num("max_current") || 32;
    const volts = this._num("voltage") || 230;
    const ceiling = Math.max(maxA * volts, 1);
    const ratio = watts === null ? 0 : Math.max(0, Math.min(1, watts / ceiling));
    const circumference = 653.45;
    const shown = charging ? ratio : waiting ? 0.04 : 0;
    root.getElementById("arc").setAttribute("stroke-dashoffset", String(circumference * (1 - shown)));
    const val = root.getElementById("val");
    const unit = root.getElementById("unit");
    const sub = root.getElementById("sub");
    if (offline || watts === null) {
      val.textContent = "--";
      unit.textContent = "kW";
      sub.textContent = "";
    } else {
      val.textContent = fmt(watts / 1000, watts >= 10000 ? 1 : 2);
      unit.textContent = "kW";
      const bolt = `<svg class="bolt" viewBox="0 0 24 24"><path d="${ICON_BOLT}"/></svg>`;
      const amps = this._num("current");
      sub.innerHTML =
        charging && amps !== null
          ? `${bolt}${fmt(amps, 1)} A`
          : !isPlugged && key === "Available"
          ? this._t("ev_hint")
          : "";
    }

    // statistics tiles (rebuilt only when the set changes)
    const tiles = [];
    const addTile = (role, label, icon, digits, unitText, scale = 1) => {
      const v = this._num(role);
      tiles.push({
        label,
        icon,
        text: v === null ? "--" : fmt(v * scale, digits),
        unit: v === null ? "" : unitText,
      });
    };
    if (cfg.show_stats) {
      addTile("voltage", this._t("voltage"), ICON_SINE, 0, "V");
      addTile("session", this._t("session"), ICON_BOLT, 2, "kWh");
      addTile("today", this._t("today"), ICON_BOLT, 2, "kWh");
      if (cfg.show_total) addTile("total", this._t("total"), ICON_BOLT, 1, "kWh");
      if (cfg.show_temperature) addTile("temperature", this._t("temperature"), ICON_TEMP, 0, "°C");
    }
    const statsEl = root.getElementById("stats");
    statsEl.style.display = tiles.length ? "" : "none";
    const statsKey = JSON.stringify(tiles);
    if (statsKey !== this._statsKey) {
      this._statsKey = statsKey;
      statsEl.innerHTML = tiles
        .map(
          (t) =>
            `<div class="tile"><label><svg viewBox="0 0 24 24"><path d="${t.icon}"/></svg>${t.label}</label>` +
            `<div>${t.text}<small>${t.unit}</small></div></div>`
        )
        .join("");
    }

    this._renderControls(offline, charging, waiting, isPlugged, maxA);
    this._renderSolar();
    this._renderSatellites();
    this._renderVehicle(charging);
  }

  _renderVehicle(charging) {
    const root = this.shadowRoot;
    const el = root.getElementById("s-veh");
    const list = Array.isArray(this._config.vehicles) ? this._config.vehicles : [];
    // the car that is charging: its own sensor is on (no sensor given: the only car)
    let found = null;
    if (charging) {
      for (const v of list) {
        if (!v) continue;
        const flag = v.charging ? this._hass.states[v.charging] : null;
        if (flag ? flag.state === "on" : list.length === 1) {
          found = v;
          break;
        }
      }
    }
    if (!found) {
      el.style.display = "none";
      this._vehKey = null;
      return;
    }
    el.style.display = "";
    const { v } = this._readSensor(found.soc);
    const pct = v === null ? null : Math.max(0, Math.min(100, v));
    const colour = pct === null ? "#22d3a0" : pct < 20 ? "#f87171" : pct < 50 ? "#fbbf24" : "#22d3a0";
    el.style.setProperty("--vc", colour);
    root.getElementById("v-arc").setAttribute("stroke-dashoffset", String(201.06 * (1 - (pct || 0) / 100)));
    root.getElementById("v-val").textContent = pct === null ? "--" : `${Math.round(pct)}%`;
    root.getElementById("v-name").textContent = found.name || "";
    el.title = `${found.name || ""} ${pct === null ? "" : Math.round(pct) + "%"}`.trim();
    el.onclick = () => {
      const id = found.soc || found.charging;
      if (id) this._fire("hass-more-info", { entityId: id });
    };
  }

  _renderSolar() {
    const el = this.shadowRoot.getElementById("solar");
    const adj = this._state("surplus_adjust");
    const auto = this._state("surplus_auto");
    const mini = this.shadowRoot.getElementById("mini");
    const compact = this._config.solar_style === "compact";
    const visible = this._config.show_solar && (adj || auto);
    mini.classList.toggle("show", !!(visible && compact));
    if (visible && compact) this._renderMini(adj, auto);
    // asked for solar controls but the switches are not there: say which ids were tried
    const wanted =
      this._config.show_solar &&
      (this._config.solar_style || this._config.solar_entity || this._config.battery_entity);
    if (!adj && !auto && wanted) {
      this._solarBuilt = false;
      el.classList.remove("on");
      el.style.display = "";
      el.innerHTML = `<div class="top"><span style="margin:0;text-align:left">${this._t("solar_missing")}<br>` +
        `<code>${this._id("surplus_adjust")}</code><br><code>${this._id("surplus_auto")}</code></span></div>`;
      return;
    }
    if (!visible || compact) {
      el.style.display = "none";
      return;
    }
    el.style.display = "";
    if (!this._solarBuilt) {
      this._solarBuilt = true;
      el.innerHTML = `
        <div class="top"><svg viewBox="0 0 24 24"><path d="${ICON_SUN}"/></svg><b id="stitle"></b><span id="sstat"></span></div>
        <div class="chips">
          <button class="chip" id="cadj"></button><button class="chip" id="cauto"></button>
        </div>
        <div class="off-row"><span id="olbl"></span>
          <button id="om" aria-label="-">&minus;</button><b id="oval"></b><button id="op" aria-label="+">+</button></div>`;
      const toggle = (role) => () => {
        const s = this._state(role);
        if (s) this._hass.callService("switch", s.state === "on" ? "turn_off" : "turn_on", { entity_id: this._id(role) });
      };
      el.querySelector("#cadj").addEventListener("click", toggle("surplus_adjust"));
      el.querySelector("#cauto").addEventListener("click", toggle("surplus_auto"));
      const bump = (d) => () => {
        const cur = this._num("surplus_offset") || 0;
        this._offsetPending = (this._offsetPending ?? cur) + d;
        this._paintOffset(this._offsetPending);
        clearTimeout(this._offTimer);
        this._offTimer = setTimeout(() => {
          this._hass.callService("number", "set_value", { entity_id: this._id("surplus_offset"), value: this._offsetPending });
          this._offsetPending = null;
        }, 600);
      };
      el.querySelector("#om").addEventListener("click", bump(-100));
      el.querySelector("#op").addEventListener("click", bump(100));
    }
    const root = this.shadowRoot;
    const on = (adj && adj.state === "on") || (auto && auto.state === "on");
    el.classList.toggle("on", !!on);
    root.getElementById("stitle").textContent = this._t("solar");
    const st = this._state("surplus_status");
    let text = st ? this._t("st_" + st.state) : "";
    if (st && (st.state === "starting_soon" || st.state === "stopping_soon") && st.attributes.seconds_left != null) {
      text += ` ${st.attributes.seconds_left} s`;
    }
    const avail = this._num("surplus_available");
    if (avail !== null && on) text += `${text ? " · " : ""}${fmt(avail / 1000, 2)} kW ${this._t("solar_available")}`;
    root.getElementById("sstat").textContent = text;
    const setChip = (id, state, label) => {
      const c = root.getElementById(id);
      c.textContent = label;
      c.classList.toggle("on", !!state && state.state === "on");
      c.disabled = !state || state.state === "unavailable";
    };
    setChip("cadj", adj, this._t("solar_adjust"));
    setChip("cauto", auto, this._t("solar_auto"));
    root.getElementById("olbl").textContent = this._t("solar_offset");
    if (this._offsetPending == null) this._paintOffset(this._num("surplus_offset") || 0);
  }

  _readSensor(id) {
    const st = id ? this._hass.states[id] : null;
    if (!st || st.state === "unavailable" || st.state === "unknown") return { st, v: null };
    const v = Number(st.state);
    return { st, v: Number.isFinite(v) ? v : null };
  }

  _renderSatellites() {
    const root = this.shadowRoot;
    const cfg = this._config;
    // solar production
    const solEl = root.getElementById("s-solar");
    if (cfg.solar_entity) {
      solEl.style.display = "";
      const { st, v } = this._readSensor(cfg.solar_entity);
      let kw = v;
      if (kw !== null) {
        const unit = st.attributes.unit_of_measurement;
        kw = unit === "W" ? kw / 1000 : unit === "MW" ? kw * 1000 : kw;
      }
      const max = Number(cfg.solar_max) > 0 ? Number(cfg.solar_max) : 5;
      const ratio = kw === null ? 0 : Math.max(0, Math.min(1, kw / max));
      root.getElementById("s-arc").setAttribute("stroke-dashoffset", String(175.93 * (1 - ratio)));
      root.getElementById("s-val").textContent = kw === null ? "--" : `${fmt(kw, kw >= 10 ? 1 : 2)} kW`.replace(" kW", "");
      solEl.classList.toggle("on", kw !== null && kw > 0.05);
      solEl.classList.toggle("off", !(kw !== null && kw > 0.05));
      // the more production, the faster the sun turns
      solEl.style.setProperty("--sd", `${Math.round(30 - ratio * 24)}s`);
      solEl.title = `${this._t("solar_prod")}: ${kw === null ? "--" : fmt(kw, 2) + " kW"}`;
      if (!solEl._wired) {
        solEl._wired = true;
        solEl.addEventListener("click", () => this._fire("hass-more-info", { entityId: cfg.solar_entity }));
      }
    } else {
      solEl.style.display = "none";
    }
    // house battery
    const batEl = root.getElementById("s-batt");
    if (cfg.battery_entity) {
      batEl.style.display = "";
      const { v } = this._readSensor(cfg.battery_entity);
      const pct = v === null ? 0 : Math.max(0, Math.min(100, v));
      const colour = pct < 20 ? "#f87171" : pct < 50 ? "#fbbf24" : "#22d3a0";
      batEl.style.setProperty("--bc", colour);
      root.getElementById("b-level").style.transform = `translateY(${(1 - pct / 100) * 58 + 3}px)`;
      root.getElementById("b-val").textContent = v === null ? "--" : `${Math.round(pct)}%`;
      batEl.title = `${this._t("house_battery")}: ${v === null ? "--" : Math.round(pct) + "%"}`;
      if (!batEl._wired) {
        batEl._wired = true;
        batEl.addEventListener("click", () => this._fire("hass-more-info", { entityId: cfg.battery_entity }));
      }
    } else {
      batEl.style.display = "none";
    }
  }

  _renderMini(adj, auto) {
    const root = this.shadowRoot;
    if (!this._miniBuilt) {
      this._miniBuilt = true;
      const toggle = (role) => (ev) => {
        ev.stopPropagation();
        const st = this._state(role);
        if (st) this._hass.callService("switch", st.state === "on" ? "turn_off" : "turn_on", { entity_id: this._id(role) });
      };
      root.getElementById("madj").addEventListener("click", toggle("surplus_adjust"));
      root.getElementById("mauto").addEventListener("click", toggle("surplus_auto"));
    }
    const set = (id, st, label) => {
      const b = root.getElementById(id);
      b.classList.toggle("on", !!st && st.state === "on");
      b.disabled = !st || st.state === "unavailable";
      b.title = label;
      b.setAttribute("aria-label", label);
    };
    set("madj", adj, this._t("solar_adjust"));
    set("mauto", auto, this._t("solar_auto"));
  }

  _paintOffset(v) {
    this.shadowRoot.getElementById("oval").textContent = `${v > 0 ? "+" : ""}${fmt(v, 0)} W`;
  }

  _renderControls(offline, charging, waiting, isPlugged, maxA) {
    const el = this.shadowRoot.getElementById("controls");
    if (!this._config.show_controls) {
      el.style.display = "none";
      return;
    }
    el.style.display = "";
    const sw = this._state("switch");
    const btn = this._cloudButton();
    const num = this._state("max_current");
    const stat = this._state("status");
    const running = sw ? sw.state === "on" : !!btn && !!stat && this._statusName() === "Charging";
    const canSwitch = sw
      ? sw.state !== "unavailable"
      : !!btn && this._hass.states[btn].state !== "unavailable";
    const canAmps = !!num && num.state !== "unavailable";
    const min = (num && Number(num.attributes.min)) || 6;
    const max = (num && Number(num.attributes.max)) || 32;
    const plugEntity = this._state("plugged");
    const knownNoCar =
      !!plugEntity && plugEntity.state === "off" && !running;
    const label = this._t(running ? "stop" : knownNoCar ? "connect_car" : "start");

    const layout = `${canAmps}|${min}|${max}`;
    if (layout !== this._controlsKey) {
      this._controlsKey = layout;
      el.innerHTML =
        (canAmps
          ? `<div class="amps">
              <div class="lbl">${this._t("max_current")}<b id="ampval"></b></div>
              <button class="step" id="minus" aria-label="-">&minus;</button>
              <input type="range" id="range" min="${min}" max="${max}" step="1">
              <button class="step" id="plus" aria-label="+">+</button>
            </div>`
          : "") +
        `<button class="go" id="go"></button>`;
      const range = el.querySelector("#range");
      if (range) {
        range.addEventListener("input", () => {
          this._drag = true;
          this._paintAmps(Number(range.value), min, max);
        });
        range.addEventListener("change", () => {
          this._drag = false;
          this._setAmps(Number(range.value));
        });
        el.querySelector("#minus").addEventListener("click", () => this._stepAmps(-1, min, max));
        el.querySelector("#plus").addEventListener("click", () => this._stepAmps(1, min, max));
      }
      const go = el.querySelector("#go");
      if (go) {
        go.addEventListener("click", () => {
          const s = this._state("switch");
          const b = this._cloudButton();
          if (!s && b) {
            this._hass.callService("button", "press", { entity_id: b });
            return;
          }
          this._hass.callService("switch", s && s.state === "on" ? "turn_off" : "turn_on", {
            entity_id: this._id("switch"),
          });
        });
      }
    }
    if (canAmps && !this._drag) {
      const current = Number(num.state);
      this._paintAmps(Number.isFinite(current) ? current : maxA, min, max);
    }
    const go = el.querySelector("#go");
    if (go) {
      go.textContent = label;
      go.classList.toggle("stop", running);
      go.disabled = offline || !canSwitch || knownNoCar;
    }
  }

  _paintAmps(value, min, max) {
    const root = this.shadowRoot;
    const range = root.getElementById("range");
    if (!range) return;
    range.value = String(value);
    range.style.setProperty("--fill", `${((value - min) / (max - min)) * 100}%`);
    root.getElementById("ampval").textContent = `${value} A`;
  }

  _stepAmps(delta, min, max) {
    const range = this.shadowRoot.getElementById("range");
    const next = Math.max(min, Math.min(max, Number(range.value) + delta));
    this._paintAmps(next, min, max);
    clearTimeout(this._stepTimer);
    this._stepTimer = setTimeout(() => this._setAmps(next), 500);
  }

  _setAmps(value) {
    this._hass.callService("number", "set_value", {
      entity_id: this._id("max_current"),
      value,
    });
  }
}

class DuosidaCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = { prefix: "duosida", ...config };
    this._render();
    this._renderEntities();
    this._renderVehicles(false);
  }

  set hass(hass) {
    this._hass = hass;
    if (this._form) this._form.hass = hass;
    if (this._entForm) this._entForm.hass = hass;
    (this._rows || []).forEach((f) => (f.hass = hass));
  }

  _emit() {
    this.dispatchEvent(
      new CustomEvent("config-changed", { detail: { config: this._config }, bubbles: true, composed: true })
    );
  }

  // Optional per-entity overrides. An empty picker keeps the automatic match by prefix.
  _renderEntities() {
    if (!this._entBox) {
      const box = document.createElement("details");
      box.style.cssText = "margin-top:16px";
      const sum = document.createElement("summary");
      sum.textContent = this._t("editor_entities");
      sum.style.cssText = "font-weight:600;cursor:pointer;color:var(--primary-text-color);margin-bottom:8px";
      const hint = document.createElement("div");
      hint.textContent = this._t("editor_entities_hint");
      hint.style.cssText = "font-size:12px;color:var(--secondary-text-color);margin:6px 0 10px";
      const form = document.createElement("ha-form");
      const dom = (role) => DEFAULT_ENTITIES[role].split(".")[0];
      form.schema = Object.keys(DEFAULT_ENTITIES).map((role) => ({
        name: role,
        selector: { entity: { domain: dom(role) } },
      }));
      form.computeLabel = (schema) => this._t(`ent_${schema.name}`);
      form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const entities = {};
        Object.entries(ev.detail.value || {}).forEach(([k, v]) => {
          if (v) entities[k] = v;
        });
        const next = { ...this._config };
        if (Object.keys(entities).length) next.entities = entities;
        else delete next.entities;
        this._config = next;
        this._emit();
      });
      box.append(sum, hint, form);
      this.appendChild(box);
      this._entBox = box;
      this._entForm = form;
    }
    this._entForm.hass = this._hass;
    this._entForm.data = { ...(this._config.entities || {}) };
    // keep the vehicle list below this section
    if (this._vehBox) this.appendChild(this._vehBox);
  }

  _vehicles() {
    return Array.isArray(this._config.vehicles) ? this._config.vehicles : [];
  }

  // One small form per car, plus add / remove buttons: works on any Home Assistant version.
  _renderVehicles(force) {
    if (!this._vehBox) {
      this._vehBox = document.createElement("div");
      this._vehBox.style.cssText = "margin-top:16px";
      this.appendChild(this._vehBox);
    }
    const list = this._vehicles();
    if (!force && this._rows && this._rows.length === list.length) {
      this._rows.forEach((f, i) => (f.data = { ...list[i] }));
      return;
    }
    const box = this._vehBox;
    box.innerHTML = "";
    const title = document.createElement("div");
    title.textContent = this._t("editor_vehicles");
    title.style.cssText = "font-weight:600;margin-bottom:8px;color:var(--primary-text-color)";
    box.appendChild(title);
    const label = (schema) =>
      this._t({ name: "vehicle_name", charging: "vehicle_charging", soc: "vehicle_soc" }[schema.name]);
    const schema = [
      { name: "name", selector: { text: {} } },
      { name: "charging", selector: { entity: { domain: "binary_sensor" } } },
      { name: "soc", selector: { entity: { domain: "sensor" } } },
    ];
    const btn = (text, onClick) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = text;
      b.style.cssText =
        "padding:8px 14px;border-radius:10px;border:1px solid var(--divider-color);background:transparent;" +
        "color:var(--primary-text-color);cursor:pointer;font:inherit";
      b.addEventListener("click", onClick);
      return b;
    };
    this._rows = list.map((car, i) => {
      const row = document.createElement("div");
      row.style.cssText =
        "border:1px solid var(--divider-color);border-radius:12px;padding:12px;margin-bottom:10px";
      const form = document.createElement("ha-form");
      form.hass = this._hass;
      form.schema = schema;
      form.computeLabel = label;
      form.data = { ...car };
      form.addEventListener("value-changed", (ev) => {
        ev.stopPropagation();
        const next = this._vehicles().slice();
        next[i] = { ...next[i], ...ev.detail.value };
        this._config = { ...this._config, vehicles: next };
        this._emit();
      });
      row.appendChild(form);
      row.appendChild(
        btn(this._t("remove_vehicle"), () => {
          const next = this._vehicles().filter((_, j) => j !== i);
          this._config = { ...this._config, vehicles: next };
          if (!next.length) delete this._config.vehicles;
          this._emit();
          this._renderVehicles(true);
        })
      );
      box.appendChild(row);
      return form;
    });
    box.appendChild(
      btn(`+ ${this._t("add_vehicle")}`, () => {
        this._config = { ...this._config, vehicles: [...this._vehicles(), { name: "" }] };
        this._emit();
        this._renderVehicles(true);
      })
    );
  }

  _t(key) {
    const lang = ((this._hass && this._hass.language) || "en").slice(0, 2);
    return (STRINGS[lang] || STRINGS.en)[key] || STRINGS.en[key] || key;
  }

  _render() {
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (schema) => this._t(`editor_${schema.name.replace("show_", "")}`);
      this._form.addEventListener("value-changed", (ev) => {
        this._config = { ...this._config, ...ev.detail.value };
        this.dispatchEvent(
          new CustomEvent("config-changed", {
            detail: { config: this._config },
            bubbles: true,
            composed: true,
          })
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = [
      { name: "name", selector: { text: {} } },
      { name: "prefix", selector: { text: {} } },
      { name: "show_controls", selector: { boolean: {} } },
      { name: "show_stats", selector: { boolean: {} } },
      { name: "show_total", selector: { boolean: {} } },
      { name: "show_temperature", selector: { boolean: {} } },
      { name: "show_solar", selector: { boolean: {} } },
      { name: "solar_entity", selector: { entity: { domain: "sensor" } } },
      { name: "solar_max", selector: { number: { min: 1, max: 30, step: 0.5, mode: "box" } } },
      { name: "battery_entity", selector: { entity: { domain: "sensor" } } },
      {
        name: "solar_style",
        selector: {
          select: {
            mode: "dropdown",
            options: [
              { value: "full", label: this._t("style_full") },
              { value: "compact", label: this._t("style_compact") },
            ],
          },
        },
      },
    ];
    this._form.data = {
      show_controls: true,
      show_stats: true,
      show_total: true,
      show_temperature: true,
      show_solar: true,
      solar_style: "full",
      ...this._config,
    };
  }
}

if (!customElements.get("duosida-card")) {
  customElements.define("duosida-card", DuosidaCard);
  customElements.define("duosida-card-editor", DuosidaCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "duosida-card",
    name: "Duosida EV Charger",
    description: "Animated card for the Duosida local integration.",
    preview: true,
    documentationURL: "https://github.com/jello1974/duosidaEV-home-assistant",
  });
  // eslint-disable-next-line no-console
  console.info(`%c DUOSIDA-CARD %c ${CARD_VERSION} `, "background:#22d3a0;color:#000", "");
}
