import asyncio
import time

from app.grpc_client.device_client import DeviceCommunicationError
from app.models.device import Device
from app.models.device_health import DeviceHealth
from app.models.device_history import DeviceStatusHistory
from app.schemas.device import DeviceCreate
from app.repositories.device_repository import register_device
from app.services.health_monitor import run_health_check_cycle


class FakeEchoClient:
    def __init__(self):
        self.failure = None

    def echo(self, management_ip, sequence, payload):
        if self.failure:
            raise self.failure
        return object()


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
