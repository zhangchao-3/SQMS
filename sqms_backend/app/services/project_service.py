"""项目管理业务逻辑层。"""

import logging
import re
from datetime import datetime, timezone, timedelta, date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.pingcode_client import find_projects_by_names, list_work_items, list_work_item_types, _paginate_all
from app.models.project_groups import get_project_names_by_group
from app.models.project import QmProject, QmWorkItemSnapshot
from app.schemas.project import WorkItemStats

logger = logging.getLogger("sqms")
settings = get_settings()


def _count_workdays(start: date, end: date) -> int:
    """计算从 start（不含）到 end（含）之间的工作日天数（周一至周五）。"""
    if end <= start:
        return 0
    count = 0
    current = start + timedelta(days=1)
    while current <= end:
        if current.weekday() < 5:
            count += 1
        current += timedelta(days=1)
    return count


def _parse_dt(val, is_end=False):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return datetime.fromtimestamp(val, tz=timezone.utc)
    if isinstance(val, str):
        for fmt in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(val, fmt)
                if is_end and fmt == "%Y-%m-%d":
                    dt = dt.replace(hour=23, minute=59, second=59, microsecond=999999)
                return dt
            except ValueError:
                continue
    return None


def _parse_multi_values(value):
    if not value:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def _strip_html(text: str | None) -> str | None:
    if not text:
        return None
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or None


def _map_work_item_type(raw_type: str | None, type_name_map: dict[str, str]) -> str:
    if not raw_type:
        return "未知"
    if raw_type in type_name_map:
        return type_name_map[raw_type]
    builtin = {
        "epic": "史诗",
        "feature": "特性",
        "story": "用户故事",
        "task": "任务",
        "bug": "缺陷",
        "issue": "事项",
    }
    return builtin.get(raw_type, raw_type)


def _resolve_source_text(prop_value, prop_options):
    if prop_value is None or not prop_options:
        return None
    option_map = {opt.get("_id"): opt.get("text") for opt in prop_options if opt.get("_id")}
    return option_map.get(prop_value)


def sync_workitems_from_pingcode(db: Session) -> dict:
    """从 PingCode 项目管理模块同步 8 个项目的工作项到快照表。"""
    created = skipped = 0
    errors: list[str] = []

    try:
        target_names = settings.pingcode_defect_project_list
        matched_projects = find_projects_by_names(target_names)
        if not matched_projects:
            return {"created": 0, "skipped": 0, "errors": ["未匹配到任何 PingCode 项目"]}

        # 确保 8 个项目已存在于 qm_project，避免 work_item_snapshot 外键失败
        local_project_id_map: dict[str, int] = {}
        for proj in matched_projects:
            project_name = proj.get("name") or ""
            project_code = (proj.get("identifier") or proj.get("id") or project_name)[:50]
            existing_project = db.scalar(select(QmProject).where(QmProject.project_name == project_name, QmProject.deleted_flag == 0))
            if existing_project:
                if existing_project.project_code != project_code:
                    existing_project.project_code = project_code
                existing_project.product_name = project_name[:100]
                local_project_id_map[project_name] = existing_project.project_id
            else:
                new_project = QmProject(
                    project_code=project_code,
                    project_name=project_name[:100],
                    product_name=project_name[:100],
                    project_status="IN_PROGRESS",
                    owner_name=None,
                    summary="来自 PingCode 项目管理模块自动同步",
                    created_by="PingCode",
                    updated_by="PingCode",
                    deleted_flag=0,
                )
                db.add(new_project)
                db.flush()
                local_project_id_map[project_name] = new_project.project_id

        # 快照表：每次全量重建，避免缺少稳定远端主键无法 upsert
        db.query(QmWorkItemSnapshot).delete()
        db.flush()

        for proj in matched_projects:
            project_id = proj["id"]
            project_name = proj.get("name") or ""
            try:
                work_item_types = list_work_item_types(project_id)
                type_name_map = {wt.get("id"): wt.get("name") for wt in work_item_types if wt.get("id")}
                property_options = []
                for type_id in list(type_name_map.keys())[:3]:
                    try:
                        props = _paginate_all('/v1/project/work_item/properties', params={'project_id': project_id, 'work_item_type_id': type_id})
                        source_prop = next((p for p in props if p.get('id') == 'gongzuorenwulaiyuan'), None)
                        if source_prop:
                            property_options = source_prop.get('options') or []
                            break
                    except Exception:
                        continue
                items = list_work_items(project_ids=project_id)

                for item in items:
                    try:
                        if item.get("type") == "bug":
                            continue
                        folder = item.get("phase") or item.get("board") or item.get("sprint") or item.get("version") or {}
                        assignee = item.get("assignee") or {}
                        sprint = item.get("sprint") or {}
                        parent = item.get("parent") or {}
                        priority = item.get("priority") or {}
                        version = item.get("version") or {}
                        properties = item.get("properties") or {}
                        owner_name = None
                        if isinstance(assignee, dict):
                            owner_name = assignee.get("display_name") or assignee.get("name")

                        parent_work_item = None
                        parent_identifier = parent.get('identifier')
                        parent_title = parent.get('title')
                        if parent_identifier and parent_title:
                            parent_work_item = f"{parent_identifier} {parent_title}"[:200]
                        elif parent_title:
                            parent_work_item = str(parent_title)[:200]
                        elif parent_identifier:
                            parent_work_item = str(parent_identifier)[:200]

                        db.add(QmWorkItemSnapshot(
                            item_code=str(item.get('identifier') or item.get('id') or '')[:50] or None,
                            project_id=local_project_id_map.get(project_name, 0),
                            project_name=project_name,
                            folder_name=(folder.get("title") or folder.get("name") or None),
                            item_type=_map_work_item_type(item.get("type"), type_name_map),
                            item_title=str(item.get("title") or "")[:200],
                            item_status=str((item.get("state") or {}).get("name") or "")[:30],
                            owner_name=str(owner_name)[:50] if owner_name else None,
                            sprint_name=str(sprint.get('name') or '')[:100] or None,
                            parent_work_item=parent_work_item,
                            priority_name=str(priority.get('name') or '')[:30] or None,
                            version_name=str(version.get('name') or '')[:100] or None,
                            work_source=_resolve_source_text(properties.get('gongzuorenwulaiyuan'), property_options),
                            planned_finish_time=_parse_dt(properties.get('jihuajieshushijian')) or _parse_dt(item.get('end_at')),
                            actual_finish_time=_parse_dt(properties.get('shijiwanchengshijian')) or _parse_dt(item.get('completed_at')),
                            start_time=_parse_dt(item.get('start_at')),
                            registered_workload=str(item.get('estimated_workload')) if item.get('estimated_workload') is not None else None,
                            is_temp_task=0,
                            progress_desc=_strip_html(item.get("description"))[:500] if _strip_html(item.get("description")) else None,
                            risk_desc=None,
                            source_system="PingCode",
                            created_at=_parse_dt(item.get('created_at')) or datetime.now(tz=timezone.utc),
                        ))
                        created += 1
                    except Exception as exc:
                        skipped += 1
                        errors.append(f"工作项 {item.get('identifier', item.get('id', '?'))}: {exc}")
            except Exception as exc:
                errors.append(f"项目 {project_name}: {exc}")

        db.commit()
    except Exception as exc:
        db.rollback()
        logger.error("同步项目管理工作项失败: %s", exc)
        errors.append(str(exc))

    return {"created": created, "skipped": skipped, "errors": errors}


# ============================== 项 目 ==============================

def _build_project_query(
    db: Session,
    *,
    project_status: str | None = None,
    keyword: str | None = None,
):
    """构造项目查询。"""

    stmt = select(QmProject).where(QmProject.deleted_flag == 0)
    if project_status:
        stmt = stmt.where(QmProject.project_status == project_status)
    if keyword:
        stmt = stmt.where(QmProject.project_name.contains(keyword))
    return stmt


def list_projects(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    project_status: str | None = None,
    keyword: str | None = None,
) -> dict:
    """分页查询项目。"""

    base = _build_project_query(db, project_status=project_status, keyword=keyword)
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    rows = db.execute(base.order_by(QmProject.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "list": rows,
    }


def get_project_list_options(db: Session) -> list[dict]:
    """获取项目选项列表（可供下拉/筛选使用）。"""

    rows = db.execute(
        select(QmProject.project_id, QmProject.project_code, QmProject.project_name, QmProject.product_name)
        .where(QmProject.deleted_flag == 0)
        .order_by(QmProject.project_name)
    ).all()
    return [{"project_id": r[0], "project_code": r[1], "project_name": r[2], "product_name": r[3]} for r in rows]


def get_sprint_options(db: Session, group: str | None = None) -> list[str]:
    """获取迭代名称选项列表。"""
    stmt = (
        select(QmWorkItemSnapshot.sprint_name)
        .where(QmWorkItemSnapshot.deleted_flag == 0)
        .where(QmWorkItemSnapshot.sprint_name.isnot(None))
        .where(QmWorkItemSnapshot.sprint_name != '')
        .distinct()
    )
    group_projects = get_project_names_by_group(group)
    if group_projects:
        stmt = stmt.where(QmWorkItemSnapshot.project_name.in_(group_projects))
    rows = db.execute(stmt.order_by(QmWorkItemSnapshot.sprint_name)).scalars().all()
    return [r for r in rows if r]


# ============================== 工作项 ==============================

def _build_workitem_query(
    db: Session,
    *,
    group: str | None = None,
    project_name: str | None = None,
    project_id: int | None = None,
    folder_name: str | None = None,
    item_type: str | None = None,
    item_status: str | None = None,
    sprint_name: str | None = None,
    keyword: str | None = None,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
    overdue_only: bool = False,
):
    """构造工作项查询。"""

    stmt = select(QmWorkItemSnapshot).where(QmWorkItemSnapshot.deleted_flag == 0)
    group_projects = get_project_names_by_group(group)
    project_names = _parse_multi_values(project_name)
    item_types = _parse_multi_values(item_type)
    item_statuses = _parse_multi_values(item_status)
    sprint_names = _parse_multi_values(sprint_name)
    if group_projects:
        stmt = stmt.where(QmWorkItemSnapshot.project_name.in_(group_projects))
    if project_names:
        stmt = stmt.where(QmWorkItemSnapshot.project_name.in_(project_names))
    if project_id:
        stmt = stmt.where(QmWorkItemSnapshot.project_id == project_id)
    if folder_name:
        stmt = stmt.where(QmWorkItemSnapshot.folder_name == folder_name)
    if item_types:
        stmt = stmt.where(QmWorkItemSnapshot.item_type.in_(item_types))
    if item_statuses:
        stmt = stmt.where(QmWorkItemSnapshot.item_status.in_(item_statuses))
    if sprint_names:
        stmt = stmt.where(QmWorkItemSnapshot.sprint_name.in_(sprint_names))
    if keyword:
        stmt = stmt.where(QmWorkItemSnapshot.item_title.contains(keyword))
    if created_at_start:
        start_dt = _parse_dt(created_at_start)
        if start_dt:
            stmt = stmt.where(QmWorkItemSnapshot.created_at >= start_dt)
    if created_at_end:
        end_dt = _parse_dt(created_at_end, is_end=True)
        if end_dt:
            stmt = stmt.where(QmWorkItemSnapshot.created_at <= end_dt)
    if overdue_only:
        stmt = stmt.where(
            QmWorkItemSnapshot.planned_finish_time.isnot(None),
            QmWorkItemSnapshot.actual_finish_time.isnot(None),
        )
    return stmt


def list_workitems(
    db: Session,
    *,
    group: str | None = None,
    project_name: str | None = None,
    page: int = 1,
    page_size: int = 20,
    project_id: int | None = None,
    folder_name: str | None = None,
    item_type: str | None = None,
    item_status: str | None = None,
    sprint_name: str | None = None,
    keyword: str | None = None,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
    overdue_only: bool = False,
) -> dict:
    """分页查询工作项。"""

    base = _build_workitem_query(
        db,
        group=group,
        project_name=project_name,
        project_id=project_id,
        folder_name=folder_name,
        item_type=item_type,
        item_status=item_status,
        sprint_name=sprint_name,
        keyword=keyword,
        created_at_start=created_at_start,
        created_at_end=created_at_end,
        overdue_only=overdue_only,
    )

    if overdue_only:
        all_items = db.execute(base.order_by(QmWorkItemSnapshot.created_at.desc())).scalars().all()
        def _is_overdue(row):
            if not row.planned_finish_time or not row.actual_finish_time:
                return False
            pd = row.planned_finish_time.date() if isinstance(row.planned_finish_time, datetime) else row.planned_finish_time
            cd = row.actual_finish_time.date() if isinstance(row.actual_finish_time, datetime) else row.actual_finish_time
            return _count_workdays(pd, cd) > 1
        overdue_items = [r for r in all_items if _is_overdue(r)]
        total = len(overdue_items)
        start = (page - 1) * page_size
        rows = overdue_items[start:start + page_size]
    else:
        total = db.scalar(select(func.count()).select_from(base.subquery()))
        rows = db.execute(base.order_by(QmWorkItemSnapshot.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()

    return {
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "list": rows,
    }


def workitem_stats(
    db: Session,
    *,
    group: str | None = None,
    project_name: str | None = None,
    project_id: int | None = None,
    item_type: str | None = None,
    item_status: str | None = None,
    sprint_name: str | None = None,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
) -> WorkItemStats:
    """工作项统计概览。"""

    base = _build_workitem_query(
        db,
        group=group,
        project_name=project_name,
        project_id=project_id,
        item_type=item_type,
        item_status=item_status,
        sprint_name=sprint_name,
        created_at_start=created_at_start,
        created_at_end=created_at_end,
    )
    where_clause = base.whereclause

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    by_status = db.execute(
        select(QmWorkItemSnapshot.item_status, func.count()).where(where_clause).group_by(QmWorkItemSnapshot.item_status)
    ).all()
    by_owner = db.execute(
        select(QmWorkItemSnapshot.owner_name, func.count()).where(where_clause).group_by(QmWorkItemSnapshot.owner_name)
    ).all()
    by_type = db.execute(
        select(QmWorkItemSnapshot.item_type, func.count()).where(where_clause).group_by(QmWorkItemSnapshot.item_type)
    ).all()
    by_work_source = db.execute(
        select(QmWorkItemSnapshot.work_source, func.count()).where(where_clause).group_by(QmWorkItemSnapshot.work_source)
    ).all()

    temp_task_base = base.where(QmWorkItemSnapshot.work_source == '临时插入任务')
    temp_task_where = temp_task_base.whereclause
    temp_task_rows = db.execute(
        select(QmWorkItemSnapshot.owner_name, QmWorkItemSnapshot.registered_workload).where(temp_task_where)
    ).all()

    temp_task_map: dict[str, float] = {}
    for owner_name, wl in temp_task_rows:
        try:
            val = float(wl) if wl else 0
        except (ValueError, TypeError):
            val = 0
        key = owner_name or "未分配"
        temp_task_map[key] = temp_task_map.get(key, 0) + val

    temp_task_workload_by_owner = [{"name": k, "count": v} for k, v in temp_task_map.items() if v > 0]

    overdue_rows = db.execute(
        select(
            QmWorkItemSnapshot.owner_name,
            QmWorkItemSnapshot.planned_finish_time,
            QmWorkItemSnapshot.actual_finish_time,
        ).where(
            QmWorkItemSnapshot.planned_finish_time.isnot(None),
            QmWorkItemSnapshot.actual_finish_time.isnot(None),
        ).where(where_clause)
    ).all()

    overdue_count = 0
    overdue_by_owner: dict[str, int] = {}
    for owner_name, planned, completed in overdue_rows:
        planned_date = planned.date() if isinstance(planned, datetime) else planned
        completed_date = completed.date() if isinstance(completed, datetime) else completed
        workdays = _count_workdays(planned_date, completed_date)
        if workdays > 1:
            overdue_count += 1
            key = owner_name or "未分配"
            overdue_by_owner[key] = overdue_by_owner.get(key, 0) + 1

    overdue_work_items_by_owner = [{"name": k, "count": v} for k, v in overdue_by_owner.items()]

    monthly_rows = db.execute(
        select(QmWorkItemSnapshot.owner_name, QmWorkItemSnapshot.registered_workload)
        .where(where_clause)
    ).all()

    monthly_map: dict[str, float] = {}
    for owner_name, wl in monthly_rows:
        try:
            val = float(wl) if wl else 0
        except (ValueError, TypeError):
            val = 0
        key = owner_name or "未分配"
        monthly_map[key] = monthly_map.get(key, 0) + val

    monthly_workload_by_owner = [{"name": k, "count": round(v, 2)} for k, v in monthly_map.items() if v > 0]

    return WorkItemStats(
        total_count=total,
        by_status=[{"name": r[0], "count": r[1]} for r in by_status],
        by_owner=[{"name": r[0] or "未分配", "count": r[1]} for r in by_owner],
        by_type=[{"name": r[0], "count": r[1]} for r in by_type],
        by_work_source=[{"name": r[0] or "未填写", "count": r[1]} for r in by_work_source],
        temp_task_workload_by_owner=temp_task_workload_by_owner,
        overdue_total_count=overdue_count,
        overdue_work_items_by_owner=overdue_work_items_by_owner,
        monthly_workload_by_owner=monthly_workload_by_owner,
    )


def workitem_stats_by_project(
    db: Session,
    *,
    created_at_start: str | None = None,
    created_at_end: str | None = None,
    item_type: str | None = None,
    item_status: str | None = None,
    project_name: str | None = None,
) -> list[dict]:
    """按项目维度统计工作项总数、临时插入任务数、超期完成数。"""

    stmt = select(
        QmWorkItemSnapshot.project_name,
        QmWorkItemSnapshot.work_source,
        QmWorkItemSnapshot.registered_workload,
        QmWorkItemSnapshot.planned_finish_time,
        QmWorkItemSnapshot.actual_finish_time,
    ).where(QmWorkItemSnapshot.deleted_flag == 0)

    if created_at_start:
        start_dt = _parse_dt(created_at_start)
        if start_dt:
            stmt = stmt.where(QmWorkItemSnapshot.created_at >= start_dt)
    if created_at_end:
        end_dt = _parse_dt(created_at_end, is_end=True)
        if end_dt:
            stmt = stmt.where(QmWorkItemSnapshot.created_at <= end_dt)
    if item_type:
        types = _parse_multi_values(item_type)
        if types:
            stmt = stmt.where(QmWorkItemSnapshot.item_type.in_(types))
    if item_status:
        statuses = _parse_multi_values(item_status)
        if statuses:
            stmt = stmt.where(QmWorkItemSnapshot.item_status.in_(statuses))
    if project_name:
        names = _parse_multi_values(project_name)
        if names:
            stmt = stmt.where(QmWorkItemSnapshot.project_name.in_(names))

    rows = db.execute(stmt).all()

    _MERGE_MAP = {
        "运营平台": "运营平台",
        "运营平台-新": "运营平台",
        "CGBAS商业版": "CGBAS商业版",
        "CGBAS商业版-新": "CGBAS商业版",
        "SWAS自运营维护项目": "SWAS自运营维护项目",
        "SWAS自运营维护项目-新": "SWAS自运营维护项目",
        "SWAS星基项目-新": "SWAS星基项目",
        "SWAS星基敏捷项目": "SWAS星基项目",
    }
    _DISPLAY_ORDER = ["SWAS自运营维护项目", "SWAS星基项目", "运营平台", "CGBAS商业版"]

    result: dict[str, dict] = {}
    for project_name, work_source, wl, planned, actual in rows:
        pn = _MERGE_MAP.get(project_name or "未分配", project_name or "未分配")
        if pn not in result:
            result[pn] = {"total": 0, "temp_task": 0, "overdue": 0, "total_workload": 0.0, "temp_workload": 0.0}
        result[pn]["total"] += 1
        try:
            val = float(wl) if wl else 0
        except (ValueError, TypeError):
            val = 0
        result[pn]["total_workload"] += val
        is_temp = work_source == "临时插入任务"
        if is_temp:
            result[pn]["temp_task"] += 1
            result[pn]["temp_workload"] += val
        if planned and actual:
            pd = planned.date() if isinstance(planned, datetime) else planned
            cd = actual.date() if isinstance(actual, datetime) else actual
            if _count_workdays(pd, cd) > 1:
                result[pn]["overdue"] += 1

    ordered = []
    for name in _DISPLAY_ORDER:
        if name in result:
            ordered.append({"name": name, **result.pop(name)})
    for name, vals in sorted(result.items()):
        ordered.append({"name": name, **vals})
    return ordered
