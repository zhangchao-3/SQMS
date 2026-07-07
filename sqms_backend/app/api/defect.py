# -*- coding: utf-8 -*-
"""Defect API routes — 支持按 group 查询 4 张表。"""

from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.defect_groups import ALL_GROUP_KEYS
from app.services import defect_service

router = APIRouter(prefix="/api/defect", tags=["Defect"])


@router.get("/list")
def api_defect_list(
    group: str | None = Query(None, description="项目分组: oper/cgbas/star/swas，不传则合并查询"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_name: str | None = Query(None),
    severity: str | None = Query(None),
    defect_status: str | None = Query(None),
    keyword: str | None = Query(None),
    created_start: str | None = Query(None, description="创建时间开始 yyyy-mm-dd"),
    created_end: str | None = Query(None, description="创建时间结束 yyyy-mm-dd"),
    closed_start: str | None = Query(None, description="缺陷关闭时间开始 yyyy-mm-dd"),
    closed_end: str | None = Query(None, description="缺陷关闭时间结束 yyyy-mm-dd"),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """List defects with pagination."""
    return defect_service.list_defects(
        db,
        group=group,
        page=page,
        page_size=page_size,
        project_name=project_name,
        severity=severity,
        defect_status=defect_status,
        keyword=keyword,
        created_start=created_start,
        created_end=created_end,
        closed_start=closed_start,
        closed_end=closed_end,
    )


@router.get("/stats/overview")
def api_defect_stats(
    group: str | None = Query(None, description="项目分组: oper/cgbas/star/swas，不传则合并统计"),
    project_name: str | None = Query(None),
    severity: str | None = Query(None),
    defect_status: str | None = Query(None),
    created_start: str | None = Query(None, description="创建时间开始 yyyy-mm-dd"),
    created_end: str | None = Query(None, description="创建时间结束 yyyy-mm-dd"),
    closed_start: str | None = Query(None, description="缺陷关闭时间开始 yyyy-mm-dd"),
    closed_end: str | None = Query(None, description="缺陷关闭时间结束 yyyy-mm-dd"),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """Defect statistics overview."""
    return defect_service.defect_stats(
        db,
        group=group,
        project_name=project_name,
        severity=severity,
        defect_status=defect_status,
        created_start=created_start,
        created_end=created_end,
        closed_start=closed_start,
        closed_end=closed_end,
    )


@router.get("/groups")
def api_defect_groups(
    _current_user: dict = Depends(get_current_user),
):
    """返回所有缺陷分组信息。"""
    from app.models.defect_groups import DEFECT_GROUP_MAP
    return [
        {"key": k, "name": v[0], "projects": v[2]}
        for k, v in DEFECT_GROUP_MAP.items()
    ]


@router.get("/stats/by-group")
def api_defect_stats_by_group(
    project_name: str | None = Query(None),
    severity: str | None = Query(None),
    defect_status: str | None = Query(None),
    created_start: str | None = Query(None),
    created_end: str | None = Query(None),
    closed_start: str | None = Query(None),
    closed_end: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """按 4 个项目分组分别统计缺陷数量与等级分布。"""
    from app.models.defect_groups import DEFECT_GROUP_MAP

    GROUP_DISPLAY = {
        "oper": "运营平台",
        "cgbas": "CGBAS商业版",
        "star": "SWAS星基项目",
        "swas": "SWAS自运营维护项目",
    }

    results = []
    for key in ALL_GROUP_KEYS:
        s = defect_service.defect_stats(
            db,
            group=key,
            project_name=project_name,
            severity=severity,
            defect_status=defect_status,
            created_start=created_start,
            created_end=created_end,
            closed_start=closed_start,
            closed_end=closed_end,
        )
        severity_map = {item["name"]: item["count"] for item in s.by_severity}
        results.append({
            "group": GROUP_DISPLAY.get(key, key),
            "total": s.total_count,
            "severe": severity_map.get("致命", 0) + severity_map.get("严重", 0),
            "normal": severity_map.get("一般", 0),
            "minor": severity_map.get("轻微", 0),
        })

    return results


@router.post("/sync/pingcode")
def api_sync_defects_from_pingcode(
    project_id: str | None = Query(None, description="PingCode project ID"),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """Sync defects from PingCode to local database."""
    return defect_service.sync_defects_from_pingcode(db, project_id=project_id)
