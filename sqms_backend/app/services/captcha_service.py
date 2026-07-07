"""验证码服务：生成4位数字验证码，持久化到数据库，生成 SVG 图片。"""

import random
import string
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.user import SysCaptchaRecord


def _gen_code(length: int = 4) -> str:
    """生成指定位数的数字验证码。"""

    return "".join(random.choices(string.digits, k=length))


def _render_svg(code: str) -> str:
    """将验证码文本渲染成简单干扰 SVG 图片字符串。"""

    width, height = 120, 44
    # 随机干扰线
    lines = []
    for _ in range(4):
        x1 = random.randint(0, width)
        y1 = random.randint(0, height)
        x2 = random.randint(0, width)
        y2 = random.randint(0, height)
        color = f"rgb({random.randint(100,200)},{random.randint(100,200)},{random.randint(100,200)})"
        lines.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"/>')

    # 随机干扰点
    dots = []
    for _ in range(30):
        cx = random.randint(0, width)
        cy = random.randint(0, height)
        dots.append(f'<circle cx="{cx}" cy="{cy}" r="1.5" fill="#ccc"/>')

    # 每个字符错落排布
    chars = []
    x_start = 14
    for i, ch in enumerate(code):
        x = x_start + i * 24
        y = random.randint(28, 36)
        rotate = random.randint(-15, 15)
        color = f"rgb({random.randint(30,120)},{random.randint(30,120)},{random.randint(30,120)})"
        chars.append(
            f'<text x="{x}" y="{y}" font-size="26" font-family="Arial" font-weight="bold" '
            f'fill="{color}" transform="rotate({rotate},{x},{y})">{ch}</text>'
        )

    svg_inner = "\n".join(lines + dots + chars)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'style="background:#f5f5f5;border-radius:4px;">'
        f"{svg_inner}</svg>"
    )


def create_captcha(db: Session, expire_minutes: int = 5) -> tuple[str, str]:
    """生成验证码、写库，返回 (session_id, svg_string)。"""

    session_id = str(uuid.uuid4())
    code = _gen_code()
    expire_time = datetime.now(tz=timezone.utc) + timedelta(minutes=expire_minutes)

    record = SysCaptchaRecord(
        captcha_code=code,
        session_id=session_id,
        expire_time=expire_time,
        used_flag=0,
    )
    db.add(record)
    db.commit()

    svg = _render_svg(code)
    return session_id, svg


def verify_captcha(db: Session, session_id: str, code: str) -> bool:
    """校验验证码：正确则标记为已使用，返回 True；否则返回 False。"""

    now = datetime.now(tz=timezone.utc)

    # 先做 SELECT 验证验证码内容
    record = (
        db.query(SysCaptchaRecord)
        .filter(
            SysCaptchaRecord.session_id == session_id,
            SysCaptchaRecord.used_flag == 0,
            SysCaptchaRecord.expire_time > now,
        )
        .first()
    )
    if not record:
        return False
    if record.captcha_code != code:
        return False

    # 使用原子 UPDATE 防止并发重复使用
    from sqlalchemy import update
    stmt = (
        update(SysCaptchaRecord)
        .where(
            SysCaptchaRecord.session_id == session_id,
            SysCaptchaRecord.used_flag == 0,
        )
        .values(used_flag=1)
    )
    result = db.execute(stmt)
    db.commit()
    return result.rowcount == 1
