from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.repositories.device_repository import (
    DeviceAlreadyExistsError,
    delete_device as delete_registered_device,
    get_device as find_device,
    list_devices as find_devices,
    register_device,
    update_device as update_registered_device,
)
from app.schemas.device import DeviceCreate, DeviceUpdate

router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get("")
def list_devices(db: Session = Depends(get_db)):
    return find_devices(db)


@router.post("", status_code=201)
def create_device(
    device: DeviceCreate,
    db: Session = Depends(get_db)
):
    try:
        return register_device(db, device)
    except DeviceAlreadyExistsError:
        raise HTTPException(
            status_code=409,
            detail="Device with this management IP or device ID already exists"
        )


@router.get("/{device_id}")
def get_device(device_id: int, db: Session = Depends(get_db)):
    device = find_device(db, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.put("/{device_id}")
def update_device(
    device_id: int,
    device_data: DeviceUpdate,
    db: Session = Depends(get_db)
):
    device = find_device(db, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    updates = device_data.model_dump(exclude_unset=True)
    return update_registered_device(db, device, updates)


@router.delete("/{device_id}")
def delete_device(device_id: int, db: Session = Depends(get_db)):
    device = find_device(db, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    delete_registered_device(db, device)
    return {"message": "Device deleted successfully"}
