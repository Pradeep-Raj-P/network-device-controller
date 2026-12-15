
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from app.database.connection import Base


class DeviceStatusHistory(Base):
    __tablename__ = "device_status_history"

    id = Column(Integer, primary_key=True, index=True)

    device_id = Column(
        Integer,
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False
    )

    status = Column(String(20), nullable=False)

    changed_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
