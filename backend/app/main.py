
from fastapi import FastAPI

from app.api.devices import router as device_router
from app.database.connection import Base, engine
from app import models
from app.api.config import router as config_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Network Device Controller",
    description="Cloud-managed WLAN controller",
    version="1.0.0"
)

app.include_router(device_router)
app.include_router(config_router)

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
