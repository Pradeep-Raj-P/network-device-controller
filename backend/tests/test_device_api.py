import pytest


def device_payload(**overrides):
    payload = {"management_ip": "192.168.1.10"}
    payload.update(overrides)
    return payload


def test_device_registration_and_crud(client):
    response = client.post("/api/devices", json=device_payload())
    assert response.status_code == 201
    assert client.fake_device_client.last_management_ip == "192.168.1.10"
    device = response.json()
    assert device["mac_address"] == "AA:BB:CC:DD:EE:01"
    assert device["status"] == "offline"

    config_response = client.get(f"/api/devices/{device['id']}/config")
    assert config_response.status_code == 200
    assert config_response.json()["config_version"] == 1
    assert config_response.json()["device_reachable"] is True
    assert config_response.json()["device_configuration"]["device_name"] == "Test AP"

    assert client.get("/api/devices").json()[0]["id"] == device["id"]
    assert client.get(f"/api/devices/{device['id']}").status_code == 200

    update_response = client.put(
        f"/api/devices/{device['id']}",
        json={"device_name": "Updated AP"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["device_name"] == "Updated AP"
    assert update_response.json()["configuration"]["sync_status"] == "synced"
    assert client.fake_device_client.applied_device_metadata["device_name"] == "Updated AP"

    config_update = client.put(
        f"/api/devices/{device['id']}/config",
        json={"ssid": "Office", "vlan_id": 100},
    )
    assert config_update.status_code == 200
    assert config_update.json()["sync_status"] == "synced"
    assert client.fake_device_client.applied_configuration == {
        "ssid": "Office",
        "vlan_id": 100,
        "location": None,
    }

    delete_response = client.delete(f"/api/devices/{device['id']}")
    assert delete_response.status_code == 200
    assert client.get(f"/api/devices/{device['id']}").status_code == 404
    assert client.get(f"/api/devices/{device['id']}/config").status_code == 404


def test_duplicate_management_ip_returns_conflict(client):
    assert client.post("/api/devices", json=device_payload()).status_code == 201

    duplicate = client.post(
        "/api/devices",
        json=device_payload(),
    )
    assert duplicate.status_code == 409
    assert len(client.get("/api/devices").json()) == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"management_ip": "999.1.1.1"},
        {"unknown": "field"},
    ],
)
def test_invalid_device_registration_returns_validation_error(client, overrides):
    response = client.post("/api/devices", json=device_payload(**overrides))
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/json")


def test_management_ip_cannot_be_updated(client):
    device = client.post("/api/devices", json=device_payload()).json()

    response = client.put(
        f"/api/devices/{device['id']}",
        json={"management_ip": "192.168.1.20"},
    )
    assert response.status_code == 422

    invalid_mac = client.put(
        f"/api/devices/{device['id']}",
        json={"mac_address": "not-a-mac"},
    )
    assert invalid_mac.status_code == 422


def test_empty_device_update_is_rejected(client):
    device = client.post("/api/devices", json=device_payload()).json()

    response = client.put(f"/api/devices/{device['id']}", json={})
    assert response.status_code == 422


def test_empty_and_invalid_configuration_are_rejected(client):
    device = client.post("/api/devices", json=device_payload()).json()

    empty_update = client.put(f"/api/devices/{device['id']}/config", json={})
    assert empty_update.status_code == 422

    invalid_vlan = client.put(
        f"/api/devices/{device['id']}/config",
        json={"vlan_id": 4095},
    )
    assert invalid_vlan.status_code == 422


def test_failed_configuration_push_persists_desired_state_and_can_retry(client):
    from app.grpc_client.device_client import DeviceCommunicationError

    device = client.post("/api/devices", json=device_payload()).json()
    client.fake_device_client.apply_error = DeviceCommunicationError(
        "Device is unavailable"
    )

    first_update = client.put(
        f"/api/devices/{device['id']}/config",
        json={"ssid": "Office"},
    )
    second_update = client.put(
        f"/api/devices/{device['id']}/config",
        json={"vlan_id": 100},
    )

    assert first_update.status_code == 502
    assert second_update.status_code == 502
    desired = client.get(f"/api/devices/{device['id']}/config").json()
    assert desired["ssid"] == "Office"
    assert desired["vlan_id"] == 100
    assert desired["config_version"] == 3
    assert desired["sync_status"] == "out_of_sync"

    client.fake_device_client.apply_error = None
    synchronized = client.post(
        f"/api/devices/{device['id']}/config/sync",
    )

    assert synchronized.status_code == 200
    assert synchronized.json()["sync_status"] == "synced"
    assert client.fake_device_client.applied_configuration == {
        "ssid": "Office",
        "vlan_id": 100,
        "location": None,
    }
    assert client.fake_device_client.applied_config_version == 3


def test_configuration_sync_requires_device_confirmation(client):
    from app.grpc_client.device_client import DeviceCommunicationError

    device = client.post("/api/devices", json=device_payload()).json()
    client.fake_device_client.configuration_error = DeviceCommunicationError(
        "Could not read the applied configuration"
    )

    response = client.put(
        f"/api/devices/{device['id']}/config",
        json={"ssid": "Office"},
    )

    assert response.status_code == 502
    configuration = client.get(f"/api/devices/{device['id']}/config").json()
    assert configuration["sync_status"] == "out_of_sync"


def test_configuration_sync_reconciles_device_version_and_full_state(client):
    device = client.post("/api/devices", json=device_payload()).json()
    client.fake_device_client.applied_config_version = 10
    client.fake_device_client.applied_configuration = {
        "ssid": "Stale",
        "vlan_id": 200,
        "location": "Old location",
    }

    response = client.post(f"/api/devices/{device['id']}/config/sync")

    assert response.status_code == 200
    assert response.json()["config_version"] == 11
    assert response.json()["sync_status"] == "synced"
    assert client.fake_device_client.applied_configuration == {
        "ssid": None,
        "vlan_id": None,
        "location": None,
    }


def test_duplicate_device_id_returns_conflict(client):
    client.fake_device_client.device_id = "same-device"
    first = client.post(
        "/api/devices",
        json={"management_ip": "192.168.1.10"},
    )
    second = client.post(
        "/api/devices",
        json={"management_ip": "192.168.1.11"},
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_device_timeout_returns_gateway_timeout(client):
    from app.grpc_client.device_client import DeviceTimeoutError

    client.fake_device_client.error = DeviceTimeoutError("Device timed out")
    response = client.post("/api/devices", json=device_payload())

    assert response.status_code == 504
    assert response.json()["detail"] == "Device timed out"
    assert client.get("/api/devices").json() == []


def test_device_with_wrong_reported_ip_is_rejected(client):
    client.fake_device_client.reported_management_ip = "192.168.1.99"
    response = client.post("/api/devices", json=device_payload())

    assert response.status_code == 502
    assert client.get("/api/devices").json() == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("device_name", ""),
        ("device_type", ""),
        ("mac_address", "not-a-mac"),
    ],
)
def test_invalid_device_info_is_rejected(client, field, value):
    setattr(client.fake_device_client, field, value)
    response = client.post("/api/devices", json=device_payload())

    assert response.status_code == 502
    assert client.get("/api/devices").json() == []


def test_missing_device_returns_json_404(client):
    response = client.get("/api/devices/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Device not found"}


def test_controller_health_endpoint(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_monitoring_summary_and_device_status_history(client):
    device = client.post("/api/devices", json=device_payload()).json()

    summary = client.get("/api/monitoring/summary")
    assert summary.status_code == 200
    assert summary.json()["total_devices"] == 1
    assert summary.json()["online_devices"] == 0
    assert summary.json()["offline_devices"] == 1

    history = client.get(f"/api/devices/{device['id']}/status-history")
    assert history.status_code == 200
    assert history.json() == []
    assert client.get(f"/api/devices/{device['id']}/history").json() == []
    assert client.get("/api/devices/999/status-history").status_code == 404
    assert client.get("/api/devices/999/history").status_code == 404
    assert client.get("/api/summary").json() == summary.json()


def test_device_list_includes_configuration_and_last_seen(client):
    device = client.post("/api/devices", json=device_payload()).json()

    response = client.get("/api/devices")

    assert response.status_code == 200
    assert response.json()[0]["id"] == device["id"]
    assert response.json()[0]["last_seen"] is None
    assert response.json()[0]["configuration"] == {
        "ssid": None,
        "vlan_id": None,
        "location": None,
        "config_version": 1,
        "sync_status": "out_of_sync",
        "updated_at": response.json()[0]["configuration"]["updated_at"],
    }


def test_configuration_read_returns_controller_copy_when_device_is_unreachable(client):
    from app.grpc_client.device_client import DeviceCommunicationError

    device = client.post("/api/devices", json=device_payload()).json()
    client.fake_device_client.configuration_error = DeviceCommunicationError(
        "Device is unavailable"
    )

    response = client.get(f"/api/devices/{device['id']}/config")

    assert response.status_code == 200
    assert response.json()["ssid"] is None
    assert response.json()["device_configuration"] is None
    assert response.json()["device_reachable"] is False
    assert response.json()["device_error"] == "Device is unavailable"
