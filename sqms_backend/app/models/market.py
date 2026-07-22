"""市场问题 ORM 模型 — qm_market_online_issue、qm_market_offline_issue、qm_market_offline_attachment。"""

from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Integer, String, Text, func

from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QmMarketOnlineIssue(Base):
    """市场线上反馈问题表。"""

    __tablename__ = "qm_market_online_issue"

    issue_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    issue_code: Mapped[str | None] = mapped_column(String(50), default=None, unique=True)
    issue_title: Mapped[str] = mapped_column(String(200), nullable=False)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    project_name: Mapped[str] = mapped_column(String(100), nullable=False)
    issue_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    found_version: Mapped[str | None] = mapped_column(String(50), default=None)
    issue_category: Mapped[str | None] = mapped_column(String(50), default=None)
    creator_name: Mapped[str | None] = mapped_column(String(50), default=None)
    owner_name: Mapped[str | None] = mapped_column(String(50), default=None)
    expect_close_at: Mapped[date | None] = mapped_column(Date, default=None)
    closed_at: Mapped[date | None] = mapped_column(Date, default=None)
    issue_status: Mapped[str] = mapped_column(String(30), nullable=False)
    remark: Mapped[str | None] = mapped_column(Text, default=None)
    source_system: Mapped[str] = mapped_column(String(50), default="PingCode")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    test_smoke_result: Mapped[str | None] = mapped_column(String(50), default=None)
    dev_smoke_result: Mapped[str | None] = mapped_column(String(50), default=None)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class QmMarketOfflineIssue(Base):
    """市场线下反馈问题表。"""

    __tablename__ = "qm_market_offline_issue"

    offline_issue_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    device_sn: Mapped[str | None] = mapped_column(String(200), default=None)
    controller_sn: Mapped[str | None] = mapped_column(String(200), default=None)
    feedback_date: Mapped[date] = mapped_column(Date, nullable=False)
    reporter_name: Mapped[str | None] = mapped_column(String(100), default=None)
    region_name: Mapped[str | None] = mapped_column(String(100), default=None)
    product_name: Mapped[str | None] = mapped_column(String(100), default=None)
    project_name: Mapped[str | None] = mapped_column(String(200), default=None)
    domain_name: Mapped[str | None] = mapped_column(String(200), default=None)
    issue_desc: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str | None] = mapped_column(Text, default=None)
    progress_status: Mapped[str] = mapped_column(String(30), nullable=False)
    progress_detail: Mapped[str | None] = mapped_column(Text, default=None)
    remark: Mapped[str | None] = mapped_column(Text, default=None)
    created_by: Mapped[str] = mapped_column(String(50), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class QmMarketOfflineAttachment(Base):
    """线下问题附件表。"""

    __tablename__ = "qm_market_offline_attachment"

    attachment_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    offline_issue_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str | None] = mapped_column(String(30), default=None)
    file_size_kb: Mapped[int | None] = mapped_column(Integer, default=None)
    file_path: Mapped[str | None] = mapped_column(String(500), default=None)
    uploader_name: Mapped[str | None] = mapped_column(String(50), default=None)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    upload_status: Mapped[str] = mapped_column(String(20), default="UPLOADED", nullable=False)
