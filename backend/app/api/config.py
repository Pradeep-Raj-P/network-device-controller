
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

router = APIRouter(
    prefix="/api/devices",
    tags=["Device Configuration"]
)


def get_device_client() -> DeviceClient:
    return DeviceClient()


@router.get("/{device_id}/config")
def get_device_config(
    device_id: int,
    db: Session = Depends(get_db)
):
    if not get_device(db, device_id):
        raise HTTPException(404, "Device not found")

    config = db.query(DeviceConfig).filter(
        DeviceConfig.device_id == device_id
    ).first()

    if not config:
        raise HTTPException(404, "Configuration not found")

    return config


def _synchronize_configuration(
    db: Session,
    device,
    config: DeviceConfig,
    device_client: DeviceClient,
) -> DeviceConfig:
    desired = {
        field: getattr(config, field)
        for field in ("ssid", "vlan_id", "location")
    }
    config_version = config.config_version
    config.sync_status = "out_of_sync"
    db.commit()

    try:
        actual = device_client.get_configuration(device.management_ip)
        if _configuration_matches(actual, config_version, desired):
            config.sync_status = "synced"
            db.commit()
            db.refresh(config)
            return config

        config_version = max(config_version, actual.config_version + 1)
        if config.config_version != config_version:
            config.config_version = config_version
            db.commit()

        applied = device_client.apply_configuration(
            device.management_ip,
            config_version,
            desired,
        )
        actual = device_client.get_configuration(device.management_ip)
    except DeviceTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except DeviceCommunicationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    if (
        applied.config_version != config_version
        or not _configuration_matches(actual, config_version, desired)
    ):
        raise HTTPException(
            status_code=502,
            detail="Device configuration does not match the desired configuration",
        )

    config.sync_status = "synced"
    db.commit()
    db.refresh(config)
    return config


def _configuration_matches(actual, config_version: int, desired: dict) -> bool:
    if actual.config_version != config_version:
        return False
    return all(
        (getattr(actual, field) if actual.HasField(field) else None) == value
        for field, value in desired.items()
    )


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
    config = _synchronize_configuration(
        db,
        device,
        config,
        device_client,
    )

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

    config = _synchronize_configuration(db, device, config, device_client)
    return {
        "message": "Configuration synchronized successfully",
        "config_version": config.config_version,
        "sync_status": config.sync_status,
        "configuration": config,
    }
