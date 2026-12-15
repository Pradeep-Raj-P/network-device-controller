# Network Device Controller and Monitoring Application

## Project Overview

A simplified cloud-managed WLAN controller
to manage and monitor simulated network devices.

## Technologies

- Frontend: React
- Backend: Python FastAPI
- Communication: gRPC
- Data format: Protocol Buffers
- Database: SQLite
- Containerization: Docker
- Version Control: Git and GitHub

## Main Features

1. Device onboarding
2. Device configuration management
3. Device health monitoring
4. gRPC communication
5. SQLite persistence
6. Docker-based device simulation

## Architecture

- React frontend
- FastAPI controller
- gRPC client and device servers
- Controller and device SQLite databases
- Docker Compose deployment

## Development

The project is developed in separate modules
for frontend, controller and device services.

## Deployment

docker compose up --build
