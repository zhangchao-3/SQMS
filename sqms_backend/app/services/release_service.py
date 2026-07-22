"""发版记录业务逻辑层。"""

import io
import logging
from datetime import date, datetime

import openpyxl
import xlrd
from python_calamine import CalamineWorkbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.release import QmReleaseRecord
from app.schemas.release import ReleaseRecordCreate, ReleaseRecordUpdate, ReleaseStats

logger = logging.getLogger("sqms")

EXPORT_HEADERS = ["业务类型", "项目名称", "版本号", "版本说明", "版本类型", "发版日期", "是否成功", "过程监控"]
IMPORT_HEADERS = ["序号", *EXPORT_HEADERS]
EXPORT_FIELDS = ["business_type", "project_name", "version_no", "version_desc", "version_type", "release_date", "is_success", "process_monitor"]

SUCCESS_VALUES = {"是", "成功"}
FAIL_VALUES = {"否", "失败"}

MAX_LENGTH_RULES = {
    "business_type": 200,
    "project_name": 200,
    "version_no": 200,
    "version_type": 100,
    "is_success": 50,
    "process_monitor": 50,
}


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

    base = _build_release_query(
        db,
        project_name=project_name,
        version_type=version_type,
        release_month=release_month,
        release_date_start=release_date_start,
        release_date_end=release_date_end,
        year=year,
    )
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(
        base.order_by(QmReleaseRecord.release_date.asc(), QmReleaseRecord.release_id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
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

    base = _build_release_query(
        db,
        project_name=project_name,
        version_type=version_type,
        release_month=release_month,
        release_date_start=release_date_start,
        release_date_end=release_date_end,
        year=year,
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    success = db.scalar(
        select(func.count()).select_from(
            base.where(QmReleaseRecord.is_success.in_(tuple(SUCCESS_VALUES))).subquery()
        )
    ) or 0
    fail = db.scalar(
        select(func.count()).select_from(
            base.where(QmReleaseRecord.is_success.in_(tuple(FAIL_VALUES))).subquery()
        )
    ) or 0

    by_project = db.execute(
        select(QmReleaseRecord.project_name, func.count())
        .where(base.whereclause)
        .group_by(QmReleaseRecord.project_name)
    ).all()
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

    base = _build_release_query(
        db,
        project_name=project_name,
        version_type=version_type,
        release_month=release_month,
        release_date_start=release_date_start,
        release_date_end=release_date_end,
        year=year,
    )
    rows = db.execute(base.order_by(QmReleaseRecord.release_date.desc())).scalars().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "发版记录"
    ws.append(EXPORT_HEADERS)

    for row in rows:
        ws.append([getattr(row, field, "") for field in EXPORT_FIELDS])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _is_xls(data: bytes) -> bool:
    """检测文件头判断是否为 .xls (OLE2) 格式。"""

    return data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _detect_excel_signature(file_bytes: bytes) -> str:
    """基于文件头粗略判断上传内容类型，便于排查错误上传。"""

    head = file_bytes[:16]
    if head.startswith(b"PK\x03\x04"):
        return "zip/xlsx-like"
    if _is_xls(file_bytes):
        return "ole2/xls-like"
    if head.lstrip().startswith(b"<!DOCTYPE") or head.lstrip().startswith(b"<html"):
        return "html-like"
    if head.lstrip().startswith(b"{") or head.lstrip().startswith(b"["):
        return "json-like"
    if not file_bytes:
        return "empty"
    return "unknown"


def _normalize_headers(header_row: list) -> list[str]:
    headers = [(str(v).strip() if v is not None else "") for v in header_row]
    while headers and headers[-1] == "":
        headers.pop()
    return headers


def _is_blank_row(row: list) -> bool:
    return all(v is None or (isinstance(v, str) and v.strip() == "") for v in row)


def _load_rows_via_openpyxl(file_bytes: bytes) -> list[list]:
    workbook = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    ws = workbook[workbook.sheetnames[0]]
    return [list(row) for row in ws.iter_rows(values_only=True)]


def _load_rows_via_calamine(file_bytes: bytes) -> list[list]:
    workbook = CalamineWorkbook.from_object(io.BytesIO(file_bytes))
    if not workbook.sheet_names:
        return []
    return [list(row) for row in workbook.get_sheet_by_name(workbook.sheet_names[0]).to_python()]


def _load_rows_via_xlrd(file_bytes: bytes) -> list[list]:
    workbook = xlrd.open_workbook(file_contents=file_bytes)
    sheet = workbook.sheet_by_index(0)
    return [sheet.row_values(row_idx) for row_idx in range(sheet.nrows)]


def _load_excel_rows(file_bytes: bytes) -> list[list]:
    parser_errors: list[str] = []
    signature = _detect_excel_signature(file_bytes)

    for parser_name, parser in (
        ("openpyxl", _load_rows_via_openpyxl),
        ("calamine", _load_rows_via_calamine),
    ):
        try:
            rows = parser(file_bytes)
            logger.info("Excel 解析成功 | parser=%s rows=%s", parser_name, len(rows))
            return rows
        except Exception as exc:  # noqa: BLE001 - 记录三方库异常供排查
            parser_errors.append(f"{parser_name}: {exc}")
            logger.warning("Excel 解析失败 | parser=%s signature=%s err=%s", parser_name, signature, exc)

    if _is_xls(file_bytes):
        try:
            rows = _load_rows_via_xlrd(file_bytes)
            logger.info("Excel 解析成功 | parser=xlrd rows=%s", len(rows))
            return rows
        except Exception as exc:  # noqa: BLE001
            parser_errors.append(f"xlrd: {exc}")
            logger.warning("Excel 解析失败 | parser=xlrd signature=%s err=%s", signature, exc)

    joined = "；".join(parser_errors) or "未识别到有效工作表"
    raise BadRequestException(
        f"无法解析 Excel 文件，请确认上传的是标准 .xlsx/.xls 文件，且扩展名与实际格式一致。详细信息：{joined}"
    )


def _get_import_column_offset(headers: list[str]) -> int:
    if headers == IMPORT_HEADERS:
        return 1
    if headers == EXPORT_HEADERS:
        return 0
    raise BadRequestException(
        "Excel 列头不匹配。请使用标准模板，正确顺序应为："
        + " | ".join(IMPORT_HEADERS)
    )


def _to_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _parse_release_date(value, row_index: int) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)) and value:
        return datetime.fromordinal(datetime(1899, 12, 30).toordinal() + int(value)).date()
    if isinstance(value, str) and value.strip():
        text = value.strip().replace("/", "-")
        try:
            return date.fromisoformat(text)
        except ValueError as exc:
            raise BadRequestException(f"第 {row_index} 行：发版日期格式错误，请填写 YYYY-MM-DD") from exc
    raise BadRequestException(f"第 {row_index} 行：发版日期不能为空")


def _validate_text_length(field_label: str, value: str, max_length: int, row_index: int) -> None:
    if len(value) > max_length:
        raise BadRequestException(f"第 {row_index} 行：{field_label}长度超出限制（最大{max_length}字符）")


def import_releases_from_excel(db: Session, file_bytes: bytes, default_user: str) -> dict:
    """从 Excel 导入发版记录。"""

    logger.info(
        "导入发版记录 | size=%d head16=%s signature=%s",
        len(file_bytes),
        file_bytes[:16].hex(),
        _detect_excel_signature(file_bytes),
    )

    if not file_bytes:
        raise BadRequestException("上传文件为空")

    rows = _load_excel_rows(file_bytes)
    if not rows:
        raise BadRequestException("文件内容为空")

    headers = _normalize_headers(rows[0])
    column_offset = _get_import_column_offset(headers)

    data_rows = [row for row in rows[1:] if not _is_blank_row(row)]
    if not data_rows:
        raise BadRequestException("未检测到可导入的数据行")

    existing_keys = set(
        db.execute(
            select(
                QmReleaseRecord.project_name,
                QmReleaseRecord.version_no,
                QmReleaseRecord.release_date,
            ).where(QmReleaseRecord.deleted_flag == 0)
        ).all()
    )
    file_keys: set[tuple[str, str, date]] = set()

    created = 0
    skipped = 0
    errors: list[str] = []
    pending_records: list[QmReleaseRecord] = []

    for row_index, row in enumerate(rows[1:], start=2):
        if _is_blank_row(row):
            skipped += 1
            continue

        values = list(row) + [None] * 10
        serial_no = values[0] if column_offset == 1 else None
        business_type = _to_text(values[column_offset + 0])
        project_name = _to_text(values[column_offset + 1])
        version_no = _to_text(values[column_offset + 2])
        version_desc = _to_text(values[column_offset + 3])
        version_type = _to_text(values[column_offset + 4])
        release_date_raw = values[column_offset + 5]
        is_success = _to_text(values[column_offset + 6])
        process_monitor = _to_text(values[column_offset + 7])

        try:
            required_fields = {
                "业务类型": business_type,
                "项目名称": project_name,
                "版本号": version_no,
                "版本说明": version_desc,
                "版本类型": version_type,
                "是否成功": is_success,
                "过程监控": process_monitor,
            }
            missing_fields = [label for label, value in required_fields.items() if not value]
            if missing_fields:
                raise BadRequestException(f"第 {row_index} 行：缺少必填字段（{'、'.join(missing_fields)}）")

            release_date = _parse_release_date(release_date_raw, row_index)

            _validate_text_length("业务类型", business_type, MAX_LENGTH_RULES["business_type"], row_index)
            _validate_text_length("项目名称", project_name, MAX_LENGTH_RULES["project_name"], row_index)
            _validate_text_length("版本号", version_no, MAX_LENGTH_RULES["version_no"], row_index)
            _validate_text_length("版本类型", version_type, MAX_LENGTH_RULES["version_type"], row_index)
            _validate_text_length("是否成功", is_success, MAX_LENGTH_RULES["is_success"], row_index)
            _validate_text_length("过程监控", process_monitor, MAX_LENGTH_RULES["process_monitor"], row_index)

            dedup_key = (project_name, version_no, release_date)
            if dedup_key in file_keys:
                raise BadRequestException(
                    f"第 {row_index} 行：与本次导入文件中其他数据重复（{project_name} + {version_no} + {release_date.isoformat()}）"
                )
            if dedup_key in existing_keys:
                raise BadRequestException(
                    f"第 {row_index} 行：与系统现有记录重复（{project_name} + {version_no} + {release_date.isoformat()}）"
                )

            file_keys.add(dedup_key)

            record = QmReleaseRecord(
                serial_no=int(serial_no) if isinstance(serial_no, (int, float)) and serial_no else None,
                business_type=business_type,
                project_name=project_name,
                version_no=version_no,
                version_desc=version_desc,
                version_type=version_type,
                release_date=release_date,
                is_success=is_success,
                process_monitor=process_monitor,
                created_by=default_user,
                updated_by=default_user,
            )
            pending_records.append(record)
            created += 1
        except BadRequestException as exc:
            errors.append(exc.message)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"第 {row_index} 行：{exc}")

    if pending_records:
        try:
            db.add_all(pending_records)
            db.commit()
        except Exception as exc:  # noqa: BLE001
            db.rollback()
            logger.exception("发版记录导入提交失败")
            raise BadRequestException(f"导入失败，数据未入库：{exc}") from exc

    logger.info("Excel 导入完成 | created=%s skipped=%s errors=%s", created, skipped, len(errors))
    return {"created": created, "skipped": skipped, "errors": errors}