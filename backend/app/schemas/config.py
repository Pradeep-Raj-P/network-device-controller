
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DeviceConfigCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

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

    @model_validator(mode="after")
    def require_configuration_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one configuration field must be provided")
        return self
