from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response, HTMLResponse
from datetime import datetime, timezone
import random

app = FastAPI(
    title="Smart Home Monitoring API",
    version="1.0.0"
)

REQUESTS = Counter("app_requests_total", "Total API requests")

CAMERA_ONLINE = Gauge(
    "smart_home_camera_online",
    "Camera online status",
    ["device"]
)

MOTION_DETECTED = Gauge(
    "smart_home_motion_detected",
    "Motion detected status",
    ["device"]
)

PLUG_POWER = Gauge(
    "smart_home_plug_power_watts",
    "Smart plug power usage",
    ["device"]
)

PLUG_STATUS = Gauge(
    "smart_home_plug_status",
    "Smart plug on/off status",
    ["device"]
)

ONLINE_DEVICES = Gauge(
    "smart_home_online_devices",
    "Total number of active smart home devices"
)

devices = {
    "cam_1": {
        "type": "camera",
        "online": True,
        "motion_detected": False,
        "privacy_mode": False,
        "last_seen": ""
    },
    "cam_2": {
        "type": "camera",
        "online": True,
        "motion_detected": False,
        "privacy_mode": True,
        "last_seen": ""
    },
    "plug_1": {
        "type": "plug",
        "online": True,
        "power_on": True,
        "power_watts": 15,
        "schedule_enabled": True
    },
    "plug_2": {
        "type": "plug",
        "online": True,
        "power_on": False,
        "power_watts": 0,
        "schedule_enabled": False
    }
}


def update_metrics():
    for name, data in devices.items():
        if data["type"] == "camera":
            if data["online"]:
                data["motion_detected"] = random.choice([True, False, False])
            else:
                data["motion_detected"] = False

            data["last_seen"] = datetime.now(timezone.utc).isoformat()

            CAMERA_ONLINE.labels(device=name).set(1 if data["online"] else 0)
            MOTION_DETECTED.labels(device=name).set(
                1 if data["motion_detected"] else 0
            )

        if data["type"] == "plug":
            if data["power_on"]:
                data["power_watts"] = random.randint(10, 50)
            else:
                data["power_watts"] = 0

            PLUG_STATUS.labels(device=name).set(1 if data["power_on"] else 0)
            PLUG_POWER.labels(device=name).set(data["power_watts"])

    online_devices = sum(
        1 for device in devices.values()
        if is_device_active(device)
    )

    ONLINE_DEVICES.set(online_devices)


def is_device_active(device):
    if device["type"] == "camera":
        return device["online"]

    if device["type"] == "plug":
        return device["power_on"]

    return False


@app.get("/", response_class=HTMLResponse)
def root():
    update_metrics()
    REQUESTS.inc()

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Smart Home Monitoring</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #0f172a;
                color: white;
                margin: 0;
                padding: 30px;
            }}

            h1 {{
                margin-bottom: 30px;
            }}

            .grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
                gap: 20px;
            }}

            .card {{
                border-radius: 18px;
                padding: 20px;
                box-shadow: 0 10px 25px rgba(0,0,0,0.3);
                transition: 0.25s;
            }}

            .card-on {{
                background: #14532d;
                border: 1px solid #22c55e;
            }}

            .card-off {{
                background: #374151;
                border: 1px solid #6b7280;
                opacity: 0.75;
            }}

            .online {{
                color: #86efac;
                font-weight: bold;
            }}

            .offline {{
                color: #d1d5db;
                font-weight: bold;
            }}

            .value {{
                color: #bfdbfe;
                font-weight: bold;
            }}

            button {{
                background: #2563eb;
                color: white;
                border: none;
                padding: 10px 14px;
                border-radius: 10px;
                cursor: pointer;
                margin-top: 10px;
                font-weight: bold;
            }}

            button:hover {{
                background: #1d4ed8;
            }}

            .developer-tools {{
                margin-top: 40px;
            }}

            .dev-btn {{
                background: #374151;
                color: white;
                border: none;
                padding: 12px 18px;
                border-radius: 10px;
                cursor: pointer;
                font-weight: bold;
            }}

            .tools-panel {{
                display: none;
                margin-top: 15px;
            }}

            .tools-panel a {{
                background: #2563eb;
                color: white;
                text-decoration: none;
                padding: 10px 16px;
                border-radius: 10px;
                margin-right: 10px;
                display: inline-block;
            }}
        </style>
    </head>

    <body>

        <h1>Smart Home Monitoring Platform</h1>

        <div class="grid">

            <div id="card-cam_1" class="card {"card-on" if is_device_active(devices["cam_1"]) else "card-off"}">
                <h2>Cam 1</h2>
                <p>Status:
                    <span id="status-cam_1" class="{"online" if devices["cam_1"]["online"] else "offline"}">
                        {"ONLINE" if devices["cam_1"]["online"] else "OFFLINE"}
                    </span>
                </p>
                <p>Motion detected:
                    <span id="motion-cam_1" class="value">
                        {devices["cam_1"]["motion_detected"]}
                    </span>
                </p>
                <p>Privacy mode:
                    <span class="value">
                        {devices["cam_1"]["privacy_mode"]}
                    </span>
                </p>
                <button onclick="toggleDevice('cam_1')">Turn ON / OFF</button>
            </div>

            <div id="card-cam_2" class="card {"card-on" if is_device_active(devices["cam_2"]) else "card-off"}">
                <h2>Cam 2</h2>
                <p>Status:
                    <span id="status-cam_2" class="{"online" if devices["cam_2"]["online"] else "offline"}">
                        {"ONLINE" if devices["cam_2"]["online"] else "OFFLINE"}
                    </span>
                </p>
                <p>Motion detected:
                    <span id="motion-cam_2" class="value">
                        {devices["cam_2"]["motion_detected"]}
                    </span>
                </p>
                <p>Privacy mode:
                    <span class="value">
                        {devices["cam_2"]["privacy_mode"]}
                    </span>
                </p>
                <button onclick="toggleDevice('cam_2')">Turn ON / OFF</button>
            </div>

            <div id="card-plug_1" class="card {"card-on" if is_device_active(devices["plug_1"]) else "card-off"}">
                <h2>Plug 1</h2>
                <p>Status:
                    <span id="status-plug_1" class="{"online" if devices["plug_1"]["power_on"] else "offline"}">
                        {"ON" if devices["plug_1"]["power_on"] else "OFF"}
                    </span>
                </p>
                <p>Power:
                    <span id="power-plug_1" class="value">
                        {devices["plug_1"]["power_watts"]} W
                    </span>
                </p>
                <p>Schedule enabled:
                    <span class="value">
                        {devices["plug_1"]["schedule_enabled"]}
                    </span>
                </p>
                <button onclick="toggleDevice('plug_1')">Turn ON / OFF</button>
            </div>

            <div id="card-plug_2" class="card {"card-on" if is_device_active(devices["plug_2"]) else "card-off"}">
                <h2>Plug 2</h2>
                <p>Status:
                    <span id="status-plug_2" class="{"online" if devices["plug_2"]["power_on"] else "offline"}">
                        {"ON" if devices["plug_2"]["power_on"] else "OFF"}
                    </span>
                </p>
                <p>Power:
                    <span id="power-plug_2" class="value">
                        {devices["plug_2"]["power_watts"]} W
                    </span>
                </p>
                <p>Schedule enabled:
                    <span class="value">
                        {devices["plug_2"]["schedule_enabled"]}
                    </span>
                </p>
                <button onclick="toggleDevice('plug_2')">Turn ON / OFF</button>
            </div>

        </div>

        <div class="developer-tools">
            <button class="dev-btn" onclick="toggleTools()">
                Developer Tools
            </button>

            <div id="tools-panel" class="tools-panel">
                <a href="/docs" target="_blank">API Docs</a>
                <a href="#" onclick="openTool(3000); return false;">Grafana</a>
                <a href="#" onclick="openTool(9090); return false;">Prometheus</a>
            </div>
        </div>

        <script>
            async function toggleDevice(deviceId) {{
                const response = await fetch(`/toggle/${{deviceId}}`, {{
                    method: "POST"
                }});

                const result = await response.json();
                const device = result.data;

                const card = document.getElementById(`card-${{deviceId}}`);
                const status = document.getElementById(`status-${{deviceId}}`);

                let active = false;

                if (device.type === "camera") {{
                    active = device.online;
                    status.innerText = active ? "ONLINE" : "OFFLINE";
                }}

                if (device.type === "plug") {{
                    active = device.power_on;
                    status.innerText = active ? "ON" : "OFF";

                    const power = document.getElementById(`power-${{deviceId}}`);
                    power.innerText = device.power_watts + " W";
                }}

                if (active) {{
                    card.classList.remove("card-off");
                    card.classList.add("card-on");
                    status.classList.remove("offline");
                    status.classList.add("online");
                }} else {{
                    card.classList.remove("card-on");
                    card.classList.add("card-off");
                    status.classList.remove("online");
                    status.classList.add("offline");
                }}
            }}

            function openTool(port) {{
                const protocol = window.location.protocol;
                const host = window.location.hostname;
                window.open(`${{protocol}}//${{host}}:${{port}}`, "_blank");
            }}

            function toggleTools() {{
                const panel = document.getElementById("tools-panel");

                if (panel.style.display === "block") {{
                    panel.style.display = "none";
                }} else {{
                    panel.style.display = "block";
                }}
            }}
        </script>

    </body>
    </html>
    """


@app.post("/toggle/{device_id}")
def toggle_device(device_id: str):
    REQUESTS.inc()

    if device_id not in devices:
        raise HTTPException(status_code=404, detail="Device not found")

    device = devices[device_id]

    if device["type"] == "camera":
        device["online"] = not device["online"]

        if not device["online"]:
            device["motion_detected"] = False

    if device["type"] == "plug":
        device["power_on"] = not device["power_on"]

        if device["power_on"]:
            device["power_watts"] = random.randint(10, 50)
        else:
            device["power_watts"] = 0

    update_metrics()

    return {
        "device": device_id,
        "status": "updated",
        "data": device
    }


@app.get("/health")
def health():
    REQUESTS.inc()
    return {"status": "healthy"}


@app.get("/version")
def version():
    REQUESTS.inc()
    return {"version": "1.0.0"}


@app.get("/cameras")
def cameras():
    REQUESTS.inc()
    update_metrics()
    return {
        "cam_1": devices["cam_1"],
        "cam_2": devices["cam_2"]
    }


@app.get("/plugs")
def plugs():
    REQUESTS.inc()
    update_metrics()
    return {
        "plug_1": devices["plug_1"],
        "plug_2": devices["plug_2"]
    }


@app.get("/devices")
def all_devices():
    REQUESTS.inc()
    update_metrics()
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "devices": devices
    }


@app.get("/status")
def status():
    REQUESTS.inc()
    update_metrics()

    online_devices = sum(
        1 for d in devices.values()
        if is_device_active(d)
    )

    return {
        "system": "online",
        "online_devices": online_devices,
        "total_devices": len(devices)
    }


@app.get("/metrics")
def metrics():
    update_metrics()
    return Response(
        generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
