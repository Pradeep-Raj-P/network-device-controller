from ipaddress import ip_address

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.grpc_client.device_client import (
    DeviceClient,
    DeviceCommunicationError,
    DeviceTimeoutError,
)
from app.models.device_config import DeviceConfig
from app.models.device_health import DeviceHealth
from app.models.device_history import DeviceStatusHistory
from app.repositories.device_repository import (
    DeviceAlreadyExistsError,
    delete_device as delete_registered_device,
    get_device as find_device,
    get_device_by_management_ip,
    list_devices as find_devices,
    register_device,
    update_device as update_registered_device,
)
from app.schemas.device import DeviceCreate, DeviceOnboard, DeviceUpdate
from app.services.config_sync import synchronize_configuration

router = APIRouter(prefix="/api/devices", tags=["Devices"])


def get_device_client() -> DeviceClient:
    return DeviceClient()


@router.get("")
def list_devices(db: Session = Depends(get_db)):
    devices = find_devices(db)
    return [_device_response(db, device) for device in devices]


@router.post("", status_code=201)
def create_device(
    device: DeviceOnboard,
    db: Session = Depends(get_db),
    device_client: DeviceClient = Depends(get_device_client),
):
    if get_device_by_management_ip(db, device.management_ip):
        raise HTTPException(
            status_code=409,
            detail="Device with this management IP is already registered",
        )

    try:
        device_info = device_client.get_device_info(device.management_ip)
    except DeviceTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except DeviceCommunicationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    if not device_info.device_id or len(device_info.device_id) > 100:
        raise HTTPException(
            status_code=502,
            detail="Device returned an invalid device ID",
        )

    try:
        reported_ip = ip_address(device_info.management_ip)
    except ValueError as error:
        raise HTTPException(
            status_code=502,
            detail="Device returned an invalid management IP",
        ) from error
    if reported_ip != ip_address(device.management_ip):
        raise HTTPException(
            status_code=502,
            detail="Device-reported management IP does not match the requested IP",
        )

    try:
        registration = DeviceCreate(
            device_name=device_info.device_name,
            management_ip=device.management_ip,
            device_type=device_info.device_type,
            mac_address=device_info.mac_address or None,
        )
    except ValidationError as error:
        raise HTTPException(
            status_code=502,
            detail="Device returned invalid registration details",
        ) from error

    try:
        registered = register_device(
            db,
            registration,
            device_id=device_info.device_id,
        )
        return _device_response(db, registered)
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
    return _device_response(db, device)


@router.get("/{device_id}/status-history")
@router.get("/{device_id}/history", include_in_schema=False)
def get_device_status_history(device_id: int, db: Session = Depends(get_db)):
    if not find_device(db, device_id):
        raise HTTPException(status_code=404, detail="Device not found")
    return (
        db.query(DeviceStatusHistory)
        .filter(DeviceStatusHistory.device_id == device_id)
        .order_by(DeviceStatusHistory.changed_at.desc(), DeviceStatusHistory.id.desc())
        .all()
    )


@router.put("/{device_id}")
def update_device(
    device_id: int,
    device_data: DeviceUpdate,
    db: Session = Depends(get_db),
    device_client: DeviceClient = Depends(get_device_client),
):
    device = find_device(db, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    updates = {
        field: value
        for field, value in device_data.model_dump(exclude_unset=True).items()
        if getattr(device, field) != value
    }
    if not updates:
        return _device_response(db, device)

    updated = update_registered_device(db, device, updates)
    config = (
        db.query(DeviceConfig)
        .filter(DeviceConfig.device_id == updated.id)
        .first()
    )
    if config is None:
        config = DeviceConfig(device_id=updated.id)
        db.add(config)
        db.flush()
    config.config_version += 1
    config.sync_status = "out_of_sync"
    db.commit()
    try:
        synchronize_configuration(db, updated, config, device_client)
    except DeviceTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except DeviceCommunicationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    return _device_response(db, updated)


@router.delete("/{device_id}")
def delete_device(device_id: int, db: Session = Depends(get_db)):
    device = find_device(db, device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    delete_registered_device(db, device)
    return {"message": "Device deleted successfully"}


def _device_response(db: Session, device):
    config = (
        db.query(DeviceConfig)
        .filter(DeviceConfig.device_id == device.id)
        .first()
    )
    health = (
        db.query(DeviceHealth)
        .filter(DeviceHealth.device_id == device.id)
        .first()
    )
    return {
        "id": device.id,
        "device_id": device.device_id,
        "device_name": device.device_name,
        "management_ip": device.management_ip,
        "device_type": device.device_type,
        "mac_address": device.mac_address,
        "status": device.status,
        "created_at": device.created_at,
        "updated_at": device.updated_at,
        "last_seen": health.last_seen if health else None,
        "configuration": (
            {
                "ssid": config.ssid,
                "vlan_id": config.vlan_id,
                "location": config.location,
                "config_version": config.config_version,
                "sync_status": config.sync_status,
                "updated_at": config.updated_at,
            }
            if config
            else None
        ),
    }
