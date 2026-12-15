
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, DateTime, ForeignKey
from app.database.connection import Base


class DeviceHealth(Base):
    __tablename__ = "device_health"

    id = Column(Integer, primary_key=True, index=True)

    device_id = Column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    consecutive_failures = Column(Integer, default=0)

    last_seen = Column(DateTime(timezone=True), nullable=True)

    last_checked = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
