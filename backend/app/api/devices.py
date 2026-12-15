
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.device import Device
from app.models.device_config import DeviceConfig
from app.schemas.device import DeviceCreate, DeviceUpdate

router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get("/")
def list_devices(db: Session = Depends(get_db)):
    return db.query(Device).all()


@router.post("/", status_code=201)
def create_device(
    device: DeviceCreate,
    db: Session = Depends(get_db)
):
    existing = db.query(Device).filter(
        (Device.management_ip == device.management_ip)
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Device with this management IP already exists"
        )

    new_device = Device(**device.model_dump())

    db.add(new_device)
    db.commit()
    db.refresh(new_device)

    config = DeviceConfig(device_id=new_device.id)

    db.add(config)
    db.commit()

    return new_device


@router.get("/{device_id}")
def get_device(device_id: int, db: Session = Depends(get_db)):

    device = db.query(Device).filter(
        Device.id == device_id
    ).first()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    return device


@router.put("/{device_id}")
def update_device(
    device_id: int,
    device_data: DeviceUpdate,
    db: Session = Depends(get_db)
):

    device = db.query(Device).filter(
        Device.id == device_id
    ).first()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    updates = device_data.model_dump(exclude_unset=True)

    for key, value in updates.items():
        setattr(device, key, value)

    db.commit()
    db.refresh(device)

    return device


@router.delete("/{device_id}", status_code=200)
def delete_device(device_id: int, db: Session = Depends(get_db)):

    device = db.query(Device).filter(
        Device.id == device_id
    ).first()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    db.delete(device)
    db.commit()

    return {"message": "Device deleted successfully"}
