from concurrent.futures import ThreadPoolExecutor
import logging
import os
import signal
from threading import Event

import grpc
import device_pb2_grpc

from app.database import DeviceDatabase
from app.services import DeviceService


logger = logging.getLogger("device_service")


def create_server(database: DeviceDatabase, max_workers: int):
    server = grpc.server(ThreadPoolExecutor(max_workers=max_workers))
    device_pb2_grpc.add_DeviceServiceServicer_to_server(
        DeviceService(database),
        server,
    )
    return server


def main():
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    device_id = os.getenv("DEVICE_ID")
    management_ip = os.getenv("DEVICE_IP")
    if not device_id:
        raise RuntimeError("DEVICE_ID environment variable is required")
    if not management_ip:
        raise RuntimeError("DEVICE_IP environment variable is required")

    database = DeviceDatabase(
        path=os.getenv("DEVICE_DB_PATH", "/var/lib/device/device.db"),
        device_id=device_id,
        device_name=os.getenv("DEVICE_NAME", f"Simulated {device_id}"),
        device_type=os.getenv("DEVICE_TYPE", "wireless_access_point"),
        management_ip=management_ip,
        mac_address=os.getenv("DEVICE_MAC_ADDRESS"),
    )
    port = int(os.getenv("GRPC_PORT", "50051"))
    bind_address = os.getenv("GRPC_BIND_ADDRESS", "0.0.0.0")
    server = create_server(
        database,
        max_workers=int(os.getenv("GRPC_MAX_WORKERS", "10")),
    )
    bound_port = server.add_insecure_port(f"{bind_address}:{port}")
    if not bound_port:
        raise RuntimeError(f"Could not bind gRPC server to port {port}")

    shutdown_requested = Event()

    def request_shutdown(signum, _frame):
        logger.info("gRPC device service stopping signal=%s", signum)
        shutdown_requested.set()

    signal.signal(signal.SIGTERM, request_shutdown)
    signal.signal(signal.SIGINT, request_shutdown)
    server.start()
    logger.info(
        "gRPC device service started device_id=%s port=%s",
        device_id,
        bound_port,
    )
    try:
        shutdown_requested.wait()
    finally:
        server.stop(grace=5).wait()


if __name__ == "__main__":
    main()