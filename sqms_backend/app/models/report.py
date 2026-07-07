"""月报与模板 ORM — qm_template_version、qm_template_block、qm_report_task。"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QmTemplateVersion(Base):
    """模板版本表。"""

    __tablename__ = "qm_template_version"

    template_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    template_name: Mapped[str] = mapped_column(String(150), nullable=False)
    template_version: Mapped[str] = mapped_column(String(50), nullable=False)
    scope_desc: Mapped[str | None] = mapped_column(String(200), default=None)
    publish_status: Mapped[str] = mapped_column(String(30), nullable=False)
    ai_block_desc: Mapped[str | None] = mapped_column(String(255), default=None)
    owner_name: Mapped[str | None] = mapped_column(String(50), default=None)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    description: Mapped[str | None] = mapped_column(String(500), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class QmTemplateBlock(Base):
    """模板板块表。"""

    __tablename__ = "qm_template_block"

    block_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    block_name: Mapped[str] = mapped_column(String(100), nullable=False)
    block_type: Mapped[str] = mapped_column(String(50), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    field_mapping_desc: Mapped[str | None] = mapped_column(String(500), default=None)
    completion_rate: Mapped[float | None] = mapped_column(Numeric(5, 2), default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class QmReportTask(Base):
    """月报生成任务表。"""

    __tablename__ = "qm_report_task"

    report_task_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    report_name: Mapped[str] = mapped_column(String(150), nullable=False)
    report_month: Mapped[str] = mapped_column(String(7), nullable=False)
    template_version: Mapped[str] = mapped_column(String(50), nullable=False)
    task_status: Mapped[str] = mapped_column(String(30), nullable=False)
    duration_desc: Mapped[str | None] = mapped_column(String(50), default=None)
    operator_name: Mapped[str | None] = mapped_column(String(50), default=None)
    output_file_path: Mapped[str | None] = mapped_column(String(500), default=None)
    fail_reason: Mapped[str | None] = mapped_column(String(500), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
