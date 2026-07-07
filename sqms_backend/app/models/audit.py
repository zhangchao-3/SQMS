"""审计与闭环 ORM 模型 — qm_audit_issue、qm_audit_attachment。"""

from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QmAuditIssue(Base):
    """审计与闭环问题表。"""

    __tablename__ = "qm_audit_issue"

    audit_issue_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    project_name: Mapped[str] = mapped_column(String(100), nullable=False)
    version_or_sprint: Mapped[str | None] = mapped_column(String(100), default=None)
    stage_name: Mapped[str] = mapped_column(String(50), nullable=False)
    issue_type: Mapped[str] = mapped_column(String(50), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(50), nullable=False)
    expected_fix_date: Mapped[date | None] = mapped_column(Date, default=None)
    issue_desc: Mapped[str] = mapped_column(Text, nullable=False)
    issue_status: Mapped[str] = mapped_column(String(30), default="待整改", nullable=False)
    actual_fix_date: Mapped[date | None] = mapped_column(Date, default=None)
    image_label: Mapped[str | None] = mapped_column(String(100), default=None)
    remark: Mapped[str | None] = mapped_column(String(500), default=None)
    created_by: Mapped[str] = mapped_column(String(50), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class QmAuditAttachment(Base):
    """审计问题附件表。"""

    __tablename__ = "qm_audit_attachment"

    attachment_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    audit_issue_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(500), default=None)
    file_size_kb: Mapped[int | None] = mapped_column(Integer, default=None)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
