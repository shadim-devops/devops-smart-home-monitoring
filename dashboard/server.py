"""Local smart home dashboard. Run with python3 dashboard/server.py."""
import json
import math
import os
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
API = os.getenv("FASTAPI_URL", "http://127.0.0.1:8000")
PROM = os.getenv("PROMETHEUS_URL", "http://127.0.0.1:9090")
GRAF = os.getenv("GRAFANA_URL", "http://127.0.0.1:3000")


def read(url):
    try:
        with urlopen(url, timeout=2) as response:
            data = json.loads(response.read(2_000_000))
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def snapshot():
    end = int(time.time())
    params = urlencode(dict(query='{job="smart-home-api",__name__=~"smart_home_.*|up"}',
                            start=end-900, end=end, step=15))
    with ThreadPoolExecutor(3) as pool:
        api, prom, graf = pool.map(read, [
            API.rstrip("/") + "/devices",
            PROM.rstrip("/") + "/api/v1/query_range?" + params,
            GRAF.rstrip("/") + "/api/health"])
    series = {}
    if prom.get("status") == "success":
        for row in prom["data"]["result"]:
            labels = row["metric"]
            key = labels["__name__"] + labels.get("device", "")
            points = [None] * 61
            for stamp, value in row["values"]:
                index = round((stamp-end)/15)+60
                if 0 <= index <= 60 and math.isfinite(float(value)):
                    points[index] = float(value)
            series[key] = points
    return dict(devices=api.get("devices") or {}, series=series,
                prometheus=prom.get("status") == "success", grafana=graf)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        port = self.server.server_port
        if (self.headers.get("Host") not in {f"localhost:{port}", f"127.0.0.1:{port}"}
                or self.headers.get("X-Dashboard") != "toggle"):
            return self.send_error(403)
        if self.path not in {"/toggle/" + key for key in ("cam_1", "cam_2", "plug_1", "plug_2")}:
            return self.send_error(404)
        try:
            with urlopen(API.rstrip("/") + self.path, data=b"", timeout=4) as response:
                result = json.load(response)
            if (not isinstance(result, dict) or result.get("status") != "updated"
                    or result.get("device") != self.path.split("/")[-1]
                    or not isinstance(result.get("data"), dict)):
                return self.send_error(502)
        except HTTPError as exc:
            return self.send_error(exc.code)
        except (OSError, ValueError):
            return self.send_error(502)
        self.respond(json.dumps(result).encode(), "application/json")

    def do_GET(self):
        if self.path == "/api":
            body = json.dumps(snapshot(), allow_nan=False).encode()
            mime = "application/json"
        elif self.path in ("/", "/index.html", "/style.css", "/app.js"):
            path = ROOT / (self.path[1:] or "index.html")
            body = path.read_bytes()
            mime = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[path.suffix]
        else:
            return self.send_error(404)
        self.respond(body, mime)

    def respond(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.getenv("DASHBOARD_PORT", "8088"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"http://127.0.0.1:{port}", flush=True)
    server.serve_forever()
