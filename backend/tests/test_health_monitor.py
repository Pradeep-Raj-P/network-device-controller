import asyncio
import time
from types import SimpleNamespace

from app.grpc_client.device_client import DeviceCommunicationError
from app.models.device import Device
from app.models.device_config import DeviceConfig
from app.models.device_health import DeviceHealth
from app.models.device_history import DeviceStatusHistory
from app.schemas.device import DeviceCreate
from app.repositories.device_repository import register_device
from app.services.health_monitor import run_health_check_cycle


class FakeEchoClient:
    def __init__(self):
        self.failure = None
        self.apply_error = None
        self.configurations = {}
        self.applied_configurations = {}

    def echo(self, management_ip, sequence, payload):
        if self.failure:
            raise self.failure
        return object()

    def get_configuration(self, management_ip):
        configuration = self.configurations.get(management_ip)
        if configuration is None:
            configuration = {
                "device_name": "",
                "device_type": "",
                "mac_address": None,
                "ssid": None,
                "vlan_id": None,
                "location": None,
                "config_version": 0,
            }
        return FakeConfigurationResponse(**configuration)

    def apply_configuration(self, management_ip, config_version, configuration):
        if self.apply_error:
            raise self.apply_error
        applied = {**configuration, "config_version": config_version}
        self.configurations[management_ip] = applied
        self.applied_configurations[management_ip] = configuration
        return SimpleNamespace(config_version=config_version)


class FakeConfigurationResponse:
    def __init__(self, **configuration):
        self.__dict__.update(configuration)

    def HasField(self, field):
        return getattr(self, field) is not None


def test_health_monitor_marks_offline_after_two_failures_and_tracks_recovery(
    session_factory,
):
    with session_factory() as db:
        device = register_device(
            db,
            DeviceCreate(
                device_name="Health test AP",
                management_ip="192.168.1.25",
                device_type="Wireless Access Point",
            ),
            device_id="health-test-device",
        )
        device_id = device.id

    client = FakeEchoClient()
    asyncio.run(run_health_check_cycle(session_factory, client))
    with session_factory() as db:
        assert db.get(Device, device_id).status == "online"
        first_seen = db.query(DeviceHealth).filter_by(device_id=device_id).one().last_seen
        assert first_seen is not None

    client.failure = DeviceCommunicationError("Device did not respond")
    asyncio.run(run_health_check_cycle(session_factory, client))
    with session_factory() as db:
        assert db.get(Device, device_id).status == "online"
        health = db.query(DeviceHealth).filter_by(device_id=device_id).one()
        assert health.consecutive_failures == 1
        assert health.last_seen == first_seen

    asyncio.run(run_health_check_cycle(session_factory, client))
    with session_factory() as db:
        assert db.get(Device, device_id).status == "offline"
        assert db.query(DeviceHealth).filter_by(device_id=device_id).one().consecutive_failures == 2

    client.failure = None
    asyncio.run(run_health_check_cycle(session_factory, client))
    with session_factory() as db:
        assert db.get(Device, device_id).status == "online"
        assert db.query(DeviceHealth).filter_by(device_id=device_id).one().consecutive_failures == 0
        assert [
            event.status
            for event in db.query(DeviceStatusHistory)
            .filter_by(device_id=device_id)
            .order_by(DeviceStatusHistory.id)
            .all()
        ] == ["online", "offline", "online"]
        assert db.query(DeviceHealth).filter_by(device_id=device_id).one().last_seen >= first_seen


def test_health_echo_automatically_retries_out_of_sync_configuration(session_factory):
    with session_factory() as db:
        device = register_device(
            db,
            DeviceCreate(
                device_name="Recovering AP",
                management_ip="192.168.1.28",
                device_type="Wireless Access Point",
            ),
            device_id="recovering-device",
        )
        config = db.query(DeviceConfig).filter_by(device_id=device.id).one()
        config.ssid = "Staff WiFi"
        config.vlan_id = 80
        config.location = "Second floor"
        db.commit()
        device_id = device.id

    client = FakeEchoClient()
    asyncio.run(run_health_check_cycle(session_factory, client))

    with session_factory() as db:
        config = db.query(DeviceConfig).filter_by(device_id=device_id).one()
        assert db.get(Device, device_id).status == "online"
        assert config.sync_status == "synced"
        assert config.config_version == 1
    assert client.applied_configurations["192.168.1.28"] == {
        "device_name": "Recovering AP",
        "device_type": "Wireless Access Point",
        "mac_address": None,
        "ssid": "Staff WiFi",
        "vlan_id": 80,
        "location": "Second floor",
    }


def test_failed_health_echo_resync_keeps_configuration_out_of_sync(session_factory):
    from app.grpc_client.device_client import DeviceCommunicationError

    with session_factory() as db:
        device = register_device(
            db,
            DeviceCreate(
                device_name="Unavailable AP",
                management_ip="192.168.1.29",
                device_type="Wireless Access Point",
            ),
            device_id="unavailable-device",
        )
        device_id = device.id

    client = FakeEchoClient()
    client.apply_error = DeviceCommunicationError("Device did not accept configuration")
    asyncio.run(run_health_check_cycle(session_factory, client))

    with session_factory() as db:
        config = db.query(DeviceConfig).filter_by(device_id=device_id).one()
        assert db.get(Device, device_id).status == "online"
        assert config.sync_status == "out_of_sync"


def test_health_monitor_does_not_mark_offline_after_only_one_failed_probe(
    session_factory,
):
    with session_factory() as db:
        device = register_device(
            db,
            DeviceCreate(
                device_name="New AP",
                management_ip="192.168.1.26",
                device_type="Wireless Access Point",
            ),
            device_id="new-device",
        )
        device_id = device.id

    client = FakeEchoClient()
    client.failure = DeviceCommunicationError("Device did not respond")
    asyncio.run(run_health_check_cycle(session_factory, client))

    with session_factory() as db:
        assert db.get(Device, device_id).status == "offline"
        assert db.query(DeviceStatusHistory).filter_by(device_id=device_id).count() == 0


def test_monitor_task_starts_once_and_stops_with_application(monkeypatch):
    from app.main import app
    import app.main as main_module

    started = []

    async def monitor(stop_event):
        started.append(True)
        await stop_event.wait()

    monkeypatch.setattr(main_module, "monitor_devices", monitor)

    async def run_lifespan():
        async with app.router.lifespan_context(app):
            task = app.state.health_monitor_task
            await asyncio.sleep(0)
            assert len(started) == 1
            assert not task.done()
        assert task.done()

    asyncio.run(run_lifespan())


def test_slow_grpc_probe_does_not_block_monitor_event_loop(session_factory):
    with session_factory() as db:
        register_device(
            db,
            DeviceCreate(
                device_name="Slow AP",
                management_ip="192.168.1.27",
                device_type="Wireless Access Point",
            ),
            device_id="slow-device",
        )

    class SlowEchoClient(FakeEchoClient):
        def echo(self, management_ip, sequence, payload):
            time.sleep(0.1)
            return super().echo(management_ip, sequence, payload)

    async def verify_responsive_loop():
        cycle = asyncio.create_task(
            run_health_check_cycle(session_factory, SlowEchoClient())
        )
        await asyncio.sleep(0.01)
        assert not cycle.done()
        await cycle

    asyncio.run(verify_responsive_loop())
