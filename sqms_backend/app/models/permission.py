"""权限 ORM 模型 — sys_permission、sys_role_permission。"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SysPermission(Base):
    """系统权限表。"""

    __tablename__ = "sys_permission"

    permission_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    permission_type: Mapped[str] = mapped_column(String(30), nullable=False)
    permission_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    permission_name: Mapped[str] = mapped_column(String(100), nullable=False)
    permission_desc: Mapped[str | None] = mapped_column(String(255), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)


class SysRolePermission(Base):
    """角色权限关系表。"""

    __tablename__ = "sys_role_permission"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    permission_code: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
