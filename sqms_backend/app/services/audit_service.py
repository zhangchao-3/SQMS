"""审计与闭环业务逻辑层。"""

import io
from datetime import datetime as _dt
from pathlib import Path
from uuid import uuid4

import openpyxl
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.audit import QmAuditAttachment, QmAuditIssue
from app.schemas.audit import AuditAttachmentOut, AuditIssueOut, AuditIssueStats

UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "audit"

EXPORT_HEADERS = ["创建时间", "项目", "发布版本", "整体开发活动阶段", "审计问题描述及进展", "截图", "问题类型", "责任人", "期望整改日期", "问题状态", "实际整改日期", "备注"]
EXPORT_FIELDS = ["created_at", "project_name", "version_or_sprint", "stage_name", "issue_desc", "image_label", "issue_type", "owner_name", "expected_fix_date", "issue_status", "actual_fix_date", "remark"]


def _serialize_attachment(attachment: QmAuditAttachment):
    return AuditAttachmentOut.model_validate(attachment).model_dump()


def _serialize_issue(db: Session, issue: QmAuditIssue, with_attachments: bool = False):
    data = AuditIssueOut.model_validate(issue).model_dump()
    if with_attachments:
        data["attachments"] = list_audit_attachments(db, issue.audit_issue_id)
    return data


def _build_audit_query(
    *,
    project_name: str | None = None,
    issue_status: str | None = None,
    stage_name: str | None = None,
    keyword: str | None = None,
):
    stmt = select(QmAuditIssue).where(QmAuditIssue.deleted_flag == 0)
    if project_name:
        stmt = stmt.where(QmAuditIssue.project_name == project_name)
    if issue_status:
        stmt = stmt.where(QmAuditIssue.issue_status == issue_status)
    if stage_name:
        stmt = stmt.where(QmAuditIssue.stage_name == stage_name)
    if keyword:
        stmt = stmt.where(
            (QmAuditIssue.issue_desc.contains(keyword))
            | (QmAuditIssue.owner_name.contains(keyword))
        )
    return stmt


def list_audit_issues(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    project_name: str | None = None,
    issue_status: str | None = None,
    stage_name: str | None = None,
    keyword: str | None = None,
):
    base = _build_audit_query(
        project_name=project_name,
        issue_status=issue_status,
        stage_name=stage_name,
        keyword=keyword,
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        base.order_by(QmAuditIssue.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    return {"total": total, "page": page, "page_size": page_size, "list": [_serialize_issue(db, row) for row in rows]}


def get_audit_issue(db: Session, audit_issue_id: int):
    issue = db.get(QmAuditIssue, audit_issue_id)
    if not issue or issue.deleted_flag == 1:
        raise NotFoundException("审计问题不存在")
    return issue


def get_audit_issue_detail(db: Session, audit_issue_id: int):
    issue = get_audit_issue(db, audit_issue_id)
    return _serialize_issue(db, issue, with_attachments=True)


def create_audit_issue(db: Session, payload, current_user: dict):
    issue = QmAuditIssue(
        **payload.model_dump(),
        created_by=current_user.get("login_account", "system"),
        updated_by=current_user.get("login_account", "system"),
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return _serialize_issue(db, issue)


def update_audit_issue(db: Session, audit_issue_id: int, payload, current_user: dict):
    issue = get_audit_issue(db, audit_issue_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(issue, key, value)
    issue.updated_by = current_user.get("login_account", "system")
    db.commit()
    db.refresh(issue)
    return _serialize_issue(db, issue)


def delete_audit_issue(db: Session, audit_issue_id: int):
    issue = get_audit_issue(db, audit_issue_id)
    issue.deleted_flag = 1
    db.commit()
    return {"success": True}


def list_audit_attachments(db: Session, audit_issue_id: int):
    rows = db.execute(
        select(QmAuditAttachment)
        .where(QmAuditAttachment.audit_issue_id == audit_issue_id)
        .order_by(QmAuditAttachment.uploaded_at.desc(), QmAuditAttachment.attachment_id.desc())
    ).scalars().all()
    return [_serialize_attachment(row) for row in rows]


def upload_audit_attachment(db: Session, audit_issue_id: int, upload_file):
    get_audit_issue(db, audit_issue_id)
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    suffix = Path(upload_file.filename or "").suffix
    saved_name = f"{audit_issue_id}_{uuid4().hex}{suffix}"
    saved_path = UPLOAD_ROOT / saved_name
    content = upload_file.file.read()
    saved_path.write_bytes(content)

    attachment = QmAuditAttachment(
        audit_issue_id=audit_issue_id,
        file_name=upload_file.filename or saved_name,
        file_path=str(saved_path),
        file_size_kb=max(1, round(len(content) / 1024)) if content else 0,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return _serialize_attachment(attachment)


def delete_audit_attachment(db: Session, audit_issue_id: int, attachment_id: int):
    get_audit_issue(db, audit_issue_id)
    attachment = db.get(QmAuditAttachment, attachment_id)
    if not attachment or attachment.audit_issue_id != audit_issue_id:
        raise NotFoundException("审计附件不存在")
    if attachment.file_path:
        file_path = Path(attachment.file_path)
        if file_path.exists():
            file_path.unlink()
    db.delete(attachment)
    db.commit()
    return {"message": "删除成功"}


def audit_issue_stats(
    db: Session,
    *,
    project_name: str | None = None,
    issue_status: str | None = None,
    stage_name: str | None = None,
):
    base = _build_audit_query(project_name=project_name, issue_status=issue_status, stage_name=stage_name)
    where_clause = base.whereclause
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    by_status = db.execute(
        select(QmAuditIssue.issue_status, func.count()).where(where_clause).group_by(QmAuditIssue.issue_status)
    ).all()
    by_stage = db.execute(
        select(QmAuditIssue.stage_name, func.count()).where(where_clause).group_by(QmAuditIssue.stage_name)
    ).all()
    by_type = db.execute(
        select(QmAuditIssue.issue_type, func.count()).where(where_clause).group_by(QmAuditIssue.issue_type)
    ).all()
    by_owner = db.execute(
        select(QmAuditIssue.owner_name, func.count()).where(where_clause).group_by(QmAuditIssue.owner_name)
    ).all()

    return AuditIssueStats(
        total_count=total,
        by_status=[{"name": r[0], "count": r[1]} for r in by_status],
        by_stage=[{"name": r[0], "count": r[1]} for r in by_stage],
        by_type=[{"name": r[0], "count": r[1]} for r in by_type],
        by_owner=[{"name": r[0], "count": r[1]} for r in by_owner],
    )


def export_audit_issues_to_excel(
    db: Session,
    *,
    project_name: str | None = None,
    issue_status: str | None = None,
    stage_name: str | None = None,
    keyword: str | None = None,
) -> bytes:
    base = _build_audit_query(
        project_name=project_name,
        issue_status=issue_status,
        stage_name=stage_name,
        keyword=keyword,
    )
    rows = db.execute(base.order_by(QmAuditIssue.audit_issue_id.desc())).scalars().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "审计问题记录"
    ws.append(EXPORT_HEADERS)

    for row in rows:
        values = []
        for field in EXPORT_FIELDS:
            v = getattr(row, field, "")
            if isinstance(v, (_dt,)):
                v = v.strftime("%Y-%m-%d %H:%M:%S")
            elif hasattr(v, "strftime"):
                v = v.strftime("%Y-%m-%d")
            values.append(v if v is not None else "")
        ws.append(values)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def _parse_date(val):
    if val is None:
        return None
    if hasattr(val, "date"):
        return val.date()
    if hasattr(val, "strftime"):
        return val
    s = str(val).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return _dt.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _parse_datetime(val):
    if val is None:
        return None
    if hasattr(val, "strftime"):
        return val
    s = str(val).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return _dt.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _import_rows(db: Session, rows_data: list, default_user: str) -> dict:
    created = 0
    skipped = 0
    errors = []
    for idx, row in enumerate(rows_data, start=2):
        if all(v is None for v in row):
            continue
        try:
            raw = list(row)
            padded = (raw + [None] * len(EXPORT_FIELDS))[:len(EXPORT_FIELDS)]
            values = [v.strip() if isinstance(v, str) else v for v in padded]
            created_at, project_name, version_or_sprint, stage_name, issue_desc, image_label, issue_type, owner_name, expected_fix_date, issue_status, actual_fix_date, remark = values
            issue = QmAuditIssue(
                created_at=_parse_datetime(created_at) or _dt.now(),
                project_name=str(project_name) if project_name else None,
                version_or_sprint=str(version_or_sprint) if version_or_sprint else None,
                stage_name=str(stage_name) if stage_name else None,
                issue_desc=str(issue_desc) if issue_desc else None,
                image_label=str(image_label) if image_label else None,
                issue_type=str(issue_type) if issue_type else None,
                owner_name=str(owner_name) if owner_name else None,
                expected_fix_date=_parse_date(expected_fix_date),
                issue_status=str(issue_status) if issue_status else None,
                actual_fix_date=_parse_date(actual_fix_date),
                remark=str(remark) if remark else None,
                created_by=default_user,
                updated_by=default_user,
            )
            db.add(issue)
            created += 1
        except Exception as e:
            skipped += 1
            errors.append(f"第{idx}行: {e}")
    db.commit()
    return {"created": created, "skipped": skipped, "errors": errors}


def _open_worksheet(file_bytes: bytes):
    """尝试多种方式打开 Excel 文件，返回 worksheet 或 None。"""
    
    # WPS 格式特殊处理：先保存到磁盘再读取
    is_wps = file_bytes[:12] == b'%TSD-Header-'
    if is_wps:
        import os, tempfile
        tmp = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        try:
            tmp.write(file_bytes)
            tmp.close()
            with open(tmp.name, 'rb') as f:
                disk_bytes = f.read()
            if disk_bytes[:4] == b'PK\x03\x04':
                file_bytes = disk_bytes
                is_wps = False
        except Exception:
            pass
        finally:
            try:
                os.unlink(tmp.name)
            except:
                pass
    
    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        return wb.active
    except Exception:
        pass
    pk_pos = file_bytes.find(b'PK\x03\x04')
    if pk_pos > 0:
        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_bytes[pk_pos:]), data_only=True)
            return wb.active
        except Exception:
            pass
    # xlrd（旧版 .xls）
    try:
        import xlrd
        xlbook = xlrd.open_workbook(file_contents=file_bytes)
        ws_xl = xlbook.sheet_by_index(0)
        class _XlAdapter:
            def __init__(self, sheet):
                self._sheet = sheet
            def iter_rows(self, min_row=1, values_only=True):
                for r in range(max(0, min_row - 1), self._sheet.nrows):
                    yield tuple(self._sheet.row_values(r))
            @property
            def max_row(self):
                return self._sheet.nrows
            @property
            def max_column(self):
                return self._sheet.ncols
        return _XlAdapter(ws_xl)
    except Exception:
        pass
    # python-calamine（Rust calamine，支持更多格式）
    try:
        from python_calamine import CalamineWorkbook
        cw = CalamineWorkbook.from_filelike(io.BytesIO(file_bytes))
        sheet_name = cw.sheet_names[0] if cw.sheet_names else None
        if sheet_name is None:
            return None
        data = cw.get_sheet_by_name(sheet_name).to_python()
        class _CalamineAdapter:
            def __init__(self, data):
                self._data = data
            def iter_rows(self, min_row=1, values_only=True):
                for row in self._data[max(0, min_row - 1):]:
                    yield tuple(row)
            @property
            def max_row(self):
                return len(self._data)
            @property
            def max_column(self):
                return max((len(r) for r in self._data), default=0)
        return _CalamineAdapter(data)
    except Exception:
        pass
    # HTML 表格（WPS 另存为 HTML）
    try:
        from bs4 import BeautifulSoup
        text = file_bytes.decode("utf-8", errors="ignore")
        soup = BeautifulSoup(text, "lxml")
        table = soup.find("table")
        if table:
            rows = []
            for tr in table.find_all("tr"):
                cells = [td.get_text(strip=True) for td in tr.find_all(["td", "th"])]
                rows.append(cells)
            if len(rows) > 1:
                class _HtmlAdapter:
                    def __init__(self, data):
                        self._data = data
                    def iter_rows(self, min_row=1, values_only=True):
                        for row in self._data[max(0, min_row - 1):]:
                            yield tuple(row)
                    @property
                    def max_row(self):
                        return len(self._data)
                    @property
                    def max_column(self):
                        return max((len(r) for r in self._data), default=0)
                return _HtmlAdapter(rows)
    except Exception:
        pass
    return None


def import_audit_issues_from_excel(db: Session, file_bytes: bytes, default_user: str) -> dict:
    ws = _open_worksheet(file_bytes)
    if ws is None:
        raise BadRequestException("无法解析 Excel 文件，请确认文件格式为 .xlsx 或 .xls")
    rows_data = [list(row) for row in ws.iter_rows(min_row=1, values_only=True)]
    return _import_rows(db, rows_data[1:], default_user)
