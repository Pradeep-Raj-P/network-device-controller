import pytest

from app.models.device import Device
from app.models.device_config import DeviceConfig
from app.repositories.device_repository import (
    DeviceAlreadyExistsError,
    delete_device,
    register_device,
)
from app.schemas.device import DeviceCreate


def test_registration_persists_device_and_default_config(db_session):
    device_data = DeviceCreate(
        device_name="Stored AP",
        management_ip="192.168.1.11",
        device_type="Wireless Access Point",
    )

    device = register_device(db_session, device_data, device_id="device-001")

    stored_device = db_session.get(Device, device.id)
    assert stored_device.device_id == "device-001"
    assert db_session.query(DeviceConfig).filter_by(
        device_id=device.id
    ).one_or_none() is not None


def test_registration_rejects_duplicate_device_identity(db_session):
    first = DeviceCreate(
        device_name="First AP",
        management_ip="192.168.1.12",
        device_type="Wireless Access Point",
    )
    second = DeviceCreate(
        device_name="Second AP",
        management_ip="192.168.1.13",
        device_type="Wireless Access Point",
    )

    register_device(db_session, first, device_id="same-device")
    with pytest.raises(DeviceAlreadyExistsError):
        register_device(db_session, second, device_id="same-device")
    assert db_session.query(Device).count() == 1


def test_deleting_registration_removes_related_configuration(db_session):
    device_data = DeviceCreate(
        device_name="Delete AP",
        management_ip="192.168.1.14",
        device_type="Wireless Access Point",
    )
    device = register_device(db_session, device_data)

    delete_device(db_session, device)

    assert db_session.query(DeviceConfig).count() == 0
