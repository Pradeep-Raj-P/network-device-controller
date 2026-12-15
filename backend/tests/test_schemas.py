
import pytest

from app.schemas.device import DeviceCreate
from app.schemas.config import DeviceConfigCreate


def test_valid_device():
    device = DeviceCreate(
        device_name="Test AP",
        management_ip="192.168.1.10",
        device_type="Wireless Access Point",
        mac_address="AA:BB:CC:DD:EE:01"
    )

    assert device.device_name == "Test AP"


def test_invalid_ip():
    with pytest.raises(ValueError):
        DeviceCreate(
            device_name="Test AP",
            management_ip="999.999.999.999",
            device_type="Wireless Access Point"
        )


def test_invalid_mac():
    with pytest.raises(ValueError):
        DeviceCreate(
            device_name="Test AP",
            management_ip="192.168.1.10",
            device_type="Wireless Access Point",
            mac_address="INVALID"
        )


def test_valid_vlan():
    config = DeviceConfigCreate(
        ssid="Embedur_WiFi",
        vlan_id=100,
        location="Chennai"
    )

    assert config.vlan_id == 100


def test_invalid_vlan():
    with pytest.raises(ValueError):
        DeviceConfigCreate(
            ssid="Embedur_WiFi",
            vlan_id=5000
        )
