"""模板管理与月报任务业务逻辑层。"""

from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundException
from app.models.report import QmReportTask, QmTemplateBlock, QmTemplateVersion
from app.schemas.report import (
    ReportTaskOut,
    ReportTaskStats,
    TemplateBlockOut,
    TemplateStats,
    TemplateVersionOut,
)


def _load_template_blocks(db: Session, template_id: int):
    return db.execute(
        select(QmTemplateBlock)
        .where(QmTemplateBlock.template_id == template_id)
        .order_by(QmTemplateBlock.display_order.asc(), QmTemplateBlock.block_id.asc())
    ).scalars().all()


def _serialize_template(template: QmTemplateVersion):
    data = TemplateVersionOut.model_validate(template).model_dump()
    blocks = _load_template_blocks(template._sa_instance_state.session, template.template_id)
    data["blocks"] = [TemplateBlockOut.model_validate(block).model_dump() for block in blocks]
    return data


def _serialize_template_with_db(db: Session, template: QmTemplateVersion):
    data = TemplateVersionOut.model_validate(template).model_dump()
    blocks = _load_template_blocks(db, template.template_id)
    data["blocks"] = [TemplateBlockOut.model_validate(block).model_dump() for block in blocks]
    return data


def _serialize_report_task(task: QmReportTask):
    return ReportTaskOut.model_validate(task).model_dump()


def get_template(db: Session, template_id: int):
    template = db.get(QmTemplateVersion, template_id)
    if not template or template.deleted_flag == 1:
        raise NotFoundException("模板不存在")
    return template


def _replace_template_blocks(db: Session, template_id: int, blocks: list[dict]):
    db.execute(delete(QmTemplateBlock).where(QmTemplateBlock.template_id == template_id))
    for item in blocks:
        db.add(QmTemplateBlock(template_id=template_id, **item))


def list_templates(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    publish_status: str | None = None,
    keyword: str | None = None,
):
    stmt = select(QmTemplateVersion).where(QmTemplateVersion.deleted_flag == 0)
    if publish_status:
        stmt = stmt.where(QmTemplateVersion.publish_status == publish_status)
    if keyword:
        stmt = stmt.where(
            (QmTemplateVersion.template_name.contains(keyword))
            | (QmTemplateVersion.template_version.contains(keyword))
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(QmTemplateVersion.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "list": [TemplateVersionOut.model_validate(row).model_dump() for row in rows],
    }


def create_template(db: Session, payload, current_user: dict):
    data = payload.model_dump(exclude={"blocks"})
    if not data.get("owner_name"):
        data["owner_name"] = current_user.get("login_account", "system")
    if data.get("publish_status") == "已发布" and not data.get("published_at"):
        data["published_at"] = datetime.now()

    template = QmTemplateVersion(**data)
    db.add(template)
    db.flush()

    blocks = [item.model_dump() for item in payload.blocks]
    _replace_template_blocks(db, template.template_id, blocks)

    db.commit()
    db.refresh(template)
    return _serialize_template_with_db(db, template)


def update_template(db: Session, template_id: int, payload, current_user: dict):
    template = get_template(db, template_id)
    updates = payload.model_dump(exclude_unset=True, exclude={"blocks"})
    for key, value in updates.items():
        setattr(template, key, value)

    if "owner_name" not in updates and not template.owner_name:
        template.owner_name = current_user.get("login_account", "system")
    if template.publish_status == "已发布" and not template.published_at:
        template.published_at = datetime.now()

    if payload.blocks is not None:
        blocks = [item.model_dump() for item in payload.blocks]
        _replace_template_blocks(db, template_id, blocks)

    db.commit()
    db.refresh(template)
    return _serialize_template_with_db(db, template)


def publish_template(db: Session, template_id: int, payload, current_user: dict):
    template = get_template(db, template_id)
    template.publish_status = "已发布"
    template.published_at = payload.published_at or datetime.now()
    template.owner_name = payload.owner_name or template.owner_name or current_user.get("login_account", "system")
    db.commit()
    db.refresh(template)
    return _serialize_template_with_db(db, template)


def delete_template(db: Session, template_id: int):
    template = get_template(db, template_id)
    template.deleted_flag = 1
    db.execute(delete(QmTemplateBlock).where(QmTemplateBlock.template_id == template_id))
    db.commit()
    return {"message": "删除成功"}


def template_stats(db: Session):
    total = db.query(QmTemplateVersion).filter(QmTemplateVersion.deleted_flag == 0).count()
    published_count = (
        db.query(QmTemplateVersion)
        .filter(QmTemplateVersion.deleted_flag == 0, QmTemplateVersion.publish_status == "已发布")
        .count()
    )
    draft_count = (
        db.query(QmTemplateVersion)
        .filter(QmTemplateVersion.deleted_flag == 0, QmTemplateVersion.publish_status == "草稿")
        .count()
    )
    by_status = db.execute(
        select(QmTemplateVersion.publish_status, func.count())
        .where(QmTemplateVersion.deleted_flag == 0)
        .group_by(QmTemplateVersion.publish_status)
    ).all()
    return TemplateStats(
        total_count=total,
        published_count=published_count,
        draft_count=draft_count,
        by_status=[{"name": r[0], "count": r[1]} for r in by_status],
    )


def get_report_task(db: Session, report_task_id: int):
    task = db.get(QmReportTask, report_task_id)
    if not task or task.deleted_flag == 1:
        raise NotFoundException("月报任务不存在")
    return task


def list_report_tasks(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    report_month: str | None = None,
    task_status: str | None = None,
    keyword: str | None = None,
):
    stmt = select(QmReportTask).where(QmReportTask.deleted_flag == 0)
    if report_month:
        stmt = stmt.where(QmReportTask.report_month == report_month)
    if task_status:
        stmt = stmt.where(QmReportTask.task_status == task_status)
    if keyword:
        stmt = stmt.where(
            (QmReportTask.report_name.contains(keyword))
            | (QmReportTask.template_version.contains(keyword))
        )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(QmReportTask.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "list": [_serialize_report_task(row) for row in rows],
    }


def create_report_task(db: Session, payload, current_user: dict):
    data = payload.model_dump()
    if not data.get("operator_name"):
        data["operator_name"] = current_user.get("login_account", "system")
    task = QmReportTask(**data)
    db.add(task)
    db.commit()
    db.refresh(task)
    return _serialize_report_task(task)


def update_report_task(db: Session, report_task_id: int, payload, current_user: dict):
    task = get_report_task(db, report_task_id)
    updates = payload.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(task, key, value)
    if "operator_name" not in updates and not task.operator_name:
        task.operator_name = current_user.get("login_account", "system")
    db.commit()
    db.refresh(task)
    return _serialize_report_task(task)


def delete_report_task(db: Session, report_task_id: int):
    task = get_report_task(db, report_task_id)
    task.deleted_flag = 1
    db.commit()
    return {"message": "删除成功"}


def report_task_stats(db: Session):
    total = db.query(QmReportTask).filter(QmReportTask.deleted_flag == 0).count()
    by_status = db.execute(
        select(QmReportTask.task_status, func.count())
        .where(QmReportTask.deleted_flag == 0)
        .group_by(QmReportTask.task_status)
    ).all()
    by_month = db.execute(
        select(QmReportTask.report_month, func.count())
        .where(QmReportTask.deleted_flag == 0)
        .group_by(QmReportTask.report_month)
        .order_by(QmReportTask.report_month.asc())
    ).all()
    return ReportTaskStats(
        total_count=total,
        by_status=[{"name": r[0], "count": r[1]} for r in by_status],
        by_month=[{"name": r[0], "count": r[1]} for r in by_month],
    )
