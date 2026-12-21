
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.grpc_client.device_client import (
    DeviceClient,
    DeviceCommunicationError,
    DeviceTimeoutError,
)
from app.models.device_config import DeviceConfig
from app.repositories.device_repository import get_device
from app.schemas.config import DeviceConfigCreate
from app.services.config_sync import (
    configuration_matches,
    desired_configuration,
    synchronize_configuration,
)

router = APIRouter(
    prefix="/api/devices",
    tags=["Device Configuration"]
)


def get_device_client() -> DeviceClient:
    return DeviceClient()


@router.get("/{device_id}/config")
def get_device_config(
    device_id: int,
    db: Session = Depends(get_db),
    device_client: DeviceClient = Depends(get_device_client),
):
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(404, "Device not found")

    config = db.query(DeviceConfig).filter(
        DeviceConfig.device_id == device_id
    ).first()

    if not config:
        raise HTTPException(404, "Configuration not found")

    response = {
        "id": config.id,
        "device_id": config.device_id,
        "ssid": config.ssid,
        "vlan_id": config.vlan_id,
        "location": config.location,
        "config_version": config.config_version,
        "sync_status": config.sync_status,
        "updated_at": config.updated_at,
    }

    try:
        actual = device_client.get_configuration(device.management_ip)
    except DeviceTimeoutError as error:
        response.update(
            device_configuration=None,
            device_reachable=False,
            device_error=str(error),
        )
    except DeviceCommunicationError as error:
        response.update(
            device_configuration=None,
            device_reachable=False,
            device_error=str(error),
        )
    else:
        actual_configuration = {
            "device_name": actual.device_name,
            "device_type": actual.device_type,
            "mac_address": (
                actual.mac_address if actual.HasField("mac_address") else None
            ),
            "ssid": actual.ssid if actual.HasField("ssid") else None,
            "vlan_id": actual.vlan_id if actual.HasField("vlan_id") else None,
            "location": actual.location if actual.HasField("location") else None,
            "config_version": actual.config_version,
            "updated_at": actual.updated_at,
        }
        sync_status = (
            "synced"
            if configuration_matches(
                actual,
                config.config_version,
                desired_configuration(device, config),
            )
            else "out_of_sync"
        )
        if config.sync_status != sync_status:
            config.sync_status = sync_status
            db.commit()
        response.update(
            sync_status=config.sync_status,
            device_configuration=actual_configuration,
            device_reachable=True,
        )

    return response


@router.put("/{device_id}/config")
def update_device_config(
    device_id: int,
    config_data: DeviceConfigCreate,
    db: Session = Depends(get_db),
    device_client: DeviceClient = Depends(get_device_client),
):
    device = get_device(db, device_id)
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
    try:
        config = synchronize_configuration(db, device, config, device_client)
    except DeviceTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except DeviceCommunicationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    return {
        "message": "Configuration saved and synchronized successfully",
        "config_version": config.config_version,
        "sync_status": config.sync_status,
        "configuration": config
    }


@router.post("/{device_id}/config/sync")
def synchronize_device_config(
    device_id: int,
    db: Session = Depends(get_db),
    device_client: DeviceClient = Depends(get_device_client),
):
    device = get_device(db, device_id)
    if not device:
        raise HTTPException(404, "Device not found")

    config = db.query(DeviceConfig).filter(
        DeviceConfig.device_id == device_id
    ).first()
    if not config:
        raise HTTPException(404, "Configuration not found")

    try:
        config = synchronize_configuration(db, device, config, device_client)
    except DeviceTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except DeviceCommunicationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    return {
        "message": "Configuration synchronized successfully",
        "config_version": config.config_version,
        "sync_status": config.sync_status,
        "configuration": config,
    }
