"""首页总览路由。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.response import success_response
from app.core.security import get_current_user
from app.db.session import get_db
from app.services.dashboard_service import get_dashboard_overview

router = APIRouter(prefix="/api/dashboard", tags=["首页总览"])


@router.get(
    "/overview",
    summary="首页总览聚合数据",
    description="跨模块汇总项目、发版、缺陷、工作项、审计等指标，供首页看板使用。",
    response_model=None,
)
def dashboard_overview(
    month: str | None = Query(default=None, description="统计月份 YYYY-MM，默认当月"),
    db: Session = Depends(get_db),
    _current_user: dict = Depends(get_current_user),
) -> dict:
    """返回首页总览全部聚合指标。"""

    data = get_dashboard_overview(db, month=month)
    return success_response(data=data, message="ok")
