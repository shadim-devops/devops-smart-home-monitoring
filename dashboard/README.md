# Smart Home Dashboard

Start the [Docker Compose services](../README.md#run-locally) and run the dashboard from the repository root with Python 3.8 or later. No additional Python packages are needed.

```bash
python3 dashboard/server.py
```

Open http://127.0.0.1:8088 on the same machine. To restart the dashboard, press Ctrl+C and run the command again.

Select a tile to view details. Use **Go online** or **Go offline** to change camera availability. **Turn power ON** and **Turn power OFF** control socket power independently of connectivity. The dashboard submits a single toggle request and refreshes the state. If confirmation fails, check the current state before retrying.

The dashboard polls every three seconds after the previous refresh completes. FastAPI simulates motion and wattage. Prometheus history can lag behind the latest reading. Demo Mode marks sample camera and service data. Missing socket readings appear as dashes. Controls require a live FastAPI response.

## Optional settings

Override these environment variables when services use different addresses. The dashboard listens on loopback only.

| Variable | Default |
| --- | --- |
| `FASTAPI_URL` | `http://127.0.0.1:8000` |
| `PROMETHEUS_URL` | `http://127.0.0.1:9090` |
| `GRAFANA_URL` | `http://127.0.0.1:3000` |
| `DASHBOARD_PORT` | `8088` |
