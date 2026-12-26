# Smart Home Monitoring

Monitor two simulated cameras and two smart sockets, switch their state from a browser, and explore time series in Grafana. FastAPI keeps device state in memory and simulates motion and power consumption. Restarting the API resets the devices.

## Architecture

```text
Browser -> Smart Home Dashboard (Python, 127.0.0.1:8088)
             |-- FastAPI     :8000   GET /devices and POST /toggle/{device_id}
             |-- Prometheus  :9090   GET /api/v1/query_range
             +-- Grafana     :3000   GET /api/health

Docker Compose
  Grafana -> Prometheus -> FastAPI /metrics (scraped every 15 seconds)
```

Docker Compose runs FastAPI, Prometheus and Grafana. Named volumes preserve monitoring history and Grafana settings. The optional [visual dashboard](dashboard/README.md) runs separately on the host using the Python standard library. The original FastAPI web page and Swagger UI remain available independently.

## Run locally

Requires Docker Engine or Docker Desktop with Docker Compose v2.24.4 or newer. The visual dashboard also requires Python 3.8 or later on the host. Run the following commands from the repository root on Ubuntu.

For a new Grafana installation, set `GRAFANA_ADMIN_PASSWORD` in a private local `.env` file before the first start. Keep this file out of Git. Local Compose publishes the service ports on the host, so use a trusted network and restrict access to the unauthenticated device controls.

```bash
docker compose up -d --build --wait
docker compose ps
python3 dashboard/server.py
```

| Service | Local address |
| --- | --- |
| Smart Home Dashboard | http://127.0.0.1:8088 |
| Built-in FastAPI page | http://localhost:8000 |
| API documentation | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Prometheus targets | http://localhost:9090/targets |
| Grafana dashboard | http://localhost:3000/d/smart-home-monitoring/smart-home-monitoring |

### Visual dashboard and device controls

Leave the Python process running and open [Smart Home Dashboard](http://127.0.0.1:8088). Select any of the six tiles to inspect its status and details. The panel appears on the right or below the grid on small screens. Camera, socket and Prometheus charts show up to 15 minutes of history when available.

| Tile | Control | FastAPI state |
| --- | --- | --- |
| Camera 1 and Camera 2 | Go online / Go offline | `cam_1`, `cam_2` toggle `online`. Going offline clears motion detection. |
| Socket 1 and Socket 2 | Turn power ON / OFF | `plug_1`, `plug_2` toggle `power_on`. A socket can be online with power off and draw 0 W. |
| Prometheus and Grafana | View details | Prometheus target status and Grafana database health |

The dashboard reads `GET /devices` and sends one `POST /toggle/{device_id}` per action. It displays the returned state immediately, then fetches a fresh snapshot. Polling resumes three seconds after each refresh. Select **Refresh** to check sooner. If a request fails, check the current state before retrying because a second toggle can reverse the first.

Controls require live FastAPI data. Missing socket values appear as dashes. Camera and service tiles using sample data carry a **Demo Mode** label. Prometheus history may lag behind the current readings.

To restart only the dashboard, press Ctrl+C in its terminal and run `python3 dashboard/server.py` again. The Docker services keep running.

### Ready-to-use monitoring

Grafana automatically provisions the Prometheus data source and the Smart Home Monitoring dashboard from files in `monitoring/grafana/`. No manual data source setup or dashboard import is needed. The dashboard is also configured as the default Grafana home dashboard.

Wait 15–60 seconds for the first samples. The Grafana dashboard refreshes every 15 seconds and displays API availability, active devices, total plug power, individual camera status, motion detection, individual plug power and plug on/off status.

### Troubleshooting

```bash
curl http://localhost:8000/health
curl http://localhost:8000/metrics
docker compose logs --tail=100 prometheus grafana
```

Open http://localhost:9090/targets and verify that `smart-home-api` is UP. In Prometheus, query `smart_home_plug_power_watts` to see both plugs. The Grafana data source uses the internal Docker address `http://prometheus:9090`, not localhost.

To stop the project without deleting monitoring history:

```bash
docker compose down
```

If replacing an older project with existing Grafana settings, first stop that project's containers. Use `docker compose -p smart-home-ready up -d --build --wait` to create a fresh, separate set of volumes without deleting the old data. Use the same `-p smart-home-ready` option for subsequent commands. Previously initialized Grafana volumes retain their old admin password.

`docker compose down -v` deletes monitoring data; it is not required for normal startup.

## Application and monitoring

The web dashboard displays two cameras and two smart plugs. Device state can be toggled through the UI or `POST /toggle/{device_id}`. Other endpoints include `/health`, `/version`, `/devices`, `/cameras`, `/plugs`, `/status` and `/metrics`. Metrics cover camera availability, motion, plug power, plug state, active devices and API requests.

## Tests

```bash
python -m pip install -r app/requirements.txt
python -m pytest -q
ruff check app tests
```

## Delivery pipeline
GitHub Actions also runs lint, tests and a local Compose smoke test on pushes and pull requests. It does not deploy to a VPS.

The original GitLab pipeline runs lint and tests, then builds and publishes a commit-tagged image on the protected default branch. Deployment is manual and pulls the published image without rebuilding it. GitHub does not execute `.gitlab-ci.yml`; a GitLab repository or mirror and a configured runner are required. A Docker-in-Docker runner must support privileged execution and share the TLS client certificate directory.

Configure protected CI variables: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `VPS_HOST`, `VPS_USER`, `GRAFANA_ADMIN_PASSWORD`, and file-type variables `SSH_PRIVATE_KEY` and `SSH_KNOWN_HOSTS`. Verify the server host key independently. Use a dedicated deployment user with non-interactive sudo. For deployment use a Grafana password of at least 12 characters consisting of letters, digits, underscores or hyphens. The image must be publicly pullable or the target host must already be authenticated to the registry. Optional notification variables: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.

## VPS deployment

Prepare an existing Debian/Ubuntu server with Docker and Compose. The optional `terraform/` configuration bootstraps an existing host; it does not provision a VPS. Ansible installs Nginx and rclone, copies deployment configuration, pulls the image and checks API health. For manual deployment, create `ansible/inventory.local.ini` with a `[vps]` group and your host and user; export `APP_IMAGE` and `GRAFANA_ADMIN_PASSWORD` in your shell and run `ansible-playbook -i ansible/inventory.local.ini ansible/playbook.yml`.

The API and monitoring ports bind to loopback only. For remote monitoring use SSH port forwarding. Nginx is an optional HTTP reverse proxy; set your own domain in its server configuration before enabling external access. Configure TLS (for example with Certbot) and authentication or network access restrictions before exposing the API: its simulated device controls are unauthenticated. The playbook preserves an existing Nginx site configuration so later deployments do not overwrite TLS settings.

## Backup and notifications

`backup/backup-to-pcloud.sh` uploads an allowlisted configuration archive using a separately configured rclone remote named `pcloud`. It excludes credentials, environment files, Terraform state and runtime volumes. It is not a full disaster-recovery backup; monitoring data and application state are not included. Run it manually or schedule it on the host. Configure rclone credentials outside the repository. `scripts/test-telegram.sh` sends a test notification using environment variables.

## Repository layout

- `app/`, `tests/` contain FastAPI, its built-in page and API tests
- `dashboard/` contains the standalone Python server, HTML, CSS and JavaScript
- `monitoring/`: Prometheus and Grafana provisioning
- `ansible/`, `terraform/`, `nginx/`: host configuration and deployment
- `backup/`, `scripts/`: configuration backup and notifications
- `docker-compose.yml`, `compose.deploy.yml`: local and deployment configuration
- `.gitlab-ci.yml`: delivery pipeline

## Scope and limitations

This is a single-host platform with simulated devices. Remote deployment, TLS, registry access, notifications and cloud backup require environment-specific configuration. The included configuration is not a claim of production readiness or high availability. Never commit credentials, private keys, real inventory files or Terraform state.
