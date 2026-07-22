"""市场问题业务逻辑层。"""

import io
import logging
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

import openpyxl
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.market import QmMarketOfflineAttachment, QmMarketOfflineIssue, QmMarketOnlineIssue
from app.schemas.market import (
    MarketOfflineAttachmentOut,
    MarketOfflineIssueOut,
    MarketOfflineIssueStats,
    MarketOnlineIssueOut,
    MarketOnlineIssueStats,
)

logger = logging.getLogger("sqms")
UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "market-offline"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip", ".rar"}

EXPORT_HEADERS = ["设备SN", "控制器SN", "日期", "反馈人", "区域", "产品", "所属项目", "问题描述", "问题根因", "问题领域", "状态", "详细进展", "备注"]
EXPORT_FIELDS = ["device_sn", "controller_sn", "feedback_date", "reporter_name", "region_name", "product_name", "project_name", "issue_desc", "root_cause", "domain_name", "progress_status", "progress_detail", "remark"]


def _open_worksheet(file_bytes: bytes):
    """尝试多种方式打开 Excel/CSV 文件，返回 worksheet 或 None。"""
    logger = logging.getLogger("sqms")
    logger.info("开始解析文件，大小: %d bytes, 前32字节hex: %s", len(file_bytes), file_bytes[:32].hex() if len(file_bytes) >= 32 else file_bytes.hex())
    
    # 0) 去除可能的 BOM 头
    clean_bytes = file_bytes
    if clean_bytes[:3] == b'\xef\xbb\xbf':
        clean_bytes = clean_bytes[3:]
        logger.info("检测到 UTF-8 BOM，已去除")
    elif clean_bytes[:2] in (b'\xff\xfe', b'\xfe\xff'):
        clean_bytes = clean_bytes[2:]
        logger.info("检测到 UTF-16 BOM，已去除")
    
    # 0.5) WPS 格式特殊处理：先保存到磁盘再读取
    # 系统级 WPS 拦截器可能会在写入磁盘时自动转换格式
    is_wps = clean_bytes[:12] == b'%TSD-Header-'
    if is_wps:
        logger.info("检测到 WPS 格式，尝试磁盘中转方案")
        import os, tempfile
        tmp = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
        try:
            tmp.write(clean_bytes)
            tmp.close()
            # 重新从磁盘读取
            with open(tmp.name, 'rb') as f:
                disk_bytes = f.read()
            logger.info("磁盘中转：原始 %d bytes -> 磁盘 %d bytes, 头部 %s", len(clean_bytes), len(disk_bytes), disk_bytes[:4].hex() if len(disk_bytes) >= 4 else '')
            if disk_bytes[:4] == b'PK\x03\x04':
                clean_bytes = disk_bytes
                is_wps = False
                logger.info("磁盘中转成功！文件已转换为标准 xlsx")
        except Exception as e:
            logger.warning("磁盘中转失败: %s", e)
        finally:
            try:
                os.unlink(tmp.name)
            except:
                pass
    
    # 1) openpyxl（标准 xlsx）
    if not is_wps:
        try:
            wb = openpyxl.load_workbook(io.BytesIO(clean_bytes), data_only=True)
            logger.info("openpyxl 解析成功")
            return wb.active
        except Exception as e:
            logger.warning("openpyxl 解析失败: %s", e)
    
    if is_wps:
        logger.warning("WPS 格式：磁盘中转未能转换为 xlsx，所有解析方式均失败")
    
    # 4) xlrd（旧版 .xls）
    
    # 3) xlrd（旧版 .xls）
    try:
        import xlrd
        xlbook = xlrd.open_workbook(file_contents=clean_bytes)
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
        logger.info("xlrd 解析成功")
        return _XlAdapter(ws_xl)
    except ImportError:
        logger.warning("xlrd 未安装，跳过 .xls 解析")
    except Exception as e:
        logger.warning("xlrd 解析失败: %s", e)
    # 4) python-calamine（Rust calamine，支持更多格式）
    try:
        from python_calamine import CalamineWorkbook
        cw = CalamineWorkbook.from_filelike(io.BytesIO(clean_bytes))
        sheet_name = cw.sheet_names[0] if cw.sheet_names else None
        if sheet_name is None:
            logger.warning("calamine: 无可用 sheet")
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
        logger.info("calamine 解析成功")
        return _CalamineAdapter(data)
    except ImportError:
        logger.warning("python-calamine 未安装")
    except Exception as e:
        logger.warning("calamine 解析失败: %s", e)
    # 5) CSV / TSV
    try:
        import csv
        text = clean_bytes.decode("utf-8-sig", errors="ignore")
        sniffer = csv.Sniffer()
        try:
            dialect = sniffer.sniff(text[:4096])
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(io.StringIO(text), dialect)
        rows = [row for row in reader]
        if len(rows) > 1:
            class _CsvAdapter:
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
            return _CsvAdapter(rows)
    except Exception as e:
        logger.warning("CSV 解析失败: %s", e)
    # 6) HTML 表格（WPS 另存为 HTML）
    try:
        from bs4 import BeautifulSoup
        text = clean_bytes.decode("utf-8", errors="ignore")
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
    except Exception as e:
        logger.warning("HTML 解析失败: %s", e)
    logger.error("所有解析方式均失败，文件大小: %d, 前20字节hex: %s", len(file_bytes), file_bytes[:20].hex())
    return None


def _serialize_online_issue(issue: QmMarketOnlineIssue):
    return MarketOnlineIssueOut.model_validate(issue).model_dump()


def _serialize_offline_attachment(attachment: QmMarketOfflineAttachment):
    return MarketOfflineAttachmentOut.model_validate(attachment).model_dump()


def _serialize_offline_issue(db: Session, issue: QmMarketOfflineIssue, with_attachments: bool = False):
    data = MarketOfflineIssueOut.model_validate(issue).model_dump()
    if with_attachments:
        attachments = list_offline_attachments(db, issue.offline_issue_id)
        data["attachments"] = attachments
    return data


def _build_online_query(
    *,
    project_name: str | None = None,
    product_name: str | None = None,
    severity: str | None = None,
    issue_type: str | None = None,
    issue_category: str | None = None,
    issue_status: str | None = None,
    keyword: str | None = None,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
):
    stmt = select(QmMarketOnlineIssue).where(QmMarketOnlineIssue.deleted_flag == 0)
    if product_name:
        stmt = stmt.where(QmMarketOnlineIssue.product_name == product_name)
    elif project_name:
        vals = [v.strip() for v in project_name.split(",") if v.strip()]
        stmt = stmt.where(QmMarketOnlineIssue.project_name.in_(vals) if len(vals) > 1 else QmMarketOnlineIssue.project_name == vals[0])
    if severity:
        vals = [v.strip() for v in severity.split(",") if v.strip()]
        stmt = stmt.where(QmMarketOnlineIssue.severity.in_(vals) if len(vals) > 1 else QmMarketOnlineIssue.severity == vals[0])
    if issue_type:
        vals = [v.strip() for v in issue_type.split(",") if v.strip()]
        stmt = stmt.where(QmMarketOnlineIssue.issue_type.in_(vals) if len(vals) > 1 else QmMarketOnlineIssue.issue_type == vals[0])
    if issue_category:
        vals = [v.strip() for v in issue_category.split(",") if v.strip()]
        stmt = stmt.where(QmMarketOnlineIssue.issue_category.in_(vals) if len(vals) > 1 else QmMarketOnlineIssue.issue_category == vals[0])
    if issue_status:
        vals = [v.strip() for v in issue_status.split(",") if v.strip()]
        stmt = stmt.where(QmMarketOnlineIssue.issue_status.in_(vals) if len(vals) > 1 else QmMarketOnlineIssue.issue_status == vals[0])
    if keyword:
        stmt = stmt.where(
            (QmMarketOnlineIssue.issue_title.contains(keyword))
            | (QmMarketOnlineIssue.project_name.contains(keyword))
        )
    if created_at_start:
        dt_start = datetime.strptime(created_at_start, "%Y-%m-%d")
        stmt = stmt.where(QmMarketOnlineIssue.created_at >= dt_start)
    if created_at_end:
        dt_end = datetime.strptime(created_at_end, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        stmt = stmt.where(QmMarketOnlineIssue.created_at <= dt_end)
    return stmt


def list_online_issues(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    project_name: str | None = None,
    product_name: str | None = None,
    severity: str | None = None,
    issue_type: str | None = None,
    issue_category: str | None = None,
    issue_status: str | None = None,
    keyword: str | None = None,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
):
    base = _build_online_query(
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
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        base.order_by(QmMarketOnlineIssue.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    return {"total": total, "page": page, "page_size": page_size, "list": [_serialize_online_issue(row) for row in rows]}


def online_issue_stats(
    db: Session,
    *,
    project_name: str | None = None,
    product_name: str | None = None,
    severity: str | None = None,
    issue_type: str | None = None,
    issue_category: str | None = None,
    issue_status: str | None = None,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
):
    base = _build_online_query(
        project_name=project_name, product_name=product_name, severity=severity, issue_type=issue_type,
        issue_category=issue_category, issue_status=issue_status,
        created_at_start=created_at_start, created_at_end=created_at_end,
    )
    where_clause = base.whereclause
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    by_severity = db.execute(
        select(QmMarketOnlineIssue.severity, func.count()).where(where_clause).group_by(QmMarketOnlineIssue.severity)
    ).all()
    by_type = db.execute(
        select(QmMarketOnlineIssue.issue_type, func.count()).where(where_clause).group_by(QmMarketOnlineIssue.issue_type)
    ).all()
    by_status = db.execute(
        select(QmMarketOnlineIssue.issue_status, func.count()).where(where_clause).group_by(QmMarketOnlineIssue.issue_status)
    ).all()

    # by_project 按 project_name 过滤，只展示当前Tab项目组内的分布
    by_project = db.execute(
        select(QmMarketOnlineIssue.project_name, func.count()).where(where_clause).group_by(QmMarketOnlineIssue.project_name)
    ).all()

    return MarketOnlineIssueStats(
        total_count=total,
        by_severity=[{"name": r[0], "count": r[1]} for r in by_severity],
        by_type=[{"name": r[0], "count": r[1]} for r in by_type],
        by_project=[{"name": r[0], "count": r[1]} for r in by_project],
        by_status=[{"name": r[0], "count": r[1]} for r in by_status],
    )


# ── PingCode 同步 ──

_SEVERITY_MAP = {
    "S1": "致命", "S2": "严重", "S3": "一般", "S4": "轻微",
    "P0": "致命", "P1": "严重", "P2": "一般", "P3": "轻微", "P4": "轻微",
    "critical": "致命", "high": "严重", "medium": "一般", "low": "轻微",
    "致命": "致命", "严重": "严重", "一般": "一般", "轻微": "轻微",
    "需求类": "需求类", "运维类": "运维类",
}

_POINTX_SEVERITY_MAP = {
    "69bb5d3682c691dff1444de6": "致命",
    "69bb5d3682c691dff1444de7": "需求类",
    "69bb5d3682c691dff1444de8": "一般",
    "69bb5d3682c691dff1444de9": "轻微",
    "69bb5d3682c691dff1444dea": "严重",
    "69bb5d3682c691dff1444deb": "运维类",
}

# PingCode 工单"严重性"(yanzhongxing)字段的ID→中文映射
_YANZHONGXING_MAP = {
    "66a89a6b3a9765221b336dcd": "一般",
    "66a89a6b3a9765221b336dcb": "严重",
    "66a89a6b3a9765221b336dce": "轻微",
    "6a3cceab10571d9c6c559f78": "需求类",
    "6a3cceab10571d9c6c559f79": "运维类",
    "66a89a6b3a9765221b336dcc": "致命",
}

# PingCode 工单"问题类型"(wentileixing)字段的ID→中文映射
_WENTILEIXING_MAP = {
    "6788cffdd807c8869d005ab3": "功能问题",
    "6788cffdd807c8869d005ab4": "性能问题",
    "6841028083341690c97f5757": "需求问题",
    "67e21c537b64de10b6fcc50d": "数据运维类",
    "6788cffdd807c8869d005ab5": "算法问题",
    "6890236ee39ff6c4f4c25e4f": "环境部署类",
}

# PingCode 提测单"所属项目"(suoshuxiangmu)字段的ID→项目名称映射
_SUOSHUXIANGMU_MAP = {
    "66d6caaa6ddcfc056d57b779": "PointNet",
    "698487aa207e5185ffd598bf": "PointSky",
    "698487aa207e5185ffd598c0": "CGBASPro",
    "698487aa207e5185ffd598c2": "运营平台",
    "698487aa207e5185ffd598c1": "监测自运营",
}

_CHANPINMINGCHENG_MAP = {
    "67e4c1b71eb8a7aef7a8d0e6": "PointSky",
    "67e4c1b71eb8a7aef7a8d0e7": "CGBAS商业版",
    "67e4c1b71eb8a7aef7a8d0e8": "监测自运营",
    "6850cc5a4a21404168f0a895": "SWAS自运营维护项目",
    "68c2c1f023a1a526c251f17d": "问题解决任务",
    "69a28f8e207e5185ffd64941": "SWAS自运营维护项目",
    "69a28f8e207e5185ffd64942": "测站运维",
}

_SMOKE_RESULT_MAP = {
    "6674ea464b0fd472d4d6072a": "通过",
    "6674ea464b0fd472d4d6072b": "失败",
    "6674ebb84b0fd472d4d6074a": "未执行",
    "67049d60fb8776e45fe72507": "无冒烟",
}

_AUTO_SMOKE_RESULT_MAP = {
    "6674ea5d4b0fd472d4d6072e": "通过",
    "6674ea5d4b0fd472d4d6072f": "失败",
    "6674ebdf4b0fd472d4d6074c": "未执行",
    "6674ebdf4b0fd472d4d6074d": "无冒烟",
}

_ONLINE_STATUS_MAP = {
    "open": "待处理", "in_progress": "处理中", "resolved": "已关闭",
    "closed": "已关闭", "rejected": "已忽略", "pending": "待确认",
    "completed": "已关闭",
    "待处理": "待处理", "处理中": "处理中", "已关闭": "已关闭",
    "新建中": "待处理", "待确认": "待处理", "等待确认": "待处理",
    "等待测试": "待处理", "待评审": "待处理",
    "跟进中": "处理中", "修改中": "处理中", "等待问题流转": "处理中",
    "等待他人处理": "处理中", "待反馈处理": "处理中",
    "已计划": "待处理", "暂停": "待处理", "进行中": "处理中",
    "回归测试中": "处理中", "回归测试": "处理中",
    "关闭(非问题)": "已忽略", "关闭(已解决)": "已关闭", "关闭": "已关闭",
    "关闭（非问题）": "已忽略", "关闭（已解决）": "已关闭",
    "关闭已解决": "已关闭", "关闭非问题": "已忽略",
    "已完成": "已关闭", "完成": "已关闭", "【需求】已完成": "已关闭",
    "挂起不解决": "已忽略", "提出人确认": "已关闭",
    "正在发布": "已关闭", "问题发理中": "处理中",
    "工单需求已转化": "已关闭",
    "问题受理中": "处理中",
}


def _normalise_online_severity(raw):
    if not raw:
        return "未分级"
    key = str(raw).strip()
    if key in _YANZHONGXING_MAP:
        return _YANZHONGXING_MAP[key]
    if key in _POINTX_SEVERITY_MAP:
        return _POINTX_SEVERITY_MAP[key]
    return _SEVERITY_MAP.get(key, key)


def _normalise_online_status(raw):
    if not raw:
        return "未设置"
    return str(raw).strip()


_OFFLINE_PROGRESS_MAP = {
    "排查中": "排查中",
    "分析中": "排查中",
    "排查中跟进": "排查中",
    "跟进中": "排查中",
    "处理中": "排查中",
    "调查中": "排查中",
    "已修复": "已修复",
    "已解决": "已修复",
    "修复完成": "已修复",
    "待确认": "待确认",
    "待验证": "待确认",
    "等待确认": "待确认",
    "已关闭": "已关闭",
    "关闭": "已关闭",
    "已完成": "已关闭",
    "非问题关闭": "已关闭",
    "非问题": "已关闭",
    "非缺陷关闭": "已关闭",
    "不处理": "已关闭",
    "挂起": "已关闭",
}


def _normalise_offline_progress(raw):
    """归一化线下反馈问题状态为标准值：排查中/已修复/待确认/已关闭。"""
    if not raw:
        return "排查中"
    key = str(raw).strip()
    return _OFFLINE_PROGRESS_MAP.get(key, key)


def _parse_pingcode_dt(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        from datetime import datetime, timezone
        return datetime.fromtimestamp(val, tz=timezone.utc).replace(tzinfo=None)
    if isinstance(val, str):
        for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                from datetime import datetime
                return datetime.strptime(val, fmt)
            except ValueError:
                continue
    return None


def sync_online_issues_from_pingcode(db: Session, *, project_id: str | None = None) -> dict:
    """从 PingCode 同步工单到市场线上反馈问题表。"""
    from app.core.config import get_settings
    from app.core.pingcode_client import list_ship_tickets, list_ship_products

    settings = get_settings()
    created = updated = skipped = 0
    errors = []

    try:
        if project_id:
            # 直接拉取该产品工单
            logger.info("拉取指定产品工单: %s", project_id)
            all_tickets = list_ship_tickets(product_id=project_id)
            logger.info("拉取到 %d 条工单", len(all_tickets))
        elif settings.pingcode_project_list:
            # 按产品 identifier 过滤
            all_prods = list_ship_products()
            code_set = {c.upper() for c in settings.pingcode_project_list}
            products = [p for p in all_prods if (p.get("identifier") or "").upper() in code_set]
            if not products:
                products = [p for p in all_prods if any(c.lower() in (p.get("name") or "").lower() for c in settings.pingcode_project_list)]
            if not products:
                errors.append(f"未匹配到产品: {settings.pingcode_project_list}")
                return {"created": 0, "updated": 0, "skipped": 0, "errors": errors}

            logger.info("匹配到 %d 个产品，同步工单", len(products))
            all_tickets = []
            for proj in products:
                pid = proj["id"]
                proj_name = proj.get("name", pid)
                logger.info("拉取产品工单: %s (%s)", proj_name, pid)
                try:
                    tickets = list_ship_tickets(product_id=pid)
                    all_tickets.extend(tickets)
                    logger.info("  拉取到 %d 条工单", len(tickets))
                except Exception as exc:
                    msg = f"产品 {proj_name}({pid}) 工单拉取失败: {exc}"
                    logger.warning(msg)
                    errors.append(msg)
        else:
            # 全量拉取所有工单
            logger.info("全量拉取所有工单")
            all_tickets = list_ship_tickets()
            logger.info("拉取到 %d 条工单", len(all_tickets))

        logger.info("共拉取 %d 条工单，开始同步", len(all_tickets))

        for ticket in all_tickets:
            try:
                code = ticket.get("identifier") or ticket.get("id", "")
                title = ticket.get("title") or ""
                if not code or not title:
                    skipped += 1
                    continue

                existing = db.scalar(
                    select(QmMarketOnlineIssue).where(
                        QmMarketOnlineIssue.issue_code == code,
                        QmMarketOnlineIssue.deleted_flag == 0,
                    )
                )

                product = ticket.get("product") or {}
                product_name = product.get("name") or ""
                project = ticket.get("project") or {}
                project_name = project.get("name") or ""
                state = ticket.get("state") or {}
                state_name = state.get("name") or ""
                ticket_type = ticket.get("type") or {}
                type_name = ticket_type.get("name") or ""
                priority = ticket.get("priority") or {}
                priority_name = priority.get("name") or ""

                props = ticket.get("properties") or {}
                # 严重性：从 properties.yanzhongxing 取（PingCode工单标准严重性字段）
                severity_raw = props.get("yanzhongxing")

                # 期望解决日期：从 properties.qiwangjiejueriqi.date 取
                expect_close_at = None
                qj = props.get("qiwangjiejueriqi")
                if qj and isinstance(qj, dict) and qj.get("date"):
                    expect_close_at = _parse_pingcode_dt(qj["date"])

                # 根源分析：从 properties.genyuanfenxi 取（纯文本截取）
                genyuan_raw = props.get("genyuanfenxi")
                remark = None
                if genyuan_raw and isinstance(genyuan_raw, str):
                    from html import unescape
                    import re
                    text = unescape(re.sub(r"<[^>]+>", "", genyuan_raw))
                    remark = text.strip()[:500] if text.strip() else None

                assignee = ticket.get("assignee") or {}
                owner_name = assignee.get("name") if isinstance(assignee, dict) else str(assignee) if assignee else None

                created_by = ticket.get("created_by") or {}
                creator_name = created_by.get("name") if isinstance(created_by, dict) else str(created_by) if created_by else None

                tags = ticket.get("tags") or []
                tag_names = ", ".join(t.get("name", "") for t in tags if t.get("name")) if isinstance(tags, list) else ""

                # 问题类型：从 properties.wentileixing 取（PingCode工单问题类型字段）
                wentileixing_raw = props.get("wentileixing")
                wentileixing_name = _WENTILEIXING_MAP.get(str(wentileixing_raw)) if wentileixing_raw else None

                # 所属项目：优先从 suoshuxiangmu 取（提测单），再从 chanpinmingcheng 取（SWAS增强服务产品）
                suoshu_raw = props.get("suoshuxiangmu")
                suoshu_project_name = _SUOSHUXIANGMU_MAP.get(str(suoshu_raw)) if suoshu_raw else None
                if not suoshu_project_name:
                    chanpin_raw = props.get("chanpinmingcheng")
                    suoshu_project_name = _CHANPINMINGCHENG_MAP.get(str(chanpin_raw)) if chanpin_raw else None

                # 运营平台产品的工单，project_name 统一为"运营平台"
                if product_name and "运营平台" in str(product_name):
                    suoshu_project_name = "运营平台"

                fields = {
                    "issue_title": str(title)[:200],
                    "product_name": str(product_name)[:100] if product_name else "",
                    "project_name": str(suoshu_project_name)[:100] if suoshu_project_name else str(project_name)[:100] if project_name else str(product_name)[:100] if product_name else "",
                    "issue_type": str(type_name)[:50] if type_name else "",
                    "severity": _normalise_online_severity(severity_raw),
                    "issue_status": _normalise_online_status(state_name),
                    "issue_category": wentileixing_name or (str(tag_names)[:50] if tag_names else None),
                    "creator_name": str(creator_name)[:50] if creator_name else None,
                    "owner_name": str(owner_name)[:50] if owner_name else None,
                    "expect_close_at": expect_close_at,
                    "created_at": _parse_pingcode_dt(ticket.get("submitted_at") or ticket.get("created_at")),
                    "closed_at": _parse_pingcode_dt(ticket.get("completed_at")),
                    "remark": remark,
                    "source_system": "PingCode",
                    "test_smoke_result": _SMOKE_RESULT_MAP.get(str(props.get("ticemaoyanjieguo") or "")) if props.get("ticemaoyanjieguo") else None,
                    "dev_smoke_result": _AUTO_SMOKE_RESULT_MAP.get(str(props.get("zidongmaoyanjieguo") or "")) if props.get("zidongmaoyanjieguo") else None,
                }

                if existing:
                    for k, v in fields.items():
                        setattr(existing, k, v)
                    updated += 1
                else:
                    db.add(QmMarketOnlineIssue(issue_code=str(code)[:50], **fields))
                    created += 1

            except Exception as exc:
                skipped += 1
                errors.append(f"工单 {ticket.get('identifier', '?')}: {exc}")

        db.commit()

    except Exception as exc:
        db.rollback()
        logger.error("PingCode 同步工单失败: %s", exc)
        errors.append(str(exc))

    result = {"created": created, "updated": updated, "skipped": skipped, "errors": errors}
    logger.info("PingCode 同步工单完成: %s", result)
    return result


def _build_offline_query(
    *,
    product_name: str | None = None,
    project_name: str | None = None,
    domain_name: str | None = None,
    progress_status: str | None = None,
    keyword: str | None = None,
    feedback_date_start: str | None = None,
    feedback_date_end: str | None = None,
    date_op: str | None = None,       # gt/lt/gte/lte/eq/between
):
    stmt = select(QmMarketOfflineIssue).where(QmMarketOfflineIssue.deleted_flag == 0)
    if product_name:
        stmt = stmt.where(QmMarketOfflineIssue.product_name == product_name)
    if project_name:
        stmt = stmt.where(QmMarketOfflineIssue.project_name == project_name)
    if domain_name:
        stmt = stmt.where(QmMarketOfflineIssue.domain_name == domain_name)
    if progress_status:
        stmt = stmt.where(QmMarketOfflineIssue.progress_status == progress_status)
    if keyword:
        stmt = stmt.where(
            (QmMarketOfflineIssue.issue_desc.contains(keyword))
            | (QmMarketOfflineIssue.device_sn.contains(keyword))
        )
    # 根据操作符选择比较运算符，严格排除空日期
    if feedback_date_start and date_op and date_op in ('gt',):
        # > 严格大于（不含边界值）
        stmt = stmt.where(QmMarketOfflineIssue.feedback_date > feedback_date_start)
    elif feedback_date_start and (not date_op or date_op in ('gte', 'between')):
        # >= 大于等于（默认兼容行为）
        stmt = stmt.where(QmMarketOfflineIssue.feedback_date >= feedback_date_start)

    if feedback_date_end and date_op and date_op in ('lt',):
        # < 严格小于（不含边界值）
        stmt = stmt.where(QmMarketOfflineIssue.feedback_date < feedback_date_end)
    elif feedback_date_end and (not date_op or date_op in ('lte', 'between')):
        # <= 小于等于（默认兼容行为）
        stmt = stmt.where(QmMarketOfflineIssue.feedback_date <= feedback_date_end)
    return stmt


def list_offline_issues(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    product_name: str | None = None,
    project_name: str | None = None,
    domain_name: str | None = None,
    progress_status: str | None = None,
    keyword: str | None = None,
    feedback_date_start: str | None = None,
    feedback_date_end: str | None = None,
    date_op: str | None = None,
):
    base = _build_offline_query(
        product_name=product_name,
        project_name=project_name,
        domain_name=domain_name,
        progress_status=progress_status,
        keyword=keyword,
        feedback_date_start=feedback_date_start,
        feedback_date_end=feedback_date_end,
        date_op=date_op,
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        base.order_by(QmMarketOfflineIssue.offline_issue_id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    return {"total": total, "page": page, "page_size": page_size, "list": [_serialize_offline_issue(db, row) for row in rows]}


def get_offline_issue(db: Session, offline_issue_id: int):
    issue = db.get(QmMarketOfflineIssue, offline_issue_id)
    if not issue or issue.deleted_flag == 1:
        raise NotFoundException("线下反馈问题不存在")
    return issue


def get_offline_issue_detail(db: Session, offline_issue_id: int):
    issue = get_offline_issue(db, offline_issue_id)
    return _serialize_offline_issue(db, issue, with_attachments=True)


def create_offline_issue(db: Session, payload, current_user: dict):
    issue = QmMarketOfflineIssue(
        **payload.model_dump(),
        created_by=current_user.get("login_account", "system"),
        updated_by=current_user.get("login_account", "system"),
    )
    try:
        db.add(issue)
        db.commit()
        db.refresh(issue)
    except Exception:
        db.rollback()
        raise
    return _serialize_offline_issue(db, issue)


def update_offline_issue(db: Session, offline_issue_id: int, payload, current_user: dict):
    issue = get_offline_issue(db, offline_issue_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(issue, key, value)
    issue.updated_by = current_user.get("login_account", "system")
    try:
        db.commit()
        db.refresh(issue)
    except Exception:
        db.rollback()
        raise
    return _serialize_offline_issue(db, issue)


def delete_offline_issue(db: Session, offline_issue_id: int):
    issue = get_offline_issue(db, offline_issue_id)
    issue.deleted_flag = 1
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"success": True}


def delete_all_offline_issues(db: Session):
    """软删除全部线下反馈问题数据。"""
    from sqlalchemy import update
    db.execute(
        update(QmMarketOfflineIssue)
        .where(QmMarketOfflineIssue.deleted_flag == 0)
        .values(deleted_flag=1)
    )
    db.commit()
    return {"success": True, "message": "全部线下反馈数据已删除"}


def list_offline_attachments(db: Session, offline_issue_id: int):
    rows = db.execute(
        select(QmMarketOfflineAttachment)
        .where(QmMarketOfflineAttachment.offline_issue_id == offline_issue_id)
        .order_by(QmMarketOfflineAttachment.uploaded_at.desc(), QmMarketOfflineAttachment.attachment_id.desc())
    ).scalars().all()
    return [_serialize_offline_attachment(row) for row in rows]


def upload_offline_attachment(db: Session, offline_issue_id: int, upload_file, current_user: dict):
    get_offline_issue(db, offline_issue_id)

    file_name = (upload_file.filename or "").strip()
    suffix = Path(file_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise BadRequestException(f"不支持的文件类型：{suffix}，允许：{', '.join(sorted(ALLOWED_EXTENSIONS))}")

    content = upload_file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise BadRequestException("文件大小不能超过 10MB")

    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    saved_name = f"{offline_issue_id}_{uuid4().hex}{suffix}"
    saved_path = UPLOAD_ROOT / saved_name
    saved_path.write_bytes(content)

    attachment = QmMarketOfflineAttachment(
        offline_issue_id=offline_issue_id,
        file_name=file_name,
        file_type=upload_file.content_type,
        file_size_kb=max(1, round(len(content) / 1024)) or 0,
        file_path=str(saved_path),
        uploader_name=current_user.get("login_account", "system"),
        upload_status="UPLOADED",
    )
    try:
        db.add(attachment)
        db.commit()
        db.refresh(attachment)
    except Exception:
        db.rollback()
        saved_path.unlink(missing_ok=True)
        raise
    return _serialize_offline_attachment(attachment)


def delete_offline_attachment(db: Session, offline_issue_id: int, attachment_id: int):
    get_offline_issue(db, offline_issue_id)
    attachment = db.get(QmMarketOfflineAttachment, attachment_id)
    if not attachment or attachment.offline_issue_id != offline_issue_id:
        raise NotFoundException("线下问题附件不存在")
    if attachment.file_path:
        file_path = Path(attachment.file_path)
        try:
            if file_path.exists():
                file_path.unlink()
        except OSError as e:
            logger.warning("删除附件文件失败: %s", e)
    try:
        db.delete(attachment)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"message": "删除成功"}


def offline_issue_stats(
    db: Session,
    *,
    product_name: str | None = None,
    project_name: str | None = None,
    domain_name: str | None = None,
    progress_status: str | None = None,
    feedback_date_start: str | None = None,
    feedback_date_end: str | None = None,
    date_op: str | None = None,
):
    base = _build_offline_query(
        product_name=product_name,
        project_name=project_name,
        domain_name=domain_name,
        progress_status=progress_status,
        feedback_date_start=feedback_date_start,
        feedback_date_end=feedback_date_end,
        date_op=date_op,
    )
    where_clause = base.whereclause
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    by_progress = db.execute(
        select(QmMarketOfflineIssue.progress_status, func.count()).where(where_clause).group_by(QmMarketOfflineIssue.progress_status)
    ).all()
    by_product = db.execute(
        select(QmMarketOfflineIssue.product_name, func.count()).where(where_clause).group_by(QmMarketOfflineIssue.product_name)
    ).all()
    by_project = db.execute(
        select(QmMarketOfflineIssue.project_name, func.count()).where(where_clause).group_by(QmMarketOfflineIssue.project_name)
    ).all()
    by_domain = db.execute(
        select(QmMarketOfflineIssue.domain_name, func.count()).where(where_clause).group_by(QmMarketOfflineIssue.domain_name)
    ).all()

    return MarketOfflineIssueStats(
        total_count=total,
        by_progress=[{"name": r[0], "count": r[1]} for r in by_progress],
        by_product=[{"name": r[0], "count": r[1]} for r in by_product],
        by_project=[{"name": r[0] or "未关联项目", "count": r[1]} for r in by_project],
        by_domain=[{"name": r[0], "count": r[1]} for r in by_domain],
    )


def export_offline_issues_to_excel(
    db: Session,
    *,
    product_name: str | None = None,
    project_name: str | None = None,
    domain_name: str | None = None,
    progress_status: str | None = None,
) -> bytes:
    """导出线下反馈问题到 Excel。"""
    base = _build_offline_query(
        product_name=product_name,
        project_name=project_name,
        domain_name=domain_name,
        progress_status=progress_status,
    )
    rows = db.execute(base.order_by(QmMarketOfflineIssue.offline_issue_id.desc())).scalars().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "线下反馈问题"
    ws.append(EXPORT_HEADERS)

    for row in rows:
        ws.append([getattr(row, field, "") for field in EXPORT_FIELDS])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def import_offline_issues_from_excel(db: Session, file_bytes: bytes, default_user: str) -> dict:
    """从 Excel/CSV 导入线下反馈问题。支持文件内去重 + 关键字段部分匹配去重。"""
    logger = logging.getLogger("sqms")
    logger.info("导入API收到文件，大小: %d bytes", len(file_bytes))
    
    ws = _open_worksheet(file_bytes)
    if ws is None:
        import os
        from datetime import datetime as _dt
        debug_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'uploads', 'debug')
        os.makedirs(debug_dir, exist_ok=True)
        ts = _dt.now().strftime('%H%M%S')
        from uuid import uuid4
        uid = uuid4().hex[:8]
        debug_path = os.path.join(debug_dir, f'failed_{ts}_{uid}_{len(file_bytes)}b.bin')
        with open(debug_path, 'wb') as f:
            f.write(file_bytes)
        logger.error("文件解析失败，已保存到 %s", debug_path)
        
        header_hex = file_bytes[:4].hex() if len(file_bytes) >= 4 else ''
        if file_bytes[:12] == b'%TSD-Header-':
            raise BadRequestException(
                "文件格式不兼容。检测到您使用的是 WPS 私有格式（.et），系统仅支持标准 Excel 格式。\n"
                "请用 WPS 打开后【另存为】→【Excel 工作簿 (.xlsx)】再重新上传。"
            )
        else:
            raise BadRequestException(
                "文件格式不兼容。系统支持 .xlsx、.xls、.csv 格式。\n"
                f"检测到文件头: {header_hex}，请确认文件未损坏。"
            )

    header_row = list(ws.iter_rows(min_row=1, values_only=True))[:1]
    header_row = header_row[0] if header_row else ()
    normalized_headers = [(h.strip() if h else "") for h in header_row]
    while normalized_headers and normalized_headers[-1] == "":
        normalized_headers.pop()
    if not normalized_headers:
        raise BadRequestException("Excel 文件第一行为空，无法导入")

    # 按列名匹配（支持多种写法），返回列索引
    _HEADER_ALIAS = {
        "device_sn": ["设备sn", "设备序列号", "序列号", "sn", "device_sn", "device sn", "设备SN"],
        "controller_sn": ["控制器sn", "控制器序列号", "控制器sn", "controller_sn", "controller sn", "控制器SN"],
        "feedback_date": ["反馈日期", "日期", "feedback_date", "feedback date", "反馈时间"],
        "reporter_name": ["反馈人", "反馈人员", "reporter_name", "reporter name", "报告人"],
        "region_name": ["区域", "地区", "region_name", "region name", "所属区域"],
        "product_name": ["产品", "产品名称", "product_name", "product name"],
        "project_name": ["项目", "所属项目", "项目名称", "project_name", "project name"],
        "issue_desc": ["问题描述", "问题内容", "描述", "issue_desc", "issue desc", "问题详情"],
        "root_cause": ["问题根因", "根因", "root_cause", "root cause", "原因"],
        "domain_name": ["问题领域", "领域", "domain_name", "domain name", "分类"],
        "progress_status": ["进展状态", "状态", "progress_status", "progress status", "进度"],
        "progress_detail": ["进展详情", "详情", "progress_detail", "progress detail", "进度详情"],
        "remark": ["备注", "说明", "remark", "备注信息"],
    }

    def _find_col_index(field_name):
        aliases = _HEADER_ALIAS.get(field_name, [field_name])
        for alias in aliases:
            alias_lower = alias.lower()
            for i, h in enumerate(normalized_headers):
                if h.lower() == alias_lower:
                    return i
        return None

    col_map = {}
    for field in EXPORT_FIELDS:
        idx = _find_col_index(field)
        if idx is not None:
            col_map[field] = idx

    # 关键字段：用于部分匹配去重（不需要全部13个字段都一致）
    _KEY_DEDUP_FIELDS = ("device_sn", "feedback_date", "issue_desc")
    # 完全匹配去重字段
    _FULL_DEDUP_FIELDS = (
        "device_sn", "controller_sn", "feedback_date", "reporter_name",
        "region_name", "product_name", "project_name", "domain_name",
        "issue_desc", "root_cause", "progress_status", "progress_detail", "remark",
    )

    # ── 第一遍：解析所有行并检测文件内重复 ──
    parsed_rows = []
    for idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if all(v is None for v in row):
            continue
        try:
            raw = list(row)
            raw_stripped = [v.strip() if isinstance(v, str) else v for v in raw]

            def _get(field):
                i = col_map.get(field)
                if i is not None and i < len(raw_stripped):
                    return raw_stripped[i]
                return None

            device_sn = _get("device_sn")
            controller_sn = _get("controller_sn")
            feedback_date = _get("feedback_date")
            reporter_name = _get("reporter_name")
            region_name = _get("region_name")
            product_name = _get("product_name")
            project_name = _get("project_name")
            issue_desc = _get("issue_desc")
            root_cause = _get("root_cause")
            domain_name = _get("domain_name")
            progress_status = _get("progress_status")
            progress_detail = _get("progress_detail")
            remark = _get("remark")

            # 日期处理
            feedback_date_obj = None
            if feedback_date is None:
                feedback_date_obj = None
            elif hasattr(feedback_date, 'date'):
                feedback_date_obj = feedback_date.date() if hasattr(feedback_date, 'date') else feedback_date
            elif hasattr(feedback_date, 'strftime'):
                feedback_date_obj = feedback_date
            elif feedback_date:
                from datetime import datetime as _dt
                feedback_date_str = str(feedback_date).strip()
                try:
                    feedback_date_obj = _dt.strptime(feedback_date_str, '%Y-%m-%d').date()
                except ValueError:
                    feedback_date_obj = None
            else:
                feedback_date_obj = None

            # 备注处理
            remark_str = ""
            if remark:
                if isinstance(remark, str):
                    remark_str = remark.strip()
                elif hasattr(remark, 'text'):
                    remark_str = str(remark.text).strip()
                else:
                    remark_str = str(remark).strip()

            new_values = {
                "device_sn": str(device_sn).strip()[:200] if device_sn else None,
                "controller_sn": str(controller_sn).strip()[:200] if controller_sn else None,
                "feedback_date": feedback_date_obj,
                "reporter_name": str(reporter_name).strip()[:100] if reporter_name else None,
                "region_name": str(region_name).strip()[:100] if region_name else None,
                "product_name": str(product_name).strip()[:100] if product_name else None,
                "project_name": str(project_name).strip()[:200] if project_name else None,
                "issue_desc": str(issue_desc).strip() if issue_desc else None,
                "root_cause": str(root_cause).strip() if root_cause else None,
                "domain_name": str(domain_name).strip()[:200] if domain_name else None,
                "progress_status": _normalise_offline_progress(progress_status),
                "progress_detail": str(progress_detail).strip() if progress_detail else None,
                "remark": remark_str or None,
            }

            parsed_rows.append({"row_num": idx, "values": new_values})
        except Exception as e:
            logger.warning("第 %d 行解析失败: %s", idx, e)

    # ── 文件内去重：相同关键字段的只保留最后一条 ──
    file_dedup_map = {}
    file_duplicates = []
    for item in parsed_rows:
        vals = item["values"]
        key = (
            vals.get("device_sn") or "",
            str(vals.get("feedback_date") or ""),
            vals.get("issue_desc") or "",
        )
        if key in file_dedup_map:
            file_duplicates.append(file_dedup_map[key]["row_num"])
        file_dedup_map[key] = item

    # 去重后的唯一行
    unique_rows = list(file_dedup_map.values())

    # ── 第二遍：逐行与数据库比对并插入 ──
    created = 0
    updated = 0
    skipped = 0
    db_duplicates = []
    errors = []

    for item in unique_rows:
        idx = item["row_num"]
        new_values = item["values"]
        try:
            # 完全匹配去重
            full_conditions = []
            for field in _FULL_DEDUP_FIELDS:
                col = getattr(QmMarketOfflineIssue, field)
                val = new_values[field]
                if val is None:
                    full_conditions.append(col.is_(None))
                else:
                    full_conditions.append(col == val)

            existing = db.execute(
                select(QmMarketOfflineIssue).where(
                    QmMarketOfflineIssue.deleted_flag == 0,
                    *full_conditions,
                )
            ).scalars().all()

            if existing:
                for old in existing:
                    old.deleted_flag = 1
                    db.flush()
                updated += 1
                continue

            # 关键字段部分匹配检测（用于报告提示，不阻止导入）
            key_conditions = []
            for field in _KEY_DEDUP_FIELDS:
                col = getattr(QmMarketOfflineIssue, field)
                val = new_values[field]
                if val is None:
                    key_conditions.append(col.is_(None))
                else:
                    key_conditions.append(col == val)

            similar = db.execute(
                select(QmMarketOfflineIssue).where(
                    QmMarketOfflineIssue.deleted_flag == 0,
                    *key_conditions,
                )
            ).scalars().all()

            if similar:
                db_duplicates.append({
                    "row_num": idx,
                    "device_sn": new_values.get("device_sn"),
                    "feedback_date": str(new_values.get("feedback_date") or ""),
                    "issue_desc": (new_values.get("issue_desc") or "")[:50],
                    "existing_count": len(similar),
                })

            issue = QmMarketOfflineIssue(
                created_by=default_user,
                updated_by=default_user,
                **new_values,
            )
            db.add(issue)
            db.commit()
            created += 1
        except Exception as e:
            db.rollback()
            errors.append(f"第 {idx} 行：{e}")
            skipped += 1

    return {
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "errors": errors,
        "file_duplicates_removed": len(file_duplicates),
        "file_duplicates_rows": file_duplicates,
        "db_duplicates_found": len(db_duplicates),
        "db_duplicates": db_duplicates,
    }
