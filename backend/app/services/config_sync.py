from app.grpc_client.device_client import (
    DeviceClient,
    DeviceCommunicationError,
    DeviceTimeoutError,
)


_OPTIONAL_FIELDS = {"mac_address", "ssid", "vlan_id", "location"}


def desired_configuration(device, config):
    return {
        "device_name": device.device_name,
        "device_type": device.device_type,
        "mac_address": device.mac_address,
        "ssid": config.ssid,
        "vlan_id": config.vlan_id,
        "location": config.location,
    }


def configuration_matches(actual, config_version, desired):
    if actual.config_version != config_version:
        return False
    for field, value in desired.items():
        if field in _OPTIONAL_FIELDS:
            actual_value = getattr(actual, field) if actual.HasField(field) else None
        else:
            actual_value = getattr(actual, field)
        if actual_value != value:
            return False
    return True


def synchronize_configuration(db, device, config, device_client: DeviceClient):
    desired = desired_configuration(device, config)
    config.sync_status = "out_of_sync"
    db.commit()

    try:
        actual = device_client.get_configuration(device.management_ip)
        if configuration_matches(actual, config.config_version, desired):
            config.sync_status = "synced"
            db.commit()
            db.refresh(config)
            return config

        config_version = max(config.config_version, actual.config_version + 1)
        if config.config_version != config_version:
            config.config_version = config_version
            db.commit()

        applied = device_client.apply_configuration(
            device.management_ip,
            config_version,
            desired,
        )
        actual = device_client.get_configuration(device.management_ip)
    except (DeviceTimeoutError, DeviceCommunicationError):
        raise

    if (
        applied.config_version != config_version
        or not configuration_matches(actual, config_version, desired)
    ):
        raise DeviceCommunicationError(
            "Device configuration does not match the desired configuration"
        )

    config.sync_status = "synced"
    db.commit()
    db.refresh(config)
    return config
