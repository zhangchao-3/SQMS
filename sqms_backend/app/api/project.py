"""项目管理 API 路由。"""

from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user
from app.db.session import get_db
from app.services import project_service

router = APIRouter(prefix="/api/project", tags=["项目管理"])


# ============================== 项 目 ==============================

@router.get("/list")
def api_project_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_status: str | None = Query(None),
    keyword: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """分页查询项目列表。"""

    return project_service.list_projects(
        db,
        page=page,
        page_size=page_size,
        project_status=project_status,
        keyword=keyword,
    )


@router.get("/options")
def api_project_options(
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """获取项目选项列表（下拉/筛选用）。"""

    return project_service.get_project_list_options(db)


@router.get("/sprint/options")
def api_sprint_options(
    group: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """获取迭代名称选项列表。"""

    return project_service.get_sprint_options(db, group=group)


# ============================== 工作项 ==============================

@router.get("/workitem/list")
def api_workitem_list(
    group: str | None = Query(None, description="项目分组: oper/cgbas/star/swas"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_name: str | None = Query(None),
    project_id: int | None = Query(None),
    folder_name: str | None = Query(None),
    item_type: str | None = Query(None),
    item_status: str | None = Query(None),
    sprint_name: str | None = Query(None),
    keyword: str | None = Query(None),
    created_at_start: str | None = Query(None),
    created_at_end: str | None = Query(None),
    overdue_only: bool = Query(False),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """分页查询工作项。"""

    return project_service.list_workitems(
        db,
        group=group,
        page=page,
        page_size=page_size,
        project_name=project_name,
        project_id=project_id,
        folder_name=folder_name,
        item_type=item_type,
        item_status=item_status,
        sprint_name=sprint_name,
        keyword=keyword,
        created_at_start=created_at_start,
        created_at_end=created_at_end,
        overdue_only=overdue_only,
    )


@router.get("/workitem/stats")
def api_workitem_stats(
    group: str | None = Query(None, description="项目分组: oper/cgbas/star/swas"),
    project_name: str | None = Query(None),
    project_id: int | None = Query(None),
    item_type: str | None = Query(None),
    item_status: str | None = Query(None),
    sprint_name: str | None = Query(None),
    created_at_start: str | None = Query(None),
    created_at_end: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """工作项统计概览。"""

    return project_service.workitem_stats(
        db,
        group=group,
        project_name=project_name,
        project_id=project_id,
        item_type=item_type,
        item_status=item_status,
        sprint_name=sprint_name,
        created_at_start=created_at_start,
        created_at_end=created_at_end,
    )


@router.post("/workitem/sync/pingcode")
def api_sync_workitems_from_pingcode(
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """从 PingCode 项目管理模块同步工作项快照。"""
    return project_service.sync_workitems_from_pingcode(db)


@router.get("/workitem/stats/by-project")
def api_workitem_stats_by_project(
    created_at_start: str | None = Query(None),
    created_at_end: str | None = Query(None),
    item_type: str | None = Query(None),
    item_status: str | None = Query(None),
    project_name: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """按项目维度统计工作项总数、临时插入任务数、超期完成数。"""
    return project_service.workitem_stats_by_project(
        db,
        created_at_start=created_at_start,
        created_at_end=created_at_end,
        item_type=item_type,
        item_status=item_status,
        project_name=project_name,
    )
