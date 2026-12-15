
from typing import Optional

from pydantic import BaseModel, Field


class DeviceConfigCreate(BaseModel):

    ssid: Optional[str] = Field(
        default=None,
        max_length=32
    )

    vlan_id: Optional[int] = Field(
        default=None,
        ge=1,
        le=4094
    )

    location: Optional[str] = Field(
        default=None,
        max_length=200
    )
