
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.device import Device
from app.models.device_config import DeviceConfig
from app.schemas.config import DeviceConfigCreate

router = APIRouter(
    prefix="/api/devices",
    tags=["Device Configuration"]
)


@router.get("/{device_id}/config")
def get_device_config(
    device_id: int,
    db: Session = Depends(get_db)
):
    device = db.query(Device).filter(
        Device.id == device_id
    ).first()

    if not device:
        raise HTTPException(404, "Device not found")

    config = db.query(DeviceConfig).filter(
        DeviceConfig.device_id == device_id
    ).first()

    if not config:
        raise HTTPException(404, "Configuration not found")

    return config


@router.put("/{device_id}/config")
def update_device_config(
    device_id: int,
    config_data: DeviceConfigCreate,
    db: Session = Depends(get_db)
):
    device = db.query(Device).filter(
        Device.id == device_id
    ).first()

    if not device:
        raise HTTPException(404, "Device not found")

    config = db.query(DeviceConfig).filter(
        DeviceConfig.device_id == device_id
    ).first()

    if not config:
        config = DeviceConfig(device_id=device_id)
        db.add(config)

    updates = config_data.model_dump(exclude_unset=True)

    for key, value in updates.items():
        setattr(config, key, value)

    config.config_version += 1
    config.sync_status = "out_of_sync"

    db.commit()
    db.refresh(config)

    return {
        "message": "Configuration saved successfully",
        "config_version": config.config_version,
        "sync_status": config.sync_status,
        "configuration": config
    }
