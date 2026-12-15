
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime
from app.database.connection import Base


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)

    # Unique identity returned by the device gRPC service
    device_id = Column(String(100), unique=True, nullable=True, index=True)

    device_name = Column(String(100), nullable=False)

    # Management IP is unique and will be immutable after onboarding
    management_ip = Column(String(45), unique=True, nullable=False)

    device_type = Column(String(50), nullable=False)

    mac_address = Column(String(17), nullable=True)

    status = Column(String(20), default="offline", nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )
