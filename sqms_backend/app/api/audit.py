"""审计与闭环 API 路由。"""

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response

from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.audit import AuditIssueCreate, AuditIssueUpdate
from app.services import audit_service

router = APIRouter(prefix="/api/audit", tags=["审计与闭环"])


@router.get("/stats/overview")
def api_audit_issue_stats(
    project_name: str | None = Query(None),
    issue_status: str | None = Query(None),
    stage_name: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return audit_service.audit_issue_stats(
        db,
        project_name=project_name,
        issue_status=issue_status,
        stage_name=stage_name,
    )


@router.get("/list")
def api_audit_issue_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_name: str | None = Query(None),
    issue_status: str | None = Query(None),
    stage_name: str | None = Query(None),
    keyword: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return audit_service.list_audit_issues(
        db,
        page=page,
        page_size=page_size,
        project_name=project_name,
        issue_status=issue_status,
        stage_name=stage_name,
        keyword=keyword,
    )


@router.get("/export")
def api_audit_issue_export(
    project_name: str | None = Query(None),
    issue_status: str | None = Query(None),
    stage_name: str | None = Query(None),
    keyword: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    data = audit_service.export_audit_issues_to_excel(
        db,
        project_name=project_name,
        issue_status=issue_status,
        stage_name=stage_name,
        keyword=keyword,
    )
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=audit_issues.xlsx"},
    )


@router.post("/import")
def api_audit_issue_import(
    file: UploadFile = File(...),
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    content = file.file.read()
    return audit_service.import_audit_issues_from_excel(db, content, current_user.get("login_account", "system"))


@router.get("/{audit_issue_id}")
def api_audit_issue_detail(
    audit_issue_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return audit_service.get_audit_issue_detail(db, audit_issue_id)


@router.post("")
def api_audit_issue_create(
    body: AuditIssueCreate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return audit_service.create_audit_issue(db, body, current_user)


@router.put("/{audit_issue_id}")
def api_audit_issue_update(
    audit_issue_id: int,
    body: AuditIssueUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return audit_service.update_audit_issue(db, audit_issue_id, body, current_user)


@router.delete("/{audit_issue_id}")
def api_audit_issue_delete(
    audit_issue_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return audit_service.delete_audit_issue(db, audit_issue_id)


@router.get("/{audit_issue_id}/attachments")
def api_audit_attachment_list(
    audit_issue_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return audit_service.list_audit_attachments(db, audit_issue_id)


@router.post("/{audit_issue_id}/attachments")
def api_audit_attachment_upload(
    audit_issue_id: int,
    file: UploadFile = File(...),
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return audit_service.upload_audit_attachment(db, audit_issue_id, file)


@router.delete("/{audit_issue_id}/attachments/{attachment_id}")
def api_audit_attachment_delete(
    audit_issue_id: int,
    attachment_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return audit_service.delete_audit_attachment(db, audit_issue_id, attachment_id)
