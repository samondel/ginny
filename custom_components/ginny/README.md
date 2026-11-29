"""Ginny Generator — Home Assistant custom integration.

Tracks the Ginny backup generator (generator.approximately.ca) and lets you
turn it on and off from HA.

How it works
------------
You configure the integration with a single **base URL** (http or https) that
reaches the generator's control server. The default is the nginx reverse proxy:

  https://ginny.approximately.ca   →   http://generator.approximately.ca:8080

That server exposes:

  GET  /        HTML page containing <div id='status'>Running|Stopped</div>
  POST /toggle  {"ok": true}   flips the relay

Any reachable URL works — the default proxy, or the Pi directly
(`http://generator.approximately.ca:8080`), or your own proxy.

Relay is fail-safe: open (pin hi) = generator STOPPED, closed (pin lo) =
generator RUNNING. So "Running" in the HTML == relay closed == Ginny is
actually generating.

The integration exposes:
  - binary_sensor.ginny_generator_running  (device_class=running)
  - switch.ginny_generator                 (on = generator running)

The Pi only exposes a *toggle*, so the switch keeps a local best-known state,
syncs it from the real status on every action and periodically (every 1 min),
and never blindly toggles when it already believes it's in the requested
state. The binary sensor polls every 15 s.

Install
-------
From the zip (attached with this delivery):
1. `unzip ginny-homeassistant.zip` → a `ginny-homeassistant/` folder.
2. Move it to `<HA config dir>/custom_components/ginny` (rename the folder):
       mv ginny-homeassistant <HA config dir>/custom_components/ginny
3. Restart Home Assistant.

(Or just copy the `ginny-homeassistant/` folder from this workspace to the
same location, renaming to `ginny`.)
4. Settings → Devices & Services → Add Integration → search "Ginny Generator".
5. Enter the base URL — the default `https://ginny.approximately.ca` is
   pre-filled (the nginx reverse proxy to the generator Pi).

The HA host must be able to reach that URL (https via the proxy, or the Pi
directly). No credentials needed — the server has no auth.

Caveats
-------
- If the Pi is unreachable, the sensor/switch report unavailable (they do not
  guess a state).
- The toggle endpoint is a blind flip. If something else on the Pi flips the
  relay (e.g. a Tuesday-morning test, or the power-fail fail-safe), the
  switch will resync to the real state on its next poll.
- This is a *custom* integration, not in the HA core. It will not be
  auto-updated; re-copy the folder if you change the Pi's server.

Files
-----
  __init__.py       entry setup/unload, wires the API into hass.data
  const.py          DOMAIN / NAME constants
  ginny.py          GinnyApi — aiohttp client (get_status / toggle)
  binary_sensor.py  running-state sensor (15 s poll)
  switch.py         on/off switch with local-state + resync logic
  config_flow.py    UI config flow (host/port form, reachability check)
  manifest.json     HA manifest
  test_offline.py   standalone smoke test (no HA required)

"""
