from sqlalchemy import Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[str] = mapped_column(String, index=True)
    cloud_provider: Mapped[str] = mapped_column(String, index=True)
    region: Mapped[str] = mapped_column(String, index=True)
    service: Mapped[str] = mapped_column(String, index=True)
    resource_id: Mapped[str] = mapped_column(String, index=True)
    resource_type: Mapped[str] = mapped_column(String, index=True)
    instance_type: Mapped[str] = mapped_column(String)
    cpu_utilization: Mapped[float] = mapped_column(Float)
    memory_utilization: Mapped[float] = mapped_column(Float)
    network_in: Mapped[float] = mapped_column(Float)
    network_out: Mapped[float] = mapped_column(Float)
    storage_used: Mapped[float] = mapped_column(Float)
    running_hours: Mapped[float] = mapped_column(Float)
    request_count: Mapped[int] = mapped_column(Integer)
    cost: Mapped[float] = mapped_column(Float)
