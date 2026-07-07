"""系统基础 ORM 模型：用户、角色、登录日志、验证码记录。"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SysRole(Base):
    """系统角色表。"""

    __tablename__ = "sys_role"

    role_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    role_code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    role_name: Mapped[str] = mapped_column(String(50), nullable=False)
    role_desc: Mapped[str | None] = mapped_column(String(255), default=None)
    enabled_flag: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )


class SysUser(Base):
    """系统用户表。"""

    __tablename__ = "sys_user"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_name: Mapped[str] = mapped_column(String(50), nullable=False)
    login_account: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_code: Mapped[str] = mapped_column(String(50), nullable=False)
    role_name: Mapped[str] = mapped_column(String(50), nullable=False)
    account_status: Mapped[str] = mapped_column(String(20), default="ENABLED", nullable=False)
    mobile: Mapped[str | None] = mapped_column(String(20), default=None)
    email: Mapped[str | None] = mapped_column(String(100), default=None)
    dept_name: Mapped[str | None] = mapped_column(String(100), default=None)
    product_line: Mapped[str | None] = mapped_column(String(100), default=None)
    last_login_time: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    last_login_ip: Mapped[str | None] = mapped_column(String(50), default=None)
    fail_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lock_until: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    first_login_flag: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    remark: Mapped[str | None] = mapped_column(String(500), default=None)
    created_by: Mapped[str] = mapped_column(String(50), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(50), default="system")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class SysLoginLog(Base):
    """登录日志表。"""

    __tablename__ = "sys_login_log"

    log_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, default=None)
    login_account: Mapped[str] = mapped_column(String(50), nullable=False)
    login_result: Mapped[str] = mapped_column(String(20), nullable=False)
    fail_reason: Mapped[str | None] = mapped_column(String(255), default=None)
    login_ip: Mapped[str | None] = mapped_column(String(50), default=None)
    client_info: Mapped[str | None] = mapped_column(String(255), default=None)
    login_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    captcha_pass_flag: Mapped[int | None] = mapped_column(Integer, default=None)
    remark: Mapped[str | None] = mapped_column(String(255), default=None)


class SysCaptchaRecord(Base):
    """验证码记录表。"""

    __tablename__ = "sys_captcha_record"

    captcha_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    captcha_code: Mapped[str] = mapped_column(String(10), nullable=False)
    session_id: Mapped[str] = mapped_column(String(100), nullable=False)
    expire_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    used_flag: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
