import grpc
import pytest

from app.database import DeviceDatabase, StaleConfigurationError


def create_database(path, device_id="device-test"):
    return DeviceDatabase(
        path=str(path),
        device_id=device_id,
        device_name="Test AP",
        device_type="wireless_access_point",
        management_ip="172.30.0.99",
        mac_address="AA:BB:CC:DD:EE:99",
    )


def test_device_database_persists_identity_and_configuration(tmp_path):
    database_path = tmp_path / "device.db"
    database = create_database(database_path)

    assert database.get_device_info()["device_id"] == "device-test"
    assert database.get_configuration()["config_version"] == 0

    database.apply_configuration(
        1,
        {"ssid": "Office", "vlan_id": 100, "location": "Lab"},
    )
    reopened = create_database(database_path)
    configuration = reopened.get_configuration()

    assert configuration["ssid"] == "Office"
    assert configuration["vlan_id"] == 100
    assert configuration["location"] == "Lab"
    assert configuration["config_version"] == 1


def test_device_database_rejects_stale_configuration(tmp_path):
    database = create_database(tmp_path / "device.db")
    database.apply_configuration(2, {"ssid": "Newest"})

    with pytest.raises(StaleConfigurationError):
        database.apply_configuration(1, {"ssid": "Old"})


def test_grpc_service_supports_all_device_rpcs(tmp_path):
    import device_pb2
    import device_pb2_grpc

    from app.server import create_server
    database = create_database(tmp_path / "device.db")
    server = create_server(database, max_workers=2)
    port = server.add_insecure_port("127.0.0.1:0")
    assert port
    server.start()

    channel = grpc.insecure_channel(f"127.0.0.1:{port}")
    try:
        grpc.channel_ready_future(channel).result(timeout=3)
        stub = device_pb2_grpc.DeviceServiceStub(channel)

        info = stub.GetDeviceInfo(device_pb2.GetDeviceInfoRequest(), timeout=2)
        assert info.device_id == "device-test"
        assert info.management_ip == "172.30.0.99"

        applied = stub.ApplyConfiguration(
            device_pb2.ApplyConfigurationRequest(
                config_version=1,
                device_name="Updated AP",
                mac_address="aa:bb:cc:dd:ee:01",
                ssid="Office",
                vlan_id=100,
                location="Lab",
            ),
            timeout=2,
        )
        assert applied.config_version == 1
        assert applied.updated_at

        config = stub.GetConfiguration(
            device_pb2.GetConfigurationRequest(),
            timeout=2,
        )
        assert config.device_name == "Updated AP"
        assert config.mac_address == "AA:BB:CC:DD:EE:01"
        assert config.ssid == "Office"
        assert config.vlan_id == 100
        assert config.location == "Lab"

        echo = stub.Echo(
            device_pb2.EchoRequest(sequence=7, payload="ping"),
            timeout=2,
        )
        assert echo.sequence == 7
        assert echo.payload == "ping"
        assert echo.device_id == "device-test"
        assert echo.server_time_unix_ms > 0

        with pytest.raises(grpc.RpcError) as error:
            stub.ApplyConfiguration(
                device_pb2.ApplyConfigurationRequest(
                    config_version=2,
                    vlan_id=4095,
                ),
                timeout=2,
            )
        assert error.value.code() == grpc.StatusCode.INVALID_ARGUMENT

        with pytest.raises(grpc.RpcError) as error:
            stub.ApplyConfiguration(
                device_pb2.ApplyConfigurationRequest(
                    config_version=1,
                    ssid="Stale",
                ),
                timeout=2,
            )
        assert error.value.code() == grpc.StatusCode.FAILED_PRECONDITION

        cleared = stub.ApplyConfiguration(
            device_pb2.ApplyConfigurationRequest(
                config_version=2,
                clear_vlan_id=True,
            ),
            timeout=2,
        )
        assert cleared.config_version == 2
        assert not stub.GetConfiguration(
            device_pb2.GetConfigurationRequest(),
            timeout=2,
        ).HasField("vlan_id")
    finally:
        channel.close()
        server.stop(grace=0).wait()
