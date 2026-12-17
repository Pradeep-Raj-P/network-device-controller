# Network Device Controller and Monitoring Application

## Project Overview

A simplified cloud-managed WLAN controller. The current milestone provides a
FastAPI controller with validated device and configuration REST APIs backed by
SQLite, plus simulated gRPC device services with per-device SQLite databases.
The controller's gRPC client and React dashboard are future milestones.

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
- `POST /api/devices` — register a device by management IP
- `GET /api/devices/{id}` — retrieve a device
- `PUT /api/devices/{id}` — update device name, type, or MAC address
- `DELETE /api/devices/{id}` — delete a device registration
- `GET /api/devices/{id}/config` — retrieve desired configuration
- `PUT /api/devices/{id}/config` — validate and save desired configuration

FastAPI provides interactive Swagger docs at `/docs` and ReDoc at `/redoc`.
Management IPs are immutable after registration. Invalid input returns HTTP 422,
duplicate management IPs return HTTP 409, and unknown devices return HTTP 404.

## Run locally

From the `backend` directory, install the requirements and start the API:

```bash
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Run the backend tests from the same directory:

```bash
python -m pytest
```

The controller database is stored at `database/controller.db`.

## Run the controller container

From the repository root:

```bash
docker compose up --build
```

This starts the controller and five simulated devices on a dedicated Docker
bridge network. The devices use static addresses `172.30.0.11` through
`172.30.0.15`; the controller is `172.30.0.2`. Each device has its own
persistent SQLite volume and listens for gRPC on port `50051`.

The device Protocol Buffer definition is in `proto/device.proto`. The device
image generates Python gRPC stubs during its build; generated files are not
committed. The simulated service implements `GetDeviceInfo`,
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

The controller does not yet call these gRPC services. Controller onboarding,
configuration synchronization, periodic health monitoring, and the React UI
are later milestones.

The simulated gRPC services use insecure transport and are intended only for
the isolated local Docker network; do not expose their port on an untrusted
network.
