from typing import Optional

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.device import Device
from app.models.device_config import DeviceConfig
from app.schemas.device import DeviceCreate


class DeviceAlreadyExistsError(Exception):
    pass


def list_devices(db: Session):
    return db.query(Device).order_by(Device.id).all()


def get_device(db: Session, device_id: int) -> Optional[Device]:
    return db.query(Device).filter(Device.id == device_id).first()


def get_device_by_management_ip(db: Session, management_ip: str) -> Optional[Device]:
    return db.query(Device).filter(Device.management_ip == management_ip).first()


def register_device(
    db: Session,
    device_data: DeviceCreate,
    device_id: Optional[str] = None,
) -> Device:
    identity_filter = _identity_filter(
        management_ip=device_data.management_ip,
        device_id=device_id,
    )
    if db.query(Device.id).filter(identity_filter).first():
        raise DeviceAlreadyExistsError

    device = Device(
        **device_data.model_dump(),
        device_id=device_id,
    )
    try:
        db.add(device)
        db.flush()
        db.add(DeviceConfig(device_id=device.id))
        db.commit()
        db.refresh(device)
    except IntegrityError as error:
        db.rollback()
        if db.query(Device.id).filter(identity_filter).first():
            raise DeviceAlreadyExistsError from error
        raise

    return device


def update_device(db: Session, device: Device, updates: dict) -> Device:
    for field, value in updates.items():
        setattr(device, field, value)

    db.commit()
    db.refresh(device)
    return device


def delete_device(db: Session, device: Device) -> None:
    db.delete(device)
    db.commit()


def _identity_filter(management_ip: str, device_id: Optional[str]):
    filters = [Device.management_ip == management_ip]
    if device_id is not None:
        filters.append(Device.device_id == device_id)
    return or_(*filters)
