"""发版记录业务逻辑层。"""

import io
import logging
from datetime import date, datetime

import openpyxl
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.release import QmReleaseRecord
from app.schemas.release import ReleaseRecordCreate, ReleaseRecordUpdate, ReleaseStats

logger = logging.getLogger("sqms")

EXPORT_HEADERS = ["业务类型", "项目名称", "版本号", "版本说明", "版本类型", "发版日期", "是否成功", "过程监控"]
EXPORT_FIELDS = ["business_type", "project_name", "version_no", "version_desc", "version_type", "release_date", "is_success", "process_monitor"]


def _build_release_query(
    db: Session,
    *,
    project_name: str | None = None,
    version_type: str | None = None,
    release_month: str | None = None,
    release_date_start: str | None = None,
    release_date_end: str | None = None,
    year: int | None = None,
):
    """构造发版记录查询，应用可选筛选条件。"""

    stmt = select(QmReleaseRecord).where(QmReleaseRecord.deleted_flag == 0)
    if project_name:
        stmt = stmt.where(QmReleaseRecord.project_name.like(f"%{project_name}%"))
    if version_type:
        stmt = stmt.where(QmReleaseRecord.version_type.like(f"%{version_type}%"))
    if release_month:
        try:
            date.fromisoformat(release_month + "-01")
            stmt = stmt.where(
                func.date_format(QmReleaseRecord.release_date, "%Y-%m") == release_month
            )
        except ValueError:
            raise BadRequestException("release_month 格式应为 YYYY-MM")
    if release_date_start:
        try:
            stmt = stmt.where(QmReleaseRecord.release_date >= date.fromisoformat(release_date_start))
        except ValueError:
            pass
    if release_date_end:
        try:
            stmt = stmt.where(QmReleaseRecord.release_date <= date.fromisoformat(release_date_end))
        except ValueError:
            pass
    if year:
        stmt = stmt.where(func.year(QmReleaseRecord.release_date) == year)
    return stmt


def list_releases(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    project_name: str | None = None,
    version_type: str | None = None,
    release_month: str | None = None,
    release_date_start: str | None = None,
    release_date_end: str | None = None,
    year: int | None = None,
) -> dict:
    """分页查询发版记录。"""

    base = _build_release_query(db, project_name=project_name, version_type=version_type, release_month=release_month, release_date_start=release_date_start, release_date_end=release_date_end, year=year)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(base.order_by(QmReleaseRecord.release_date.asc(), QmReleaseRecord.release_id.asc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "list": rows,
    }


def get_release(db: Session, release_id: int) -> QmReleaseRecord:
    """获取单条发版记录。"""

    row = db.scalar(
        select(QmReleaseRecord).where(
            QmReleaseRecord.release_id == release_id,
            QmReleaseRecord.deleted_flag == 0,
        )
    )
    if not row:
        raise NotFoundException("发版记录不存在")
    return row


def create_release(db: Session, payload: ReleaseRecordCreate, created_by: str = "system") -> QmReleaseRecord:
    """新增发版记录。"""

    record = QmReleaseRecord(**payload.model_dump(), created_by=created_by, updated_by=created_by)
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
        logger.info("新增发版记录 | release_id=%s | project=%s", record.release_id, record.project_name)
    except Exception:
        db.rollback()
        raise
    return record


def update_release(db: Session, release_id: int, payload: ReleaseRecordUpdate, updated_by: str = "system") -> QmReleaseRecord:
    """编辑发版记录。"""

    record = get_release(db, release_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    record.updated_by = updated_by
    try:
        db.commit()
        db.refresh(record)
        logger.info("编辑发版记录 | release_id=%s", release_id)
    except Exception:
        db.rollback()
        raise
    return record


def delete_release(db: Session, release_id: int) -> None:
    """软删除发版记录。"""

    record = get_release(db, release_id)
    record.deleted_flag = 1
    try:
        db.commit()
        logger.info("删除发版记录 | release_id=%s", release_id)
    except Exception:
        db.rollback()
        raise


def release_stats(
    db: Session,
    *,
    project_name: str | None = None,
    version_type: str | None = None,
    release_month: str | None = None,
    release_date_start: str | None = None,
    release_date_end: str | None = None,
    year: int | None = None,
) -> ReleaseStats:
    """发版统计概览。"""

    base = _build_release_query(db, project_name=project_name, version_type=version_type, release_month=release_month, release_date_start=release_date_start, release_date_end=release_date_end, year=year)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    success = db.scalar(
        select(func.count()).select_from(base.where(QmReleaseRecord.is_success == "是").subquery())
    ) or 0
    fail = db.scalar(
        select(func.count()).select_from(base.where(QmReleaseRecord.is_success == "否").subquery())
    ) or 0

    # 按项目统计
    by_project = db.execute(
        select(QmReleaseRecord.project_name, func.count())
        .where(base.whereclause)
        .group_by(QmReleaseRecord.project_name)
    ).all()
    # 按月统计
    by_month = db.execute(
        select(func.date_format(QmReleaseRecord.release_date, "%Y-%m").label("month"), func.count())
        .where(base.whereclause)
        .group_by("month")
        .order_by("month")
    ).all()

    return ReleaseStats(
        total_count=total,
        success_count=success,
        fail_count=fail,
        by_project=[{"name": r[0], "count": r[1]} for r in by_project],
        by_month=[{"month": r[0], "count": r[1]} for r in by_month],
    )


def export_releases_to_excel(
    db: Session,
    *,
    project_name: str | None = None,
    version_type: str | None = None,
    release_month: str | None = None,
    release_date_start: str | None = None,
    release_date_end: str | None = None,
    year: int | None = None,
) -> bytes:
    """导出发版记录到 Excel。"""
    base = _build_release_query(db, project_name=project_name, version_type=version_type, release_month=release_month, release_date_start=release_date_start, release_date_end=release_date_end, year=year)
    rows = db.execute(base.order_by(QmReleaseRecord.release_date.desc())).scalars().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "发版记录"
    ws.append(EXPORT_HEADERS)

    for row in rows:
        ws.append([
            getattr(row, field, "")
            for field in EXPORT_FIELDS
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def import_releases_from_excel(db: Session, file_bytes: bytes, default_user: str) -> dict:
    """从 Excel 导入发版记录。"""
    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    except Exception as e:
        raise BadRequestException(f"无法解析 Excel 文件: {e}")

    ws = wb.active
    if ws is None:
        raise BadRequestException("Excel 文件没有有效工作表")

    # 校验列头（去除尾部空值）
    header_row = [cell.value for cell in ws[1]] if ws.max_row >= 1 else []
    normalized_headers = [(h.strip() if h else "") for h in header_row]
    while normalized_headers and normalized_headers[-1] == "":
        normalized_headers.pop()
    if normalized_headers != EXPORT_HEADERS:
        raise BadRequestException(
            f"Excel 列头不匹配。期望顺序: {' | '.join(EXPORT_HEADERS)}，实际: {' | '.join(normalized_headers) or '空'}"
        )

    rows_iter = ws.iter_rows(min_row=2, values_only=True)
    created = 0
    skipped = 0
    errors = []

    for idx, row in enumerate(rows_iter, start=2):
        if all(v is None for v in row):
            skipped += 1
            continue

        try:
            business_type, project_name, version_no, version_desc, version_type_str, release_date_val, is_success, process_monitor = [
                (v.strip() if isinstance(v, str) else v) for v in (list(row) + [None] * 8)[:8]
            ]

            if not all([business_type, project_name, version_no, version_type_str, is_success]):
                errors.append(f"第 {idx} 行：缺少必填字段")
                continue

            if isinstance(release_date_val, datetime):
                release_date = release_date_val.date()
            elif isinstance(release_date_val, date):
                release_date = release_date_val
            elif isinstance(release_date_val, str):
                try:
                    release_date = date.fromisoformat(release_date_val.strip())
                except ValueError:
                    errors.append(f"第 {idx} 行：发版日期格式无效")
                    continue
            else:
                errors.append(f"第 {idx} 行：发版日期无效")
                continue

            record = QmReleaseRecord(
                business_type=str(business_type),
                project_name=str(project_name),
                version_no=str(version_no),
                version_desc=str(version_desc or ""),
                version_type=str(version_type_str),
                release_date=release_date,
                is_success=str(is_success),
                process_monitor=str(process_monitor or ""),
                created_by=default_user,
                updated_by=default_user,
            )
            db.add(record)
            created += 1
        except Exception as e:
            errors.append(f"第 {idx} 行：{e}")

    if created > 0:
        try:
            db.commit()
        except Exception as e:
            db.rollback()
            errors.append(f"提交失败，所有 {created} 条已回滚：{e}")
            created = 0

    logger.info("Excel 导入完成 | created=%s skipped=%s errors=%s", created, skipped, len(errors))
    return {"created": created, "skipped": skipped, "errors": errors}
