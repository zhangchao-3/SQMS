"""项目管理 ORM 模型 — qm_project、qm_work_item_snapshot。"""

from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QmProject(Base):
    """项目主表。"""

    __tablename__ = "qm_project"

    project_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    project_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    project_name: Mapped[str] = mapped_column(String(100), nullable=False)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    folder_name: Mapped[str | None] = mapped_column(String(100), default=None)
    project_status: Mapped[str] = mapped_column(String(30), default="IN_PROGRESS", nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(50), default=None)
    start_date: Mapped[date | None] = mapped_column(Date, default=None)
    planned_end_date: Mapped[date | None] = mapped_column(Date, default=None)
    actual_end_date: Mapped[date | None] = mapped_column(Date, default=None)
    risk_level: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    summary: Mapped[str | None] = mapped_column(String(500), default=None)
    created_by: Mapped[str] = mapped_column(String(50), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class QmWorkItemSnapshot(Base):
    """项目工作项快照表。"""

    __tablename__ = "qm_work_item_snapshot"

    item_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    item_code: Mapped[str | None] = mapped_column(String(50), default=None)
    project_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    project_name: Mapped[str] = mapped_column(String(100), nullable=False)
    folder_name: Mapped[str | None] = mapped_column(String(100), default=None)
    item_type: Mapped[str] = mapped_column(String(30), nullable=False)
    item_title: Mapped[str] = mapped_column(String(200), nullable=False)
    item_status: Mapped[str] = mapped_column(String(30), nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(50), default=None)
    sprint_name: Mapped[str | None] = mapped_column(String(100), default=None)
    parent_work_item: Mapped[str | None] = mapped_column(String(200), default=None)
    priority_name: Mapped[str | None] = mapped_column(String(30), default=None)
    version_name: Mapped[str | None] = mapped_column(String(100), default=None)
    work_source: Mapped[str | None] = mapped_column(String(100), default=None)
    planned_finish_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    actual_finish_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    start_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    registered_workload: Mapped[str | None] = mapped_column(String(30), default=None)
    is_temp_task: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    progress_desc: Mapped[str | None] = mapped_column(String(500), default=None)
    risk_desc: Mapped[str | None] = mapped_column(String(500), default=None)
    source_system: Mapped[str] = mapped_column(String(50), default="PingCode")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
