import asyncio
import logging
import os
import time
from datetime import datetime, timezone

from app.database.connection import SessionLocal
from app.grpc_client.device_client import (
    DeviceClient,
    DeviceCommunicationError,
    DeviceTimeoutError,
)
from app.models.device import Device
from app.models.device_config import DeviceConfig
from app.models.device_health import DeviceHealth
from app.models.device_history import DeviceStatusHistory
from app.services.config_sync import synchronize_configuration


logger = logging.getLogger(__name__)
HEALTH_CHECK_PAYLOAD = "controller-health-check"


async def run_health_check_cycle(
    session_factory=SessionLocal,
    device_client=None,
    failure_threshold=None,
):
    client = device_client or DeviceClient()
    threshold = (
        int(os.getenv("HEALTH_FAILURE_THRESHOLD", "2"))
        if failure_threshold is None
        else failure_threshold
    )
    if threshold < 1:
        raise ValueError("HEALTH_FAILURE_THRESHOLD must be positive")
    with session_factory() as db:
        devices = db.query(Device.id, Device.management_ip).order_by(Device.id).all()

    sequence = time.time_ns()

    async def probe(device_id, management_ip):
        try:
            await asyncio.to_thread(
                client.echo,
                management_ip,
                sequence + device_id,
                HEALTH_CHECK_PAYLOAD,
            )
            return device_id, True
        except (DeviceTimeoutError, DeviceCommunicationError) as error:
            logger.warning(
                "Health check failed device_id=%s management_ip=%s error=%s",
                device_id,
                management_ip,
                error,
            )
            return device_id, False

    results = await asyncio.gather(
        *(probe(device_id, management_ip) for device_id, management_ip in devices)
    )
    await asyncio.to_thread(
        _persist_results,
        session_factory,
        results,
        threshold,
    )
    await asyncio.gather(
        *(
            asyncio.to_thread(
                _sync_out_of_sync_device,
                session_factory,
                client,
                device_id,
            )
            for device_id, is_online in results
            if is_online
        )
    )


def _sync_out_of_sync_device(session_factory, device_client, device_id):
    with session_factory() as db:
        device = db.get(Device, device_id)
        if device is None:
            return

        config = (
            db.query(DeviceConfig)
            .filter(DeviceConfig.device_id == device_id)
            .first()
        )
        if config is None or config.sync_status != "out_of_sync":
            return

        try:
            synchronize_configuration(db, device, config, device_client)
        except (DeviceTimeoutError, DeviceCommunicationError) as error:
            logger.warning(
                "Automatic configuration sync failed device_id=%s management_ip=%s error=%s",
                device_id,
                device.management_ip,
                error,
            )


def _persist_results(session_factory, results, failure_threshold):
    checked_at = datetime.now(timezone.utc)
    with session_factory() as db:
        for device_id, is_online in results:
            device = db.get(Device, device_id)
            if device is None:
                continue

            health = db.query(DeviceHealth).filter_by(device_id=device_id).first()
            if health is None:
                health = DeviceHealth(device_id=device_id, consecutive_failures=0)
                db.add(health)

            health.last_checked = checked_at
            if is_online:
                health.consecutive_failures = 0
                health.last_seen = checked_at
                new_status = "online"
            else:
                health.consecutive_failures += 1
                new_status = (
                    "offline"
                    if health.consecutive_failures >= failure_threshold
                    else device.status
                )

            if new_status != device.status:
                device.status = new_status
                db.add(
                    DeviceStatusHistory(
                        device_id=device_id,
                        status=new_status,
                        changed_at=checked_at,
                    )
                )

        db.commit()


async def monitor_devices(stop_event, session_factory=SessionLocal):
    interval = float(os.getenv("MONITOR_INTERVAL", "60"))
    if interval <= 0:
        raise ValueError("MONITOR_INTERVAL must be positive")
    while not stop_event.is_set():
        try:
            await run_health_check_cycle(session_factory=session_factory)
        except Exception:
            logger.exception("Device health monitoring cycle failed")

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
