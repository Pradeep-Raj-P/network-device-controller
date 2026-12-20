
import re
from ipaddress import ip_address
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


MAC_ADDRESS_PATTERN = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")


def validate_management_ip(value: str) -> str:
    try:
        ip_address(value)
    except ValueError as error:
        raise ValueError("Invalid management IP address") from error
    return value


def normalize_mac_address(value: Optional[str]) -> Optional[str]:
    if value is None:
        return value

    if not MAC_ADDRESS_PATTERN.fullmatch(value):
        raise ValueError("Invalid MAC address")

    return value.upper()


class DeviceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_name: str = Field(min_length=1, max_length=100)
    management_ip: str
    device_type: str = Field(min_length=1, max_length=50)
    mac_address: Optional[str] = None

    @field_validator("management_ip")
    @classmethod
    def validate_ip(cls, value):
        return validate_management_ip(value)

    @field_validator("mac_address")
    @classmethod
    def validate_mac(cls, value):
        return normalize_mac_address(value)


class DeviceOnboard(BaseModel):
    model_config = ConfigDict(extra="forbid")

    management_ip: str

    @field_validator("management_ip")
    @classmethod
    def validate_ip(cls, value):
        return validate_management_ip(value)


class DeviceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    device_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    device_type: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50
    )

    mac_address: Optional[str] = None

    @field_validator("mac_address")
    @classmethod
    def validate_mac(cls, value):
        return normalize_mac_address(value)

    @model_validator(mode="after")
    def require_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one device field must be provided")
        for field in ("device_name", "device_type"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self
