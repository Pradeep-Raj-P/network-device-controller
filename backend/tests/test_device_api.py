import pytest


def device_payload(**overrides):
    payload = {
        "device_name": "Test AP",
        "management_ip": "192.168.1.10",
        "device_type": "Wireless Access Point",
        "mac_address": "aa:bb:cc:dd:ee:01",
    }
    payload.update(overrides)
    return payload


def test_device_registration_and_crud(client):
    response = client.post("/api/devices", json=device_payload())
    assert response.status_code == 201
    device = response.json()
    assert device["mac_address"] == "AA:BB:CC:DD:EE:01"
    assert device["status"] == "offline"

    config_response = client.get(f"/api/devices/{device['id']}/config")
    assert config_response.status_code == 200
    assert config_response.json()["config_version"] == 1

    assert client.get("/api/devices").json()[0]["id"] == device["id"]
    assert client.get(f"/api/devices/{device['id']}").status_code == 200

    update_response = client.put(
        f"/api/devices/{device['id']}",
        json={"device_name": "Updated AP"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["device_name"] == "Updated AP"

    config_update = client.put(
        f"/api/devices/{device['id']}/config",
        json={"ssid": "Office", "vlan_id": 100},
    )
    assert config_update.status_code == 200
    assert config_update.json()["sync_status"] == "out_of_sync"

    delete_response = client.delete(f"/api/devices/{device['id']}")
    assert delete_response.status_code == 200
    assert client.get(f"/api/devices/{device['id']}").status_code == 404
    assert client.get(f"/api/devices/{device['id']}/config").status_code == 404


def test_duplicate_management_ip_returns_conflict(client):
    assert client.post("/api/devices", json=device_payload()).status_code == 201

    duplicate = client.post(
        "/api/devices",
        json=device_payload(device_name="Second AP"),
    )
    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]
    assert len(client.get("/api/devices").json()) == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"management_ip": "999.1.1.1"},
        {"mac_address": "not-a-mac"},
        {"device_name": ""},
        {"device_name": None},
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


def test_missing_device_returns_json_404(client):
    response = client.get("/api/devices/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Device not found"}


def test_controller_health_endpoint(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
