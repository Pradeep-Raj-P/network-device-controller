
import re
from ipaddress import ip_address
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class DeviceCreate(BaseModel):

    device_name: str = Field(min_length=1, max_length=100)

    management_ip: str

    device_type: str = Field(min_length=1, max_length=50)

    mac_address: Optional[str] = None

    @field_validator("management_ip")
    @classmethod
    def validate_ip(cls, value):
        try:
            ip_address(value)
        except ValueError:
            raise ValueError("Invalid management IP address")
        return value

    @field_validator("mac_address")
    @classmethod
    def validate_mac(cls, value):
        if value is None:
            return value

        pattern = r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$"

        if not re.match(pattern, value):
            raise ValueError("Invalid MAC address")

        return value.upper()


class DeviceUpdate(BaseModel):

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

    # management_ip is deliberately excluded.
