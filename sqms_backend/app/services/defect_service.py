# -*- coding: utf-8 -*-
"""Defect service layer — 按项目组路由到 4 张独立表。"""

import logging
from datetime import datetime, time, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.pingcode_client import (
    find_projects_by_names, list_work_items, list_work_item_types,
    list_ship_products, list_ship_tickets, _paginate_all,
)
from app.models.defect_groups import DEFECT_GROUP_MAP, get_group_by_project_name, get_model_by_group, ALL_GROUP_KEYS
from app.schemas.defect import DefectStats

logger = logging.getLogger("sqms")

_SEVERITY_MAP = {
    "S1": "致命", "S2": "严重", "S3": "一般", "S4": "轻微",
    "P0": "致命", "P1": "严重", "P2": "一般", "P3": "轻微",
    "critical": "致命", "high": "严重", "medium": "一般", "low": "轻微",
    "致命": "致命", "严重": "严重", "一般": "一般", "轻微": "轻微",
}

# 项目名称 → PingCode 自定义属性 key（缺陷所属模块）
_MODULE_PROPERTY_MAP = {
    "运营平台": "yunyingpingtaiquexiansuoshumokuai",
    "运营平台-新": "yunyingpingtaiquexiansuoshumokuai",
    "CGBAS商业版": "CGBASquexiansuoshumokuai",
    "CGBAS商业版-新": "CGBASquexiansuoshumokuai",
    "SWAS自运营维护项目": "dijiquexiansuoshumokuai",
    "SWAS自运营维护项目-新": "dijiquexiansuoshumokuai",
    "SWAS星基敏捷项目": "quexiansuoshumokuai",
    "SWAS星基项目-新": "quexiansuoshumokuai",
}

_SEVERITY_PROPERTY_KEY = "quexiandengji_1_2"

_STATUS_MAP = {
    "open": "修改中", "in_progress": "修改中", "resolved": "回归测试通过关闭",
    "closed": "回归测试通过关闭", "rejected": "关闭（非缺陷）", "pending": "创建待审核",
    "completed": "回归测试通过关闭",
    "待处理": "创建待审核", "进行中": "修改中", "已关闭": "回归测试通过关闭",
    "新建中": "创建待审核", "待确认": "创建待审核", "等待确认": "创建待审核",
    "等待测试": "回归测试中", "待评审": "创建待审核",
    "跟进中": "修改中", "修改中": "修改中", "等待问题流转": "修改中",
    "等待他人处理": "修改中", "待反馈处理": "修改中",
    "已计划": "创建待审核", "暂停": "挂起待解决",
    "回归测试中": "回归测试中", "回归测试": "回归测试中",
    "关闭(非问题)": "关闭（非缺陷）", "关闭(已解决)": "回归测试通过关闭", "关闭": "回归测试通过关闭",
    "关闭（非问题）": "关闭（非缺陷）", "关闭（已解决）": "回归测试通过关闭",
    "关闭已解决": "回归测试通过关闭", "关闭非问题": "关闭（非缺陷）",
    "已完成": "回归测试通过关闭", "完成": "回归测试通过关闭", "【需求】已完成": "回归测试通过关闭",
    "挂起不解决": "挂起不解决", "提出人确认": "回归测试通过关闭",
    "正在发布": "回归测试通过关闭", "问题发理中": "修改中",
    "工单需求已转化": "回归测试通过关闭",
    "问题受理中": "修改中",
    "PQA审核": "PQA审核",
    "修改中(回归测试不通过)": "修改中（回归不通过）",
    "修改中(回归不通过)": "修改中（回归不通过）",
    "创建待审核": "创建待审核",
    "创建审核不通过": "创建审核不通过",
    "重复打开": "重复打开",
    "进行中": "修改中",
    "回归测试通过关闭": "回归测试通过关闭",
    "缺陷直接关闭决策": "缺陷直接关闭决策",
    "挂起待解决": "挂起待解决",
    "关闭（非缺陷）": "关闭（非缺陷）",
}


def _normalise_severity(raw):
    if not raw:
        return "一般"
    return _SEVERITY_MAP.get(raw.strip(), "一般")


def _normalise_status(raw):
    if not raw:
        return "进行中"
    return _STATUS_MAP.get(raw.strip(), raw.strip())


def _parse_dt(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return datetime.fromtimestamp(val, tz=timezone.utc)
    if isinstance(val, str):
        for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(val, fmt)
            except ValueError:
                continue
    return None


def _parse_date_range(start_date, end_date):
    """解析 yyyy-mm-dd 到 datetime 范围。"""
    start_dt = None
    end_dt = None
    if start_date:
        start_dt = datetime.combine(datetime.strptime(start_date, "%Y-%m-%d").date(), time.min)
    if end_date:
        end_dt = datetime.combine(datetime.strptime(end_date, "%Y-%m-%d").date(), time.max)
    return start_dt, end_dt


def _parse_multi_values(value):
    """支持 'a,b' 或 ['a','b'] 两种形式。"""
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def _resolve_module_name(prop_value, prop_options):
    """将自定义属性值（option ID 列表）解析为模块名称文本。"""
    if not prop_value or not prop_options:
        return None
    ids = prop_value if isinstance(prop_value, list) else [prop_value]
    id_to_text = {opt["_id"]: opt["text"] for opt in prop_options if "_id" in opt}
    names = [id_to_text.get(i) for i in ids if id_to_text.get(i)]
    return "，".join(names) if names else None


def _resolve_option_text(prop_value, prop_options):
    """解析单选/多选自定义字段 option 文本。"""
    if prop_value is None or not prop_options:
        return None
    id_to_text = {opt["_id"]: opt["text"] for opt in prop_options if "_id" in opt}
    if isinstance(prop_value, list):
        names = [id_to_text.get(i) for i in prop_value if id_to_text.get(i)]
        return "，".join(names) if names else None
    return id_to_text.get(prop_value)


def _get_model_or_all(group: str | None):
    """返回 (model_or_list, is_multi)。group=None 时返回所有模型列表。"""
    if group:
        model = get_model_by_group(group)
        if not model:
            raise ValueError(f"未知的缺陷分组: {group}")
        return model, False
    models = [get_model_by_group(g) for g in ALL_GROUP_KEYS]
    return models, True


def _build_query(
    db,
    model,
    *,
    project_name=None,
    severity=None,
    defect_status=None,
    keyword=None,
    created_start=None,
    created_end=None,
    closed_start=None,
    closed_end=None,
):
    """构建查询。"""
    stmt = select(model).where(model.deleted_flag == 0)
    project_names = _parse_multi_values(project_name)
    severities = _parse_multi_values(severity)
    defect_statuses = _parse_multi_values(defect_status)
    if project_names:
        stmt = stmt.where(model.project_name.in_(project_names))
    if severities:
        stmt = stmt.where(model.severity.in_(severities))
    if defect_statuses:
        stmt = stmt.where(model.defect_status.in_(defect_statuses))
    if keyword:
        stmt = stmt.where(
            (model.title.contains(keyword)) | (model.defect_code.contains(keyword))
        )
    created_start_dt, created_end_dt = _parse_date_range(created_start, created_end)
    closed_start_dt, closed_end_dt = _parse_date_range(closed_start, closed_end)
    if created_start_dt:
        stmt = stmt.where(model.created_at >= created_start_dt)
    if created_end_dt:
        stmt = stmt.where(model.created_at <= created_end_dt)
    if closed_start_dt:
        stmt = stmt.where(model.closed_at.is_not(None), model.closed_at >= closed_start_dt)
    if closed_end_dt:
        stmt = stmt.where(model.closed_at.is_not(None), model.closed_at <= closed_end_dt)
    return stmt


# ─── 列表查询 ───

def list_defects(db, *, group: str | None = None, page=1, page_size=20,
                 project_name=None, severity=None, defect_status=None, keyword=None,
                 created_start=None, created_end=None, closed_start=None, closed_end=None):
    """查询缺陷列表（单表或全表合并）。"""
    target, is_multi = _get_model_or_all(group)

    if not is_multi:
        base = _build_query(
            db,
            target,
            project_name=project_name,
            severity=severity,
            defect_status=defect_status,
            keyword=keyword,
            created_start=created_start,
            created_end=created_end,
            closed_start=closed_start,
            closed_end=closed_end,
        )
        total = db.scalar(select(func.count()).select_from(base.subquery()))
        rows = db.execute(base.order_by(target.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
        return {"total": total or 0, "page": page, "page_size": page_size, "list": rows}

    # 多表合并：每张表查一遍，合并后排序分页
    all_rows = []
    for m in target:
        base = _build_query(
            db,
            m,
            project_name=project_name,
            severity=severity,
            defect_status=defect_status,
            keyword=keyword,
            created_start=created_start,
            created_end=created_end,
            closed_start=closed_start,
            closed_end=closed_end,
        )
        rows = db.execute(base.order_by(m.created_at.desc())).scalars().all()
        all_rows.extend(rows)

    all_rows.sort(key=lambda r: r.created_at or datetime.min, reverse=True)
    total = len(all_rows)
    start = (page - 1) * page_size
    return {"total": total, "page": page, "page_size": page_size, "list": all_rows[start:start + page_size]}


# ─── 统计 ───

def defect_stats(
    db,
    *,
    group: str | None = None,
    project_name=None,
    severity=None,
    defect_status=None,
    created_start=None,
    created_end=None,
    closed_start=None,
    closed_end=None,
):
    """缺陷统计概览。"""
    target, is_multi = _get_model_or_all(group)

    def _stats_for_model(m):
        base = _build_query(
            db,
            m,
            project_name=project_name,
            severity=severity,
            defect_status=defect_status,
            created_start=created_start,
            created_end=created_end,
            closed_start=closed_start,
            closed_end=closed_end,
        )
        where_clause = base.whereclause
        total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
        by_severity = db.execute(select(m.severity, func.count()).where(where_clause).group_by(m.severity)).all()
        by_module = db.execute(select(m.module_name, func.count()).where(where_clause).group_by(m.module_name)).all()
        by_owner = db.execute(select(m.owner_name, func.count()).where(where_clause).group_by(m.owner_name)).all()
        by_creator = db.execute(select(m.creator_name, func.count()).where(where_clause).group_by(m.creator_name)).all()
        by_status = db.execute(select(m.defect_status, func.count()).where(where_clause).group_by(m.defect_status)).all()
        return {
            "total": total,
            "severity": {r[0]: r[1] for r in by_severity},
            "module": {r[0]: r[1] for r in by_module},
            "owner": {r[0] or "未分配": r[1] for r in by_owner},
            "creator": {r[0] or "未知": r[1] for r in by_creator},
            "status": {r[0]: r[1] for r in by_status},
        }

    if not is_multi:
        s = _stats_for_model(target)
        return DefectStats(
            total_count=s["total"],
            by_severity=[{"name": k, "count": v} for k, v in s["severity"].items()],
            by_module=[{"name": k, "count": v} for k, v in s["module"].items()],
            by_owner=[{"name": k, "count": v} for k, v in s["owner"].items()],
            by_status=[{"name": k, "count": v} for k, v in s["status"].items()],
            by_creator=[{"name": k, "count": v} for k, v in s["creator"].items()],
        )

    # 多表合并统计
    merged = {"total": 0, "severity": {}, "module": {}, "owner": {}, "creator": {}, "status": {}}
    for m in target:
        s = _stats_for_model(m)
        merged["total"] += s["total"]
        for key in ("severity", "module", "owner", "creator", "status"):
            for k, v in s[key].items():
                merged[key][k] = merged[key].get(k, 0) + v

    return DefectStats(
        total_count=merged["total"],
        by_severity=[{"name": k, "count": v} for k, v in merged["severity"].items()],
        by_module=[{"name": k, "count": v} for k, v in merged["module"].items()],
        by_owner=[{"name": k, "count": v} for k, v in merged["owner"].items()],
        by_status=[{"name": k, "count": v} for k, v in merged["status"].items()],
        by_creator=[{"name": k, "count": v} for k, v in merged["creator"].items()],
    )


# ─── 同步 ───

def sync_defects_from_pingcode(db, *, project_id=None):
    """从 PingCode 同步缺陷工单，按项目名称路由到对应表。"""
    created_total = updated_total = skipped_total = 0
    errors = []

    try:
        settings = get_settings()
        target_names = settings.pingcode_defect_project_list

        all_items = []
        source = "unknown"

        # 项目名称 → 模块属性 option 列表缓存
        module_options_by_project: dict[str, list] = {}
        severity_options_by_project: dict[str, list] = {}

        if target_names:
            matched_projects = find_projects_by_names(target_names)
            if matched_projects:
                logger.info("按名称匹配到 %d 个项目，尝试 work items API", len(matched_projects))
                work_items_ok = False
                for proj in matched_projects:
                    pid = proj["id"]
                    proj_name = proj.get("name", pid)
                    try:
                        work_item_types = list_work_item_types(pid)
                        defect_type_ids = set()
                        for wt in work_item_types:
                            wt_name = (wt.get("name") or "").lower()
                            if "缺陷" in wt_name or "bug" in wt_name:
                                defect_type_ids.add(wt.get("id") or wt.get("template_id"))

                        if defect_type_ids:
                            type_ids_str = ",".join(defect_type_ids)
                            items = list_work_items(project_ids=pid, type_ids=type_ids_str)
                            all_items.extend(items)
                            work_items_ok = True
                            logger.info("  %s: %d 条 work items", proj_name, len(items))
                        else:
                            items = list_work_items(project_ids=pid, type_ids="bug")
                            all_items.extend(items)
                            work_items_ok = True
                            logger.info("  %s: %d 条 work items (bug)", proj_name, len(items))

                        # 获取模块自定义属性的 option 列表
                        prop_key = _MODULE_PROPERTY_MAP.get(proj_name)
                        if prop_key:
                            try:
                                props = _paginate_all(
                                    "/v1/project/work_item/properties",
                                    params={"project_id": pid, "work_item_type_id": "bug"},
                                )
                                for p in props:
                                    if p.get("id") == prop_key:
                                        module_options_by_project[proj_name] = p.get("options") or []
                                    if p.get("id") == _SEVERITY_PROPERTY_KEY:
                                        severity_options_by_project[proj_name] = p.get("options") or []
                            except Exception as exc:
                                logger.warning("  %s 获取模块属性失败: %s", proj_name, exc)
                    except Exception as exc:
                        logger.warning("  %s work items 失败: %s", proj_name, exc)
                        errors.append(f"{proj_name} work items: {exc}")

                if work_items_ok and all_items:
                    source = "work_items"
                else:
                    all_items = []
                    errors.clear()

        if not all_items:
            source = "ship_tickets"
            if project_id:
                all_items = list_ship_tickets(product_id=project_id)
            elif settings.pingcode_project_list:
                all_prods = list_ship_products()
                code_set = {c.upper() for c in settings.pingcode_project_list}
                products = [p for p in all_prods if (p.get("identifier") or "").upper() in code_set]
                if not products:
                    products = [p for p in all_prods if any(c.lower() in (p.get("name") or "").lower() for c in settings.pingcode_project_list)]
                for proj in (products or all_prods):
                    pid = proj["id"]
                    proj_name = proj.get("name", pid)
                    try:
                        tickets = list_ship_tickets(product_id=pid)
                        all_items.extend(tickets)
                    except Exception as exc:
                        errors.append(f"产品 {proj_name}: {exc}")
            else:
                all_items = list_ship_tickets()

        logger.info("共拉取 %d 条数据(source=%s)，开始同步缺陷", len(all_items), source)

        # 按 group 分桶
        buckets: dict[str, list] = {g: [] for g in ALL_GROUP_KEYS}
        ungrouped = []

        for item in all_items:
            try:
                code = item.get("identifier") or item.get("id", "")
                title = item.get("name") or item.get("title") or ""
                if not code or not title:
                    skipped_total += 1
                    continue

                if source == "ship_tickets":
                    ticket_type = item.get("type") or {}
                    type_name = (ticket_type.get("name") or "").lower()
                    if "缺陷" not in type_name and "bug" not in type_name:
                        skipped_total += 1
                        continue

                project = item.get("project") or item.get("product") or {}
                project_name = project.get("name") or ""
                group = get_group_by_project_name(project_name)

                state = item.get("state") or {}
                state_name = state.get("name") or ""
                priority = item.get("priority") or {}
                priority_name = priority.get("name") or ""
                properties = item.get("properties") or {}

                severity_name = priority_name
                if source == "work_items":
                    severity_name = _resolve_option_text(
                        properties.get(_SEVERITY_PROPERTY_KEY),
                        severity_options_by_project.get(project_name) or [],
                    ) or priority_name

                assignee = item.get("assignee") or item.get("owner") or {}
                if isinstance(assignee, dict):
                    owner_name = assignee.get("display_name") or assignee.get("name")
                else:
                    owner_name = str(assignee) if assignee else None

                created_by = item.get("created_by") or {}
                if isinstance(created_by, dict):
                    creator_name = created_by.get("display_name") or created_by.get("name")
                else:
                    creator_name = str(created_by) if created_by else None

                # 从自定义属性提取缺陷所属模块
                module_name = None
                if source == "work_items":
                    prop_key = _MODULE_PROPERTY_MAP.get(project_name)
                    if prop_key:
                        prop_val = properties.get(prop_key)
                        prop_opts = module_options_by_project.get(project_name) or []
                        module_name = _resolve_module_name(prop_val, prop_opts)

                record_data = {
                    "defect_code": str(code)[:50],
                    "title": str(title)[:200],
                    "project_name": str(project_name)[:100] if project_name else "",
                    "product_name": str(project_name)[:100] if project_name else "",
                    "module_name": str(module_name)[:100] if module_name else "未分类",
                    "owner_name": str(owner_name)[:50] if owner_name else None,
                    "creator_name": str(creator_name)[:50] if creator_name else None,
                    "severity": _normalise_severity(severity_name),
                    "defect_status": _normalise_status(state_name),
                    "created_at": _parse_dt(item.get("created_at") or item.get("submitted_at")) or datetime.now(),
                    "closed_at": _parse_dt(item.get("completed_at") or item.get("closed_at")),
                    "source_system": "PingCode",
                    "deleted_flag": 0,
                }

                if group:
                    buckets[group].append(record_data)
                else:
                    ungrouped.append(record_data)

            except Exception as exc:
                skipped_total += 1
                errors.append(f"工作项 {item.get('identifier', item.get('id', '?'))}: {exc}")

        # 写入各表
        for group_key, records in buckets.items():
            if not records:
                continue
            model = get_model_by_group(group_key)
            created, updated = _upsert_records(db, model, records)
            created_total += created
            updated_total += updated

        # 未分组数据不写入
        if ungrouped:
            logger.info("%d 条数据不在任何项目分组内，跳过", len(ungrouped))

    except Exception as exc:
        db.rollback()
        logger.error("PingCode 同步缺陷失败: %s", exc)
        errors.append(str(exc))
        result = {"created": created_total, "updated": updated_total, "skipped": skipped_total, "errors": errors}
        logger.info("PingCode 同步缺陷完成(有错误): %s", result)
        return result

    db.commit()
    result = {"created": created_total, "updated": updated_total, "skipped": skipped_total, "errors": errors}
    logger.info("PingCode 同步缺陷完成: %s", result)
    return result


def _upsert_records(db, model, records: list[dict]) -> tuple[int, int]:
    """批量 upsert 记录，返回 (created, updated)。"""
    created = updated = 0
    for fields in records:
        try:
            code = fields["defect_code"]
            existing = db.scalar(select(model).where(model.defect_code == code, model.deleted_flag == 0))
            if existing:
                for k, v in fields.items():
                    if k not in ("defect_code", "created_at"):
                        setattr(existing, k, v)
                updated += 1
            else:
                db.add(model(**fields))
                created += 1
        except Exception as exc:
            logger.warning("upsert %s 失败: %s", fields.get("defect_code"), exc)
    return created, updated
