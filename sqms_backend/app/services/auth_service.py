"""用户认证服务：账号密码登录、登录日志写入。"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.user import SysLoginLog, SysUser


def get_user_by_account(db: Session, login_account: str) -> SysUser | None:
    """根据登录账号查找用户，不返回已删除账号。"""

    return (
        db.query(SysUser)
        .filter(SysUser.login_account == login_account, SysUser.deleted_flag == 0)
        .first()
    )


def verify_password(user: SysUser, raw_password: str) -> bool:
    """比对密码（当前为明文比对，后续接入 bcrypt 时替换此处）。"""

    return user.password_hash == raw_password


def write_login_log(
    db: Session,
    *,
    login_account: str,
    result: str,
    fail_reason: str | None = None,
    user_id: int | None = None,
    login_ip: str | None = None,
    captcha_pass_flag: int | None = None,
) -> None:
    """写一条登录日志，不抛异常，确保不影响主流程。"""

    try:
        log = SysLoginLog(
            user_id=user_id,
            login_account=login_account,
            login_result=result,
            fail_reason=fail_reason,
            login_ip=login_ip,
            captcha_pass_flag=captcha_pass_flag,
        )
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()


def update_last_login(db: Session, user: SysUser, login_ip: str | None) -> None:
    """更新用户最近登录时间与 IP，重置失败计数。"""

    user.last_login_time = datetime.now(tz=timezone.utc)
    user.last_login_ip = login_ip
    user.fail_count = 0
    db.commit()


def increment_fail_count(db: Session, user: SysUser) -> None:
    """连续失败计数 +1，超过5次时将账号锁定10分钟。"""

    from datetime import timedelta

    user.fail_count = (user.fail_count or 0) + 1
    if user.fail_count >= 5:
        user.lock_until = datetime.now(tz=timezone.utc) + timedelta(minutes=10)
    db.commit()
