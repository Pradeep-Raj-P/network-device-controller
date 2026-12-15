
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint
)

from app.database.connection import Base


class DeviceConfig(Base):
    __tablename__ = "device_configs"

    id = Column(Integer, primary_key=True, index=True)

    device_id = Column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False
    )

    ssid = Column(String(32), nullable=True)

    vlan_id = Column(Integer, nullable=True)

    location = Column(String(200), nullable=True)

    config_version = Column(Integer, default=1, nullable=False)

    sync_status = Column(
        String(30),
        default="out_of_sync",
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint("device_id", name="uq_device_config"),
    )
