"""认证路由：获取验证码、账号密码登录、用户管理。"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.response import success_response
from app.core.security import create_access_token, get_current_user, require_admin
from app.db.session import get_db
from app.models.user import SysUser
from app.schemas.auth import CaptchaResponse, LoginRequest, LoginResponse, UserInfo, UserCreateRequest, UserListItem
from app.services.auth_service import (
    get_user_by_account,
    hash_password,
    increment_fail_count,
    update_last_login,
    verify_password,
    write_login_log,
)
from app.services.captcha_service import create_captcha, verify_captcha
from datetime import datetime, timezone

from app.core.config import get_settings

router = APIRouter(prefix="/api/auth", tags=["认证"])
settings = get_settings()


@router.get(
    "/captcha",
    summary="获取验证码",
    description="返回 session_id 与 SVG 格式验证码图片，前端需在登录时回传 session_id。",
    response_model=None,
)
def get_captcha(db: Session = Depends(get_db)) -> dict:
    """生成验证码并持久化到数据库，返回 session_id + captcha_svg。"""

    session_id, svg = create_captcha(db)
    return success_response(
        data=CaptchaResponse(session_id=session_id, captcha_svg=svg).model_dump(),
        message="验证码获取成功",
    )


@router.post(
    "/login",
    summary="账号密码登录",
    description="核验验证码 + 账号密码，成功返回 JWT access token 及用户基本信息。",
    response_model=None,
)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)) -> dict:
    """登录接口主流程：验证码校验 → 账号查询 → 密码比对 → 签发 token → 写日志。"""

    client_ip: str | None = request.client.host if request.client else None

    # 1. 校验验证码
    captcha_ok = verify_captcha(db, session_id=body.session_id, code=body.captcha_code)
    if not captcha_ok:
        write_login_log(
            db,
            login_account=body.login_account,
            result="FAIL",
            fail_reason="验证码错误或已过期",
            login_ip=client_ip,
            captcha_pass_flag=0,
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="验证码错误或已过期，请刷新后重试")

    # 2. 查找账号
    user = get_user_by_account(db, body.login_account)
    if not user:
        write_login_log(
            db,
            login_account=body.login_account,
            result="FAIL",
            fail_reason="账号不存在",
            login_ip=client_ip,
            captcha_pass_flag=1,
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")

    # 3. 账号状态检查
    if user.account_status == "DISABLED":
        write_login_log(db, login_account=body.login_account, result="FAIL",
                        fail_reason="账号已停用", user_id=user.user_id, login_ip=client_ip, captcha_pass_flag=1)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已停用，请联系管理员")

    if user.lock_until and user.lock_until.replace(tzinfo=timezone.utc) > datetime.now(tz=timezone.utc):
        write_login_log(db, login_account=body.login_account, result="FAIL",
                        fail_reason="账号临时锁定", user_id=user.user_id, login_ip=client_ip, captcha_pass_flag=1)
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被临时锁定，请稍后再试")

    # 4. 校验密码
    if not verify_password(user, body.password, db):
        increment_fail_count(db, user)
        write_login_log(db, login_account=body.login_account, result="FAIL",
                        fail_reason="密码错误", user_id=user.user_id, login_ip=client_ip, captcha_pass_flag=1)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="账号或密码错误")

    # 5. 签发 token
    token = create_access_token(
        user_id=user.user_id,
        login_account=user.login_account,
        role_code=user.role_code,
    )

    # 6. 更新登录状态 + 写日志
    update_last_login(db, user, login_ip=client_ip)
    write_login_log(db, login_account=body.login_account, result="SUCCESS",
                    user_id=user.user_id, login_ip=client_ip, captcha_pass_flag=1)

    return success_response(
        data=LoginResponse(
            access_token=token,
            token_type="bearer",
            expire_minutes=settings.jwt_expire_minutes,
            user=UserInfo(
                user_id=user.user_id,
                user_name=user.user_name,
                login_account=user.login_account,
                role_code=user.role_code,
                role_name=user.role_name,
                dept_name=user.dept_name,
                product_line=user.product_line,
                first_login_flag=user.first_login_flag,
            ),
        ).model_dump(),
        message="登录成功",
    )


@router.get(
    "/me",
    summary="获取当前用户信息",
    description="需要携带有效 Bearer Token，返回当前登录用户基本信息。",
    response_model=None,
)
def me(current_user: dict = Depends(get_current_user)) -> dict:
    """受保护接口示例：返回 Token 中的用户信息。"""

    return success_response(data=current_user, message="ok")


@router.get(
    "/admin-only",
    summary="管理员专属接口测试",
    description="仅管理员（role_code=ADMIN）可访问，普通成员会收到 403。",
    response_model=None,
)
def admin_only(current_user: dict = Depends(require_admin)) -> dict:
    """测试管理员权限限制。"""

    return success_response(data={"role": current_user.get("role_code")}, message="管理员权限验证通过")


@router.post(
    "/users",
    summary="创建用户",
    description="管理员创建新用户账号。",
    response_model=None,
)
def create_user(body: UserCreateRequest, db: Session = Depends(get_db), current_user: dict = Depends(require_admin)) -> dict:
    """创建新用户。"""

    existing = get_user_by_account(db, body.login_account)
    if existing:
        raise HTTPException(status_code=400, detail="登录账号已存在")

    role_name = "管理员" if body.role_code == "ADMIN" else "普通成员"

    user = SysUser(
        user_name=body.user_name,
        login_account=body.login_account,
        password_hash=hash_password(body.password),
        role_code=body.role_code,
        role_name=role_name,
        dept_name=body.dept_name,
        product_line=body.product_line,
        mobile=body.mobile,
        email=body.email,
        created_by=current_user.get("login_account", "system"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return success_response(
        data={"user_id": user.user_id, "login_account": user.login_account},
        message="用户创建成功",
    )


@router.get(
    "/users",
    summary="用户列表",
    description="管理员查看所有用户。",
    response_model=None,
)
def list_users(db: Session = Depends(get_db), current_user: dict = Depends(require_admin)) -> dict:
    """获取用户列表。"""

    users = db.query(SysUser).filter(SysUser.deleted_flag == 0).order_by(SysUser.created_at.desc()).all()
    items = [
        UserListItem(
            user_id=u.user_id,
            user_name=u.user_name,
            login_account=u.login_account,
            role_code=u.role_code,
            role_name=u.role_name,
            account_status=u.account_status,
            dept_name=u.dept_name,
            product_line=u.product_line,
            last_login_time=u.last_login_time,
            created_at=u.created_at,
        ).model_dump()
        for u in users
    ]
    return success_response(data=items, message="ok")


@router.put(
    "/users/{user_id}/status",
    summary="启用/停用用户",
    description="管理员启用或停用用户账号。",
    response_model=None,
)
def toggle_user_status(user_id: int, body: dict, db: Session = Depends(get_db), current_user: dict = Depends(require_admin)) -> dict:
    """切换用户状态。"""

    user = db.query(SysUser).filter(SysUser.user_id == user_id, SysUser.deleted_flag == 0).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    user.account_status = body.get("account_status", "ENABLED")
    db.commit()
    return success_response(message="状态更新成功")


@router.put(
    "/users/{user_id}/password",
    summary="重置密码",
    description="管理员重置用户密码。",
    response_model=None,
)
def reset_password(user_id: int, body: dict, db: Session = Depends(get_db), current_user: dict = Depends(require_admin)) -> dict:
    """重置用户密码。"""

    user = db.query(SysUser).filter(SysUser.user_id == user_id, SysUser.deleted_flag == 0).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    user.password_hash = hash_password(body.get("password", "123456"))
    db.commit()
    return success_response(message="密码重置成功")
