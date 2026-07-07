"""认证相关 Pydantic Schema。"""

from datetime import datetime

from pydantic import BaseModel, Field


class CaptchaResponse(BaseModel):
    """获取验证码的响应体。"""

    session_id: str = Field(description="关联会话 ID，登录时需回传")
    captcha_svg: str = Field(description="验证码 SVG 字符串（直接内嵌到前端 img src）")


class LoginRequest(BaseModel):
    """登录请求体。"""

    login_account: str = Field(description="登录账号")
    password: str = Field(description="登录密码（明文，后续改为哈希传输）")
    captcha_code: str = Field(description="验证码值")
    session_id: str = Field(description="验证码会话 ID")


class UserInfo(BaseModel):
    """登录成功后返回的用户信息。"""

    user_id: int
    user_name: str
    login_account: str
    role_code: str
    role_name: str
    dept_name: str | None = None
    product_line: str | None = None
    first_login_flag: int = 0


class LoginResponse(BaseModel):
    """登录成功响应体。"""

    access_token: str = Field(description="JWT Bearer Token")
    token_type: str = Field(default="bearer")
    expire_minutes: int = Field(description="Token 有效分钟数")
    user: UserInfo


class TokenPayload(BaseModel):
    """JWT 载荷。"""

    sub: str = Field(description="用户 ID，字符串形式")
    login_account: str
    role_code: str
    exp: datetime


class UserCreateRequest(BaseModel):
    """创建用户请求体。"""

    user_name: str = Field(description="用户姓名")
    login_account: str = Field(description="登录账号")
    password: str = Field(description="登录密码")
    role_code: str = Field(default="MEMBER", description="角色：ADMIN 或 MEMBER")
    dept_name: str | None = Field(default=None, description="部门")
    product_line: str | None = Field(default=None, description="产品线")
    mobile: str | None = Field(default=None, description="手机号")
    email: str | None = Field(default=None, description="邮箱")


class UserListItem(BaseModel):
    """用户列表项。"""

    user_id: int
    user_name: str
    login_account: str
    role_code: str
    role_name: str
    account_status: str
    dept_name: str | None = None
    product_line: str | None = None
    last_login_time: datetime | None = None
    created_at: datetime
