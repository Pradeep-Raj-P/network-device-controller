# Network Device Controller and Monitoring Application

## Project Overview

A simplified cloud-managed WLAN controller. The current milestone provides a
FastAPI controller with validated device and configuration REST APIs backed by
SQLite, plus simulated gRPC device services with per-device SQLite databases.
The controller uses gRPC for device onboarding, configuration synchronization,
and periodic health monitoring. A React dashboard provides device and
configuration management.

## Technologies

- Frontend: React
- Backend: Python FastAPI
- Controller persistence: SQLite through SQLAlchemy
- Device service: gRPC and Protocol Buffers
- Device persistence: one SQLite database per simulated device
- Containerization: Docker
- Version Control: Git and GitHub

## Current API

- `GET /healthz` — controller health
- `GET /api/devices` — list registered devices
- `POST /api/devices` — contact the device by management IP over gRPC and register its returned identity
- `GET /api/devices/{id}` — retrieve a device
- `PUT /api/devices/{id}` — update device name, type, or MAC address
- `DELETE /api/devices/{id}` — delete a device registration
- `GET /api/devices/{id}/config` — retrieve desired configuration
- `PUT /api/devices/{id}/config` — save desired configuration, push it to the device, and verify it
- `POST /api/devices/{id}/config/sync` — retry synchronization of saved configuration
- `GET /api/devices/{id}/status-history` — retrieve connectivity transitions
- `GET /api/monitoring/summary` — retrieve online/offline device counts and last check time

The checklist-compatible aliases `/api/devices/{id}/history` and `/api/summary`
are also available. The configuration GET response keeps the controller's
desired values at the top level and includes the live device copy under
`device_configuration` when reachable; `device_reachable` and `device_error`
make an unavailable device explicit.

FastAPI provides interactive Swagger docs at `/docs` and ReDoc at `/redoc`.
The registration request contains only `management_ip`; the controller calls
`GetDeviceInfo` at that IP on gRPC port `8080` and saves the returned device ID,
name, type, and MAC address. A duplicate IP or device ID returns HTTP 409, an
unreachable device returns HTTP 502 or 504, invalid input returns HTTP 422, and
unknown devices return HTTP 404. Management IPs are immutable after registration.

Device name, type, and MAC updates, as well as SSID, VLAN, and location updates,
are stored in the controller SQLite database and pushed over gRPC. The
management IP is fixed at onboarding. Configuration updates are stored with a
version and `out_of_sync` status before being sent to the device. The controller
uses `ApplyConfiguration` and then `GetConfiguration` to verify the version and
values. Successful updates become `synced`; failed pushes keep the desired
configuration for retry and return an error. A successful health echo also
triggers automatic reconciliation of any out-of-sync configuration. Use the
`config/sync` endpoint or dashboard action to retry without resubmitting the
configuration. The dashboard reports automatic sync completion on its next
refresh. The device persists applied versions and values in its own SQLite
database.

The controller calls the existing gRPC `Echo` method every 60 seconds with a
5-second timeout. A device is marked offline after two consecutive failures;
the next successful echo marks it online and resets the failure count. Status
changes and their timestamps are stored in the controller database. The health
monitor runs as one cancellable FastAPI lifespan task, and gRPC calls run off
the REST event loop.

## Run locally

From the `backend` directory, install the requirements and start the API
(the monitor starts with FastAPI):

```bash
python -m pip install -r requirements-dev.txt
python -m grpc_tools.protoc -I ../proto --python_out=. --grpc_python_out=. ../proto/device.proto
uvicorn app.main:app --reload
```

Run the backend tests from the same directory:

```bash
python -m pytest
```

The controller database is stored at `database/controller.db`. In a second
terminal, start the React app from `frontend/`:

```bash
npm ci
npm run dev
```

The Vite development server proxies `/api` requests to
`http://127.0.0.1:8000`. Set `VITE_API_PROXY_TARGET` to use another backend
address. The dashboard is available at `http://localhost:5173`.

Run frontend checks from `frontend/`:

```bash
npm test
npm run lint
npm run build
```

## Run the controller container

From the repository root:

```bash
docker compose up --build
```

This starts the React dashboard, controller, and five simulated devices on a
dedicated Docker bridge network. Open `http://localhost:5173` for the
dashboard and `http://localhost:8000/docs` for the API docs. The devices use
static addresses `172.30.0.11` through `172.30.0.15`; the controller is
`172.30.0.2`. Each device has its own
persistent SQLite volume and listens for gRPC on port `8080`. The controller
uses the same port when contacting a device. Optional settings are documented
in `.env.example`; copy it to `.env` before running Compose to customize ports
and monitoring intervals. The controller subnet, controller IP, and five
device IPs are configurable there as well; keep the addresses unique and inside
the configured subnet.

The device Protocol Buffer definition is in `proto/device.proto`. The device
and controller images generate Python gRPC stubs during their builds; generated
files are not committed. The simulated service implements `GetDeviceInfo`,
`ApplyConfiguration`, `GetConfiguration`, and `Echo`.

Run Day 3 backend tests from `backend/`:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Run device storage and gRPC tests from `device-service/`:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

To verify offline detection and recovery with Compose, stop one device and
allow two monitoring intervals to pass, then start it again and allow the next
health check to run:

```bash
docker compose stop device-001
# Confirm the device becomes offline in the dashboard (about two minutes).
docker compose start device-001
# Confirm it returns online after the next health check (up to one minute).
```

Onboard a device in the dashboard with a reachable management IP, open its
details to update its name/type or SSID/VLAN/location, and use **Retry sync**
when the desired configuration is out of sync. The dashboard refreshes device
data every 15 seconds. Day 3–6 behavior remains covered by the backend and
device-service test suites described above.

The simulated gRPC services use insecure transport and are intended only for
the isolated local Docker network; do not expose their port on an untrusted
network.
