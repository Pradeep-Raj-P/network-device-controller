# Network Device Controller

## Project Demo

Watch the project demo: [Network Device Controller demo](https://drive.google.com/file/d/1iphAeIUSgA01Kvrhzf5ozShSIDtS0YOj/view?usp=drivesdk)

A small, self-contained WLAN controller application for registering, configuring,
and monitoring simulated wireless access points. It combines a React dashboard,
a FastAPI REST API, SQLite persistence, and gRPC-based device communication.

The project is intended for local development and demonstration. The included
device services are simulations, but they expose the same Protocol Buffer
interface used by the controller.

## Features

- Register devices by management IP
- View device status, configuration, and health history
- Update device details and wireless configuration
- Synchronize desired configuration to simulated devices
- Automatically retry configuration synchronization after a health check
- Monitor device connectivity and detect offline devices
- Run five preconfigured device instances with Docker Compose
- Explore the REST API through Swagger UI or ReDoc

## How It Works

The React dashboard communicates with the FastAPI controller through REST
endpoints. The controller stores its device records, configuration, and health
history in SQLite.

When a device is onboarded, the controller calls its `GetDeviceInfo` gRPC
method on port `8080`. It saves the device identity returned by the service,
while the management IP supplied during registration remains fixed.

Configuration changes are saved in the controller first, marked as out of sync,
and then sent to the device with `ApplyConfiguration`. The controller verifies
the result using `GetConfiguration` before marking the configuration as synced.
If communication fails, the desired configuration remains stored and can be
retried through the API or dashboard.

The controller periodically sends `Echo` requests to every registered device.
After the configured number of consecutive failures, a device is marked offline.
One successful echo returns it to online status and may also reconcile an
out-of-sync configuration.

## Technology

- React 19 and Vite
- Python and FastAPI
- SQLAlchemy and SQLite
- gRPC and Protocol Buffers
- Docker and Docker Compose
- Node.js test runner
- pytest

## Run with Docker Compose

Docker is the quickest way to run the complete application.

```bash
docker compose up --build
```

Once the containers are ready:

- Dashboard: http://localhost:5173
- Controller: http://localhost:8000
- API documentation: http://localhost:8000/docs
- Alternative API documentation: http://localhost:8000/redoc

Docker Compose starts:

- One FastAPI controller
- One React frontend
- Five simulated gRPC devices

The five devices use `172.30.0.11` through `172.30.0.15`. Each device keeps its
configuration in a separate persistent Docker volume. Controller data is stored
in the `controller-data` volume.

Stop the application with:

```bash
docker compose down
```

Add `-v` to remove the controller and device data volumes as well:

```bash
docker compose down -v
```

## Configuration

Copy `.env.example` to `.env` to customize the Compose deployment:

```bash
cp .env.example .env
docker compose up --build
```

| Variable | Default | Description |
| --- | --- | --- |
| `CONTROLLER_PORT` | `8000` | Host port for the controller |
| `FRONTEND_PORT` | `5173` | Host port for the dashboard |
| `DEVICE_GRPC_PORT` | `8080` | gRPC port used by the controller and devices |
| `DEVICE_GRPC_TIMEOUT_SECONDS` | `5` | Timeout for each device gRPC call |
| `MONITOR_INTERVAL` | `60` | Seconds between health-monitor cycles |
| `HEALTH_FAILURE_THRESHOLD` | `2` | Consecutive failures before marking a device offline |
| `CONTROLLER_SUBNET` | `172.30.0.0/24` | Docker network subnet |
| `CONTROLLER_IP` | `172.30.0.2` | Controller address on the Docker network |
| `DEVICE_001_IP` through `DEVICE_005_IP` | `172.30.0.11` through `172.30.0.15` | Simulated device addresses |

The controller, frontend, and device addresses must be unique and belong to the
configured Docker subnet.

## Run Locally

The application can also be started directly for development.

### Backend

Python 3.12 is recommended.

```bash
cd backend
python -m pip install -r requirements-dev.txt
python -m grpc_tools.protoc -I ../proto --python_out=. --grpc_python_out=. ../proto/device.proto
uvicorn app.main:app --reload
```

The generated gRPC modules are written into `backend/` and are not committed.
The controller listens on `http://127.0.0.1:8000` and stores its SQLite database
at `database/controller.db`.

In another terminal, start a simulated device:

```bash
cd device-service
python -m pip install -r requirements-dev.txt
python -m grpc_tools.protoc -I ../proto --python_out=. --grpc_python_out=. ../proto/device.proto
DEVICE_ID=device-001 DEVICE_NAME="Simulated AP 1" DEVICE_TYPE=wireless_access_point \
DEVICE_IP=127.0.0.1 GRPC_PORT=8080 DEVICE_DB_PATH=/tmp/device-001.db \
python -m app.server
```

The management IP used when onboarding must be reachable from the controller
process. If the controller runs outside Docker and contacts local devices,
`127.0.0.1` is the appropriate address.

### Frontend

Node.js and npm are required.

```bash
cd frontend
npm ci
npm run dev
```

The dashboard is available at http://localhost:5173. Vite proxies `/api` and
`/healthz` to `http://127.0.0.1:8000` by default. Set
`VITE_API_PROXY_TARGET` to use a different controller address.

## REST API

The Swagger interface at `/docs` contains the complete request and response
schemas. The main endpoints are:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/healthz` | Controller health check |
| `GET` | `/api/devices` | List registered devices |
| `POST` | `/api/devices` | Onboard a device using `{ "management_ip": "..." }` |
| `GET` | `/api/devices/{id}` | Get one device |
| `PUT` | `/api/devices/{id}` | Update device details |
| `DELETE` | `/api/devices/{id}` | Remove a device registration |
| `GET` | `/api/devices/{id}/config` | Get desired and live configuration |
| `PUT` | `/api/devices/{id}/config` | Save and apply a configuration |
| `POST` | `/api/devices/{id}/config/sync` | Retry configuration synchronization |
| `GET` | `/api/devices/{id}/status-history` | Read status transitions |
| `GET` | `/api/monitoring/summary` | Read online/offline totals |

For compatibility with earlier API clients, `/api/devices/{id}/history` and
`/api/summary` are also available.

## Dashboard

The dashboard provides a summary of online and offline devices and an
onboarding dialog for registering new devices. The device table opens a details
panel where you can edit device metadata, update SSID, VLAN, and location
settings, and retry an out-of-sync configuration.

Device data refreshes every 15 seconds. A configuration that cannot be applied
remains stored as the desired state and is retried when requested or when the
next successful health check reconciles it.

## Testing

Run the controller tests:

```bash
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest
```

Run the simulated device tests:

```bash
cd device-service
python -m pip install -r requirements-dev.txt
python -m pytest
```

Run the frontend checks:

```bash
cd frontend
npm ci
npm test
npm run lint
npm run build
```

## Project Structure

```text
backend/          FastAPI controller, repositories, schemas, and health monitor
device-service/   Simulated gRPC device server and device SQLite storage
frontend/         React dashboard
proto/            Shared Protocol Buffer definitions
docker-compose.yml
  Docker Compose deployment for the controller, frontend, and devices
.env.example      Docker Compose configuration defaults
```

## Security and Network Scope

The simulated devices use insecure gRPC transport and are intended for an
isolated development network. They should not be exposed directly to an
untrusted network.
