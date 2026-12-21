from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.device import Device
from app.models.device_health import DeviceHealth


router = APIRouter(tags=["Monitoring"])


@router.get("/api/monitoring/summary")
@router.get("/api/summary", include_in_schema=False)
def monitoring_summary(db: Session = Depends(get_db)):
    status_counts = dict(
        db.query(Device.status, func.count(Device.id))
        .group_by(Device.status)
        .all()
    )
    last_checked = db.query(func.max(DeviceHealth.last_checked)).scalar()
    return {
        "total_devices": sum(status_counts.values()),
        "online_devices": status_counts.get("online", 0),
        "offline_devices": status_counts.get("offline", 0),
        "last_checked": last_checked,
    }
