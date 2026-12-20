
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models
from app.api.config import router as config_router
from app.api.devices import router as device_router
from app.api.monitoring import router as monitoring_router
from app.database.connection import Base, engine
from app.services.health_monitor import monitor_devices


logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(application: FastAPI):
    stop_event = asyncio.Event()
    monitor_task = asyncio.create_task(
        monitor_devices(stop_event),
        name="device-health-monitor",
    )
    application.state.health_monitor_task = monitor_task
    try:
        yield
    finally:
        stop_event.set()
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            logger.info("Device health monitor stopped")


app = FastAPI(
    title="Network Device Controller",
    description="Cloud-managed WLAN controller",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(device_router)
app.include_router(config_router)
app.include_router(monitoring_router)

@app.get("/")
def root():
    return {
        "message": "Network Device Controller is running"
    }


@app.get("/healthz")
def health_check():
    return {
        "status": "healthy"
    }
