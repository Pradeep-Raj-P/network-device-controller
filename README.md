# Network Device Controller and Monitoring Application

## Project Overview

A simplified cloud-managed WLAN controller. The current milestone provides a
FastAPI controller with validated device and configuration REST APIs backed by
SQLite. Device-side gRPC services and the React dashboard are future milestones.

## Technologies

- Frontend: React
- Backend: Python FastAPI
- Controller persistence: SQLite through SQLAlchemy
- Planned device communication: gRPC and Protocol Buffers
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

This milestone starts the controller only and persists its SQLite data in a
Docker volume. Device containers, gRPC communication, health monitoring, and
the React UI are not implemented yet.
