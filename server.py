#!/usr/bin/env python3
import bottle
import subprocess
import sys

@bottle.get("/")
def index():
    relay_state = get_relay_state()
    generator_state = get_generator_state()
    return bottle.template(
        "<!DOCTYPE html>"
        "<html lang='en'>"
        "<head>"
        "<meta charset='UTF-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1.0'>"
        "<meta http-equiv='refresh' content='5'>"
        "<title>{{ page_title }}</title>"
        "<style>"
        "body {"
        "  display: flex; flex-direction: column;"
        "  align-items: center; justify-content: center;"
        "  font-family: system-ui, sans-serif;"
        "  background: #1a1a2e; color: #eee;"
        "}"
        "h1 { margin-bottom: 0.5em; font-weight: 300; }"
        "table {"
        "  border-collapse: collapse; margin: 1.5em 0;"
        "}"
        "td {"
        "  padding: 8px 16px; font-size: 1.4em;"
        "  text-transform: uppercase; letter-spacing: 0.1em;"
        "}"
        "td:first-child { width: 40px; text-align: center; }"
        ".status-dot {"
        "  width: 16px; height: 16px; border-radius: 50%;"
        "  display: inline-block;"
        "}"
        ".dot-green { background-color: #2ecc71; box-shadow: 0 0 8px #2ecc71; }"
        ".dot-red { background-color: #e74c3c; box-shadow: 0 0 8px #e74c3c; }"
        "button {"
        "  border: none; padding: 18px 48px; font-size: 1.2em;"
        "  border-radius: 12px; cursor: pointer; color: #fff;"
        "  text-transform: uppercase; letter-spacing: 0.05em;"
        "  transition: background-color 0.3s ease, transform 0.1s ease;"
        "  min-width: 200px; }"
        "button:hover { filter: brightness(1.1); }"
        "button:active { transform: scale(0.97); }"
        ".running { background-color: #e74c3c; }"
        ".stopped { background-color: #2ecc71; }"
        "</style>"
        "</head><body>"
        "<h1>Ginny Control</h1>"
        "<table>"
        "  <tr>"
        "    <td><span class='status-dot {{ generator_dot_class }}'></span></td>"
        "    <td>{{ generator_status_label }}</td>"
        "  </tr>"
        "  <tr>"
        "    <td><span class='status-dot {{ relay_dot_class }}'></span></td>"
        "    <td>{{ relay_status_label }}</td>"
        "  </tr>"
        "</table>"
        "<button class='{{ btn_class }}' onclick='toggle()'>"
        "    {{ action_text }}"
        "</button>"
        "<script>"
        "function toggle() {"
        "  fetch('/toggle', { method: 'POST' })"
        "    .then(r => r.json())"
        "    .then(data => location.reload());"
        "}"
        "</script>"
        "</body></html>",
        page_title=generator_state["title"],
        generator_status_label=generator_state["label"],
        generator_dot_class=generator_state["dot_class"],
        relay_status_label=relay_state["label"],
        relay_dot_class=relay_state["dot_class"],
        action_text=relay_state["action"],
        btn_class=relay_state["btn_class"],
    )


@bottle.post("/toggle")
def toggle():
    relay_state = get_relay_state()
    sys.stdout.write(relay_state["current"])
    if relay_state["current"] == "lo":  # stopped, so start
        subprocess.run(["/usr/bin/pinctrl", "set", "26", "op", "dh"], check=True)
    else:  # running, so stop
        subprocess.run(["/usr/bin/pinctrl", "set", "26", "op", "dl"], check=True)
    bottle.response.content_type = "application/json"
    return '{"ok": true}'

def get_generator_state():
    try:
        result = subprocess.run(
            ["/usr/bin/pinctrl", "get", "17"],
            capture_output=True, text=True, timeout=5, check=True,
        )
        level = result.stdout.strip().split()[4]
    except Exception:
        level = None

    if level == "hi":
        return {
            "current": "hi",
            "title": "Ginny Running",
            "label": "Generator Running",
            "dot_class": "dot-green",
        }
    else:
        return {
            "current": "lo",
            "title": "Ginny Stopped",
            "label": "Generator Stopped",
            "dot_class": "dot-red",
        }

def get_relay_state():
    try:
        result = subprocess.run(
            ["/usr/bin/pinctrl", "get", "26"],
            capture_output=True, text=True, timeout=5, check=True,
        )
        level = result.stdout.strip().split()[5]
    except Exception:
        level = None

    if level == "lo":
        return {
            "current": "lo",
            "label": "Relay Off",
            "dot_class": "dot-red",
            "action": "Turn Relay On",
            "btn_class": "stopped",
        }
    else:
        return {
            "current": "hi",
            "label": "Relay On",
            "dot_class": "dot-green",
            "action": "Turn Relay Off",
            "btn_class": "running",
        }


if __name__ == "__main__":
    bottle.run(host="0.0.0.0", port=8080, debug=False)
