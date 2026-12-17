import re
import time

import grpc
import device_pb2
import device_pb2_grpc

from app.database import DeviceDatabase, StaleConfigurationError


MAC_ADDRESS_PATTERN = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")


class DeviceService(device_pb2_grpc.DeviceServiceServicer):
    def __init__(self, database: DeviceDatabase):
        self.database = database

    def GetDeviceInfo(self, request, context):
        info = self.database.get_device_info()
        return device_pb2.GetDeviceInfoResponse(
            device_id=info["device_id"],
            device_name=info["device_name"],
            device_type=info["device_type"],
            management_ip=info["management_ip"],
            mac_address=info["mac_address"] or "",
        )

    def ApplyConfiguration(self, request, context):
        if request.config_version < 1:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Configuration version must be positive",
            )

        changes = {}
        for field in (
            "device_name",
            "device_type",
            "mac_address",
            "ssid",
            "vlan_id",
            "location",
        ):
            if request.HasField(field):
                changes[field] = getattr(request, field)

        for field in ("mac_address", "ssid", "vlan_id", "location"):
            if getattr(request, f"clear_{field}"):
                if request.HasField(field):
                    context.abort(
                        grpc.StatusCode.INVALID_ARGUMENT,
                        f"Provide either {field} or clear_{field}, not both",
                    )
                changes[field] = None

        validation_error = self._validate_changes(changes)
        if validation_error:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, validation_error)

        try:
            applied = self.database.apply_configuration(
                request.config_version,
                changes,
            )
        except StaleConfigurationError as error:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(error))
        except ValueError as error:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(error))

        return device_pb2.ApplyConfigurationResponse(
            config_version=applied["config_version"],
            updated_at=applied["updated_at"],
        )

    def GetConfiguration(self, request, context):
        config = self.database.get_configuration()
        response = device_pb2.GetConfigurationResponse(
            device_name=config["device_name"],
            device_type=config["device_type"],
            config_version=config["config_version"],
            updated_at=config["updated_at"],
        )
        for field in ("mac_address", "ssid", "vlan_id", "location"):
            if config[field] is not None:
                setattr(response, field, config[field])
        return response

    def Echo(self, request, context):
        return device_pb2.EchoResponse(
            sequence=request.sequence,
            payload=request.payload,
            device_id=self.database.device_id,
            server_time_unix_ms=time.time_ns() // 1_000_000,
        )

    @staticmethod
    def _validate_changes(changes):
        if not changes:
            return "At least one configuration field must be provided"
        if "device_name" in changes and not (
            1 <= len(changes["device_name"]) <= 100
        ):
            return "Device name must be between 1 and 100 characters"
        if "device_type" in changes and not (
            1 <= len(changes["device_type"]) <= 50
        ):
            return "Device type must be between 1 and 50 characters"
        if "mac_address" in changes and changes["mac_address"] is not None:
            if not MAC_ADDRESS_PATTERN.fullmatch(changes["mac_address"]):
                return "Invalid MAC address"
            changes["mac_address"] = changes["mac_address"].upper()
        if "ssid" in changes and changes["ssid"] is not None:
            if len(changes["ssid"]) > 32:
                return "SSID cannot exceed 32 characters"
        if "location" in changes and changes["location"] is not None:
            if len(changes["location"]) > 200:
                return "Location cannot exceed 200 characters"
        if "vlan_id" in changes and changes["vlan_id"] is not None:
            if not 1 <= changes["vlan_id"] <= 4094:
                return "VLAN ID must be between 1 and 4094"
        return None