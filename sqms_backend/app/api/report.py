"""模板管理与月报生成 API 路由。"""

from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user
from app.db.session import get_db
from app.schemas.report import (
    ReportTaskCreate,
    ReportTaskUpdate,
    TemplatePublishPayload,
    TemplateVersionCreate,
    TemplateVersionUpdate,
)
from app.services import report_service

router = APIRouter(prefix="/api/report", tags=["模板与月报"])


@router.get("/templates/list")
def api_template_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    publish_status: str | None = Query(None),
    keyword: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service.list_templates(
        db,
        page=page,
        page_size=page_size,
        publish_status=publish_status,
        keyword=keyword,
    )


@router.get("/templates/{template_id}")
def api_template_detail(
    template_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service._serialize_template_with_db(db, report_service.get_template(db, template_id))


@router.post("/templates")
def api_template_create(
    body: TemplateVersionCreate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return report_service.create_template(db, body, current_user)


@router.put("/templates/{template_id}")
def api_template_update(
    template_id: int,
    body: TemplateVersionUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return report_service.update_template(db, template_id, body, current_user)


@router.post("/templates/{template_id}/publish")
def api_template_publish(
    template_id: int,
    body: TemplatePublishPayload,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return report_service.publish_template(db, template_id, body, current_user)


@router.delete("/templates/{template_id}")
def api_template_delete(
    template_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service.delete_template(db, template_id)


@router.get("/templates/stats/overview")
def api_template_stats(
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service.template_stats(db)


@router.get("/tasks/list")
def api_report_task_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    report_month: str | None = Query(None),
    task_status: str | None = Query(None),
    keyword: str | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service.list_report_tasks(
        db,
        page=page,
        page_size=page_size,
        report_month=report_month,
        task_status=task_status,
        keyword=keyword,
    )


@router.get("/tasks/{report_task_id}")
def api_report_task_detail(
    report_task_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service._serialize_report_task(report_service.get_report_task(db, report_task_id))


@router.post("/tasks")
def api_report_task_create(
    body: ReportTaskCreate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return report_service.create_report_task(db, body, current_user)


@router.put("/tasks/{report_task_id}")
def api_report_task_update(
    report_task_id: int,
    body: ReportTaskUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return report_service.update_report_task(db, report_task_id, body, current_user)


@router.delete("/tasks/{report_task_id}")
def api_report_task_delete(
    report_task_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service.delete_report_task(db, report_task_id)


@router.get("/tasks/stats/overview")
def api_report_task_stats(
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    return report_service.report_task_stats(db)
