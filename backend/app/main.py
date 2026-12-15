
from fastapi import FastAPI

app = FastAPI(
    title="Network Device Controller",
    description="Cloud-managed WLAN controller simulation",
    version="1.0.0"
)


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
