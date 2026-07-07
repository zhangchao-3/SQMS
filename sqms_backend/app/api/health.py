"""健康检查接口。"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.response import success_response
from app.db.session import check_database_connection, get_db

router = APIRouter(prefix="/health", tags=["系统健康"])


@router.get("")
def health() -> dict:
    """返回应用基础存活状态。"""

    settings = get_settings()
    return success_response(
        data={
            "status": "ok",
            "app": settings.app_name,
            "env": settings.app_env,
        },
        message="ok",
    )


@router.get("/ready")
def readiness(db: Session = Depends(get_db)) -> dict:
    """返回应用就绪状态，并检查数据库连通性。"""

    _ = db
    check_database_connection()
    settings = get_settings()
    return success_response(
        data={
            "status": "ready",
            "database": "connected",
            "env": settings.app_env,
        },
        message="ready",
    )
