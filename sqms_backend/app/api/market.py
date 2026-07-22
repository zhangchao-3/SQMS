"""市场问题 API 路由。"""

import io
from datetime import date

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.market import MarketOfflineIssueCreate, MarketOfflineIssueUpdate
from app.services import market_service

router = APIRouter(prefix="/api/market", tags=["市场问题"])


@router.get("/online/list")
def api_online_issue_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_name: str | None = Query(None),
    product_name: str | None = Query(None),
    severity: str | None = Query(None),
    issue_type: str | None = Query(None),
    issue_category: str | None = Query(None),
    issue_status: str | None = Query(None),
    keyword: str | None = Query(None),
    created_at_start: str | None = Query(None),
    created_at_end: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.list_online_issues(
        db,
        page=page,
        page_size=page_size,
        project_name=project_name,
        product_name=product_name,
        severity=severity,
        issue_type=issue_type,
        issue_category=issue_category,
        issue_status=issue_status,
        keyword=keyword,
        created_at_start=created_at_start,
        created_at_end=created_at_end,
    )


@router.get("/online/stats/overview")
def api_online_issue_stats(
    project_name: str | None = Query(None),
    product_name: str | None = Query(None),
    severity: str | None = Query(None),
    issue_type: str | None = Query(None),
    issue_category: str | None = Query(None),
    issue_status: str | None = Query(None),
    created_at_start: str | None = Query(None),
    created_at_end: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.online_issue_stats(
        db, project_name=project_name, product_name=product_name, severity=severity, issue_type=issue_type,
        issue_category=issue_category, issue_status=issue_status,
        created_at_start=created_at_start, created_at_end=created_at_end,
    )


@router.post("/online/sync/pingcode")
def api_sync_online_issues_from_pingcode(
    project_id: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.sync_online_issues_from_pingcode(db, project_id=project_id)


@router.get("/offline/list")
def api_offline_issue_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    product_name: str | None = Query(None),
    project_name: str | None = Query(None),
    domain_name: str | None = Query(None),
    progress_status: str | None = Query(None),
    keyword: str | None = Query(None),
    feedback_date_start: str | None = Query(None),
    feedback_date_end: str | None = Query(None),
    date_op: str | None = Query(None),       # gt/lt/gte/lte/between
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.list_offline_issues(
        db,
        page=page,
        page_size=page_size,
        product_name=product_name,
        project_name=project_name,
        domain_name=domain_name,
        progress_status=progress_status,
        keyword=keyword,
        feedback_date_start=feedback_date_start,
        feedback_date_end=feedback_date_end,
        date_op=date_op,
    )


@router.get("/offline/export")
def api_offline_export(
    product_name: str | None = Query(None),
    project_name: str | None = Query(None),
    domain_name: str | None = Query(None),
    progress_status: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """导出线下反馈问题到 Excel。"""
    excel_bytes = market_service.export_offline_issues_to_excel(
        db,
        product_name=product_name,
        project_name=project_name,
        domain_name=domain_name,
        progress_status=progress_status,
    )
    return StreamingResponse(
        io.BytesIO(excel_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=offline_issues_{date.today().isoformat()}.xlsx"},
    )


@router.post("/offline/import")
def api_offline_import(
    file: UploadFile = File(...),
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """导入 Excel/CSV 线下反馈问题。"""
    content = file.file.read()
    default_user = current_user.get("login_account", "system")
    return market_service.import_offline_issues_from_excel(db, content, default_user=default_user)


@router.get("/offline/stats/overview")
def api_offline_issue_stats(
    product_name: str | None = Query(None),
    project_name: str | None = Query(None),
    domain_name: str | None = Query(None),
    progress_status: str | None = Query(None),
    feedback_date_start: str | None = Query(None),
    feedback_date_end: str | None = Query(None),
    date_op: str | None = Query(None),       # gt/lt/gte/lte/between
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.offline_issue_stats(
        db,
        product_name=product_name,
        project_name=project_name,
        domain_name=domain_name,
        progress_status=progress_status,
        feedback_date_start=feedback_date_start,
        feedback_date_end=feedback_date_end,
        date_op=date_op,
    )


@router.get("/offline/{offline_issue_id}")
def api_offline_issue_detail(
    offline_issue_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.get_offline_issue_detail(db, offline_issue_id)


@router.post("/offline")
def api_offline_issue_create(
    body: MarketOfflineIssueCreate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return market_service.create_offline_issue(db, body, current_user)


@router.put("/offline/{offline_issue_id}")
def api_offline_issue_update(
    offline_issue_id: int,
    body: MarketOfflineIssueUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return market_service.update_offline_issue(db, offline_issue_id, body, current_user)


@router.delete("/offline/{offline_issue_id}")
def api_offline_issue_delete(
    offline_issue_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.delete_offline_issue(db, offline_issue_id)


@router.delete("/offline/batch/all")
def api_offline_issue_delete_all(
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """软删除全部线下反馈问题数据。"""
    return market_service.delete_all_offline_issues(db)


@router.get("/offline/{offline_issue_id}/attachments")
def api_offline_attachment_list(
    offline_issue_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.list_offline_attachments(db, offline_issue_id)


@router.post("/offline/{offline_issue_id}/attachments")
def api_offline_attachment_upload(
    offline_issue_id: int,
    file: UploadFile = File(...),
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return market_service.upload_offline_attachment(db, offline_issue_id, file, current_user)


@router.delete("/offline/{offline_issue_id}/attachments/{attachment_id}")
def api_offline_attachment_delete(
    offline_issue_id: int,
    attachment_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return market_service.delete_offline_attachment(db, offline_issue_id, attachment_id)
