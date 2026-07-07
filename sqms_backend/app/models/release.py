"""发版记录 ORM 模型 — qm_release_record。"""

from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QmReleaseRecord(Base):
    """发版记录表。"""

    __tablename__ = "qm_release_record"

    release_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    serial_no: Mapped[int | None] = mapped_column(Integer, default=None)
    business_type: Mapped[str] = mapped_column(String(200), nullable=False)
    project_name: Mapped[str] = mapped_column(String(200), nullable=False)
    version_no: Mapped[str] = mapped_column(String(200), nullable=False)
    version_desc: Mapped[str] = mapped_column(Text, nullable=False)
    version_type: Mapped[str] = mapped_column(String(100), nullable=False)
    release_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_success: Mapped[str] = mapped_column(String(50), nullable=False)
    process_monitor: Mapped[str] = mapped_column(String(50), nullable=False)
    created_by: Mapped[str] = mapped_column(String(50), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
