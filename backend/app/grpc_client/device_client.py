import os
from ipaddress import ip_address

import grpc


class DeviceCommunicationError(Exception):
    pass


class DeviceTimeoutError(DeviceCommunicationError):
    pass


class DeviceClient:
    def __init__(self, port: int | None = None, timeout_seconds: float | None = None):
        self.port = (
            int(os.getenv("DEVICE_GRPC_PORT", "8080"))
            if port is None
            else port
        )
        self.timeout_seconds = (
            float(os.getenv("DEVICE_GRPC_TIMEOUT_SECONDS", "5"))
            if timeout_seconds is None
            else timeout_seconds
        )
        if not 1 <= self.port <= 65535:
            raise ValueError("DEVICE_GRPC_PORT must be between 1 and 65535")
        if self.timeout_seconds <= 0:
            raise ValueError("DEVICE_GRPC_TIMEOUT_SECONDS must be positive")

    def get_device_info(self, management_ip: str):
        import device_pb2

        return self._call(
            management_ip,
            "GetDeviceInfo",
            device_pb2.GetDeviceInfoRequest(),
        )

    def apply_configuration(
        self,
        management_ip: str,
        config_version: int,
        configuration: dict,
    ):
        import device_pb2

        request = device_pb2.ApplyConfigurationRequest(
            config_version=config_version,
        )
        for field in (
            "device_name",
            "device_type",
            "mac_address",
            "ssid",
            "vlan_id",
            "location",
        ):
            value = configuration[field]
            if value is not None:
                setattr(request, field, value)
            elif field in ("mac_address", "ssid", "vlan_id", "location"):
                setattr(request, f"clear_{field}", True)
        return self._call(management_ip, "ApplyConfiguration", request)

    def get_configuration(self, management_ip: str):
        import device_pb2

        return self._call(
            management_ip,
            "GetConfiguration",
            device_pb2.GetConfigurationRequest(),
        )

    def echo(self, management_ip: str, sequence: int, payload: str):
        import device_pb2

        response = self._call(
            management_ip,
            "Echo",
            device_pb2.EchoRequest(sequence=sequence, payload=payload),
        )
        if response.sequence != sequence or response.payload != payload:
            raise DeviceCommunicationError(
                f"Device at {management_ip} returned an invalid health response"
            )
        return response

    def _call(self, management_ip: str, method_name: str, request):
        import device_pb2_grpc

        parsed_ip = ip_address(management_ip)
        host = f"[{parsed_ip}]" if parsed_ip.version == 6 else str(parsed_ip)
        target = f"{host}:{self.port}"
        try:
            with grpc.insecure_channel(target) as channel:
                stub = device_pb2_grpc.DeviceServiceStub(channel)
                method = getattr(stub, method_name)
                return method(request, timeout=self.timeout_seconds)
        except grpc.RpcError as error:
            if error.code() == grpc.StatusCode.DEADLINE_EXCEEDED:
                raise DeviceTimeoutError(
                    f"Device at {management_ip} did not respond before the deadline"
                ) from error
            raise DeviceCommunicationError(
                f"Could not communicate with device at {management_ip}"
            ) from error
