# -*- coding: utf-8 -*-
"""研发缺陷 ORM 模型 — 按项目组拆分为 4 张表。"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DefectBaseMixin:
    """缺陷表公共字段 mixin。"""

    defect_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    defect_code: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    project_name: Mapped[str] = mapped_column(String(100), nullable=False)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    module_name: Mapped[str] = mapped_column(String(100), nullable=False)
    owner_name: Mapped[str | None] = mapped_column(String(50), default=None)
    creator_name: Mapped[str | None] = mapped_column(String(50), default=None)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    defect_status: Mapped[str] = mapped_column(String(30), nullable=False)
    source_system: Mapped[str] = mapped_column(String(50), default="PingCode")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    root_cause: Mapped[str | None] = mapped_column(String(500), default=None)
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class QmDefectOper(DefectBaseMixin, Base):
    """运营平台缺陷明细。"""

    __tablename__ = "qm_defect_oper"


class QmDefectCgbas(DefectBaseMixin, Base):
    """CGBAS商业版缺陷明细。"""

    __tablename__ = "qm_defect_cgbas"


class QmDefectStar(DefectBaseMixin, Base):
    """SWAS星基项目缺陷明细。"""

    __tablename__ = "qm_defect_star"


class QmDefectSwas(DefectBaseMixin, Base):
    """SWAS自运营维护项目缺陷明细。"""

    __tablename__ = "qm_defect_swas"
