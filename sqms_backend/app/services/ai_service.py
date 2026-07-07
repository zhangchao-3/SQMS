# -*- coding: utf-8 -*-
"""AI quality analysis service."""

import json
import logging
import re
from datetime import datetime

import httpx
from sqlalchemy import func, select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.defect import QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas

_ALL_DEFECT_MODELS = [QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas]
from app.models.project import QmProject, QmWorkItemSnapshot
from app.models.release import QmReleaseRecord
from app.models.market import QmMarketOnlineIssue, QmMarketOfflineIssue
from app.models.audit import QmAuditIssue
from app.schemas.market import MarketOnlineIssueOut
from app.services import defect_service
from app.services import project_service
from app.services.market_service import _build_online_query

logger = logging.getLogger("sqms")
settings = get_settings()

MODULE_NAMES = {
    "dashboard": "首页总览",
    "projectManagement": "项目管理中心",
    "defect": "研发缺陷中心",
    "release": "发版记录",
    "marketOnline": "市场线上反馈问题",
    "marketOffline": "市场线下反馈问题",
    "audit": "审计与闭环",
    "templateManagement": "模板管理",
    "monthlyReport": "月报生成中心",
}

SYSTEM_PROMPT = """你是一位资深的软件质量分析师（SQM），负责分析软件质量管理系统中的数据并给出专业的质量分析报告。

请根据提供的数据，按照以下格式输出 JSON：

{
  "summary": "一段话总结当前质量状态（50-100字）",
  "level": "高风险 / 中高风险 / 中风险 / 低风险",
  "tags": ["标签1", "标签2", "标签3"],
  "bullets": ["核心判断1（具体数据支撑）", "核心判断2", "核心判断3"],
  "suggestions": ["建议动作1（可执行）", "建议动作2"]
}

要求：
1. summary 必须基于实际数据，不要编造
2. level 根据缺陷数量、超期比例、风险程度判断
3. tags 反映分析维度（如：模块分析、趋势分析、风险预警）
4. bullets 要有具体数据支撑，不要空泛
5. suggestions 要具体可执行
6. 只输出 JSON，不要输出其他内容"""


def _collect_dashboard_data():
    """采集首页总览数据。"""
    db = SessionLocal()
    try:
        total_projects = db.query(QmProject).filter(QmProject.deleted_flag == 0).count()
        total_defects = sum(db.query(m).filter(m.deleted_flag == 0).count() for m in _ALL_DEFECT_MODELS)
        open_defects = sum(
            db.query(m).filter(m.deleted_flag == 0, m.defect_status.in_(["进行中", "待确认"])).count()
            for m in _ALL_DEFECT_MODELS
        )
        total_releases = db.query(QmReleaseRecord).filter(QmReleaseRecord.deleted_flag == 0).count()
        failed_releases = db.query(QmReleaseRecord).filter(
            QmReleaseRecord.deleted_flag == 0,
            QmReleaseRecord.is_success == "失败"
        ).count()
        return {
            "total_projects": total_projects,
            "total_defects": total_defects,
            "open_defects": open_defects,
            "total_releases": total_releases,
            "failed_releases": failed_releases,
        }
    finally:
        db.close()


def _collect_defect_data(filter_params=None):
    """采集研发缺陷数据。支持按 group / 筛选条件过滤。"""
    db = SessionLocal()
    try:
        if filter_params:
            stats = defect_service.defect_stats(
                db,
                group=filter_params.get("group"),
                project_name=filter_params.get("project_name"),
                severity=filter_params.get("severity"),
                defect_status=filter_params.get("defect_status"),
                created_start=filter_params.get("created_start"),
                created_end=filter_params.get("created_end"),
                closed_start=filter_params.get("closed_start"),
                closed_end=filter_params.get("closed_end"),
            )
            rows = defect_service.list_defects(
                db,
                group=filter_params.get("group"),
                page=1,
                page_size=500,
                project_name=filter_params.get("project_name"),
                severity=filter_params.get("severity"),
                defect_status=filter_params.get("defect_status"),
                created_start=filter_params.get("created_start"),
                created_end=filter_params.get("created_end"),
                closed_start=filter_params.get("closed_start"),
                closed_end=filter_params.get("closed_end"),
            )
            records = [
                {
                    "defect_code": row.defect_code,
                    "title": row.title,
                    "project_name": row.project_name,
                    "module_name": row.module_name,
                    "severity": row.severity,
                    "defect_status": row.defect_status,
                    "created_at": row.created_at.strftime("%Y-%m-%d %H:%M:%S") if row.created_at else None,
                    "closed_at": row.closed_at.strftime("%Y-%m-%d %H:%M:%S") if row.closed_at else None,
                    "creator_name": row.creator_name,
                    "owner_name": row.owner_name,
                }
                for row in rows.get("list", [])
            ]
            return {
                "total": stats.total_count,
                "by_severity": {item["name"]: item["count"] for item in stats.by_severity},
                "by_status": {item["name"]: item["count"] for item in stats.by_status},
                "by_module": {item["name"]: item["count"] for item in stats.by_module},
                "records": records,
            }

        total = 0
        by_severity: dict[str, int] = {}
        by_status: dict[str, int] = {}
        by_module: dict[str, int] = {}
        for m in _ALL_DEFECT_MODELS:
            total += db.query(m).filter(m.deleted_flag == 0).count()
            for row in db.query(m.severity, func.count()).filter(m.deleted_flag == 0).group_by(m.severity).all():
                by_severity[row[0]] = by_severity.get(row[0], 0) + row[1]
            for row in db.query(m.defect_status, func.count()).filter(m.deleted_flag == 0).group_by(m.defect_status).all():
                by_status[row[0]] = by_status.get(row[0], 0) + row[1]
            for row in db.query(m.module_name, func.count()).filter(m.deleted_flag == 0).group_by(m.module_name).all():
                by_module[row[0]] = by_module.get(row[0], 0) + row[1]
        return {
            "total": total,
            "by_severity": by_severity,
            "by_status": by_status,
            "by_module": by_module,
        }
    finally:
        db.close()


def _collect_project_data(filter_params=None):
    """采集项目管理数据。支持按 group / 筛选条件过滤。"""
    db = SessionLocal()
    try:
        if filter_params:
            stats = project_service.workitem_stats(
                db,
                group=filter_params.get("group"),
                project_name=filter_params.get("project_name"),
                item_type=filter_params.get("item_type"),
                item_status=filter_params.get("item_status"),
                created_at_start=filter_params.get("created_at_start"),
                created_at_end=filter_params.get("created_at_end"),
            )
            rows = project_service.list_workitems(
                db,
                group=filter_params.get("group"),
                page=1,
                page_size=500,
                project_name=filter_params.get("project_name"),
                item_type=filter_params.get("item_type"),
                item_status=filter_params.get("item_status"),
                created_at_start=filter_params.get("created_at_start"),
                created_at_end=filter_params.get("created_at_end"),
            )
            records = [
                {
                    "project_name": row.project_name,
                    "folder_name": row.folder_name,
                    "item_type": row.item_type,
                    "item_status": row.item_status,
                    "owner_name": row.owner_name,
                    "item_title": row.item_title,
                    "progress_desc": row.progress_desc,
                    "created_at": row.created_at.strftime("%Y-%m-%d %H:%M:%S") if row.created_at else None,
                }
                for row in rows.get("list", [])
            ]
            return {
                "total_work_items": stats.total_count,
                "by_status": {item["name"]: item["count"] for item in stats.by_status},
                "by_owner": {item["name"]: item["count"] for item in stats.by_owner},
                "by_type": {item["name"]: item["count"] for item in stats.by_type},
                "by_work_source": {item["name"]: item["count"] for item in stats.by_work_source},
                "temp_task_workload_by_owner": {item["name"]: item["count"] for item in stats.temp_task_workload_by_owner},
                "overdue_total_count": stats.overdue_total_count,
                "overdue_work_items_by_owner": {item["name"]: item["count"] for item in stats.overdue_work_items_by_owner},
                "records": records,
            }

        total_projects = db.query(QmProject).filter(QmProject.deleted_flag == 0).count()
        total_work_items = db.query(QmWorkItemSnapshot).filter(QmWorkItemSnapshot.deleted_flag == 0).count()
        by_status = {}
        for row in db.query(QmWorkItemSnapshot.item_status, func.count()).filter(QmWorkItemSnapshot.deleted_flag == 0).group_by(QmWorkItemSnapshot.item_status).all():
            by_status[row[0]] = row[1]
        return {
            "total_projects": total_projects,
            "total_work_items": total_work_items,
            "by_status": by_status,
        }
    finally:
        db.close()


def _collect_release_data():
    """采集发版记录数据。"""
    db = SessionLocal()
    try:
        total = db.query(QmReleaseRecord).filter(QmReleaseRecord.deleted_flag == 0).count()
        success = db.query(QmReleaseRecord).filter(
            QmReleaseRecord.deleted_flag == 0, QmReleaseRecord.is_success == "成功"
        ).count()
        failed = db.query(QmReleaseRecord).filter(
            QmReleaseRecord.deleted_flag == 0, QmReleaseRecord.is_success == "失败"
        ).count()
        by_project = {}
        for row in db.query(QmReleaseRecord.project_name, func.count()).filter(QmReleaseRecord.deleted_flag == 0).group_by(QmReleaseRecord.project_name).all():
            by_project[row[0]] = row[1]
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "by_project": by_project,
        }
    finally:
        db.close()


def _collect_market_online_data(filter_params=None):
    """采集市场线上反馈数据。支持按筛选条件过滤，返回筛选后的实际记录。"""
    db = SessionLocal()
    try:
        if filter_params:
            stmt = _build_online_query(
                project_name=filter_params.get("project_name"),
                severity=filter_params.get("severity"),
                issue_type=filter_params.get("issue_type"),
                issue_category=filter_params.get("issue_category"),
                issue_status=filter_params.get("issue_status"),
                keyword=filter_params.get("keyword"),
                created_at_start=filter_params.get("created_at_start"),
                created_at_end=filter_params.get("created_at_end"),
            )
            where = stmt.whereclause
            total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
            rows = db.execute(stmt.order_by(QmMarketOnlineIssue.created_at.desc()).limit(500)).scalars().all()
            records = [MarketOnlineIssueOut.model_validate(row).model_dump(mode="json") for row in rows]
            base_count = select(QmMarketOnlineIssue.severity, func.count()).group_by(QmMarketOnlineIssue.severity)
            base_count_proj = select(QmMarketOnlineIssue.project_name, func.count()).group_by(QmMarketOnlineIssue.project_name)
            base_count_type = select(QmMarketOnlineIssue.issue_type, func.count()).group_by(QmMarketOnlineIssue.issue_type)
            base_count_status = select(QmMarketOnlineIssue.issue_status, func.count()).group_by(QmMarketOnlineIssue.issue_status)
            if where is not None:
                base_count = base_count.where(where)
                base_count_proj = base_count_proj.where(where)
                base_count_type = base_count_type.where(where)
                base_count_status = base_count_status.where(where)
            by_severity = {row[0]: row[1] for row in db.execute(base_count).all()}
            by_project = {row[0]: row[1] for row in db.execute(base_count_proj).all()}
            by_type = {row[0]: row[1] for row in db.execute(base_count_type).all()}
            by_status = {row[0]: row[1] for row in db.execute(base_count_status).all()}
            return {
                "total": total,
                "by_severity": by_severity,
                "by_project": by_project,
                "by_type": by_type,
                "by_status": by_status,
                "records": records,
            }
        else:
            total = db.query(QmMarketOnlineIssue).filter(QmMarketOnlineIssue.deleted_flag == 0).count()
            by_severity = {}
            for row in db.query(QmMarketOnlineIssue.severity, func.count()).filter(QmMarketOnlineIssue.deleted_flag == 0).group_by(QmMarketOnlineIssue.severity).all():
                by_severity[row[0]] = row[1]
            by_project = {}
            for row in db.query(QmMarketOnlineIssue.project_name, func.count()).filter(QmMarketOnlineIssue.deleted_flag == 0).group_by(QmMarketOnlineIssue.project_name).all():
                by_project[row[0]] = row[1]
            by_type = {}
            for row in db.query(QmMarketOnlineIssue.issue_type, func.count()).filter(QmMarketOnlineIssue.deleted_flag == 0).group_by(QmMarketOnlineIssue.issue_type).all():
                by_type[row[0]] = row[1]
            by_status = {}
            for row in db.query(QmMarketOnlineIssue.issue_status, func.count()).filter(QmMarketOnlineIssue.deleted_flag == 0).group_by(QmMarketOnlineIssue.issue_status).all():
                by_status[row[0]] = row[1]
            return {
                "total": total,
                "by_severity": by_severity,
                "by_project": by_project,
                "by_type": by_type,
                "by_status": by_status,
            }
    finally:
        db.close()


def _collect_market_offline_data():
    """采集市场线下反馈数据。"""
    db = SessionLocal()
    try:
        total = db.query(QmMarketOfflineIssue).filter(QmMarketOfflineIssue.deleted_flag == 0).count()
        by_domain = {}
        for row in db.query(QmMarketOfflineIssue.domain_name, func.count()).filter(QmMarketOfflineIssue.deleted_flag == 0).group_by(QmMarketOfflineIssue.domain_name).all():
            by_domain[row[0]] = row[1]
        by_product = {}
        for row in db.query(QmMarketOfflineIssue.product_name, func.count()).filter(QmMarketOfflineIssue.deleted_flag == 0).group_by(QmMarketOfflineIssue.product_name).all():
            by_product[row[0]] = row[1]
        by_status = {}
        for row in db.query(QmMarketOfflineIssue.progress_status, func.count()).filter(QmMarketOfflineIssue.deleted_flag == 0).group_by(QmMarketOfflineIssue.progress_status).all():
            by_status[row[0]] = row[1]
        return {
            "total": total,
            "by_domain": by_domain,
            "by_product": by_product,
            "by_status": by_status,
        }
    finally:
        db.close()


def _collect_audit_data():
    """采集审计数据。"""
    db = SessionLocal()
    try:
        total = db.query(QmAuditIssue).filter(QmAuditIssue.deleted_flag == 0).count()
        by_status = {}
        for row in db.query(QmAuditIssue.issue_status, func.count()).filter(QmAuditIssue.deleted_flag == 0).group_by(QmAuditIssue.issue_status).all():
            by_status[row[0]] = row[1]
        return {
            "total": total,
            "by_status": by_status,
        }
    finally:
        db.close()


_COLLECTORS = {
    "dashboard": _collect_dashboard_data,
    "defect": _collect_defect_data,
    "projectManagement": _collect_project_data,
    "release": _collect_release_data,
    "marketOnline": _collect_market_online_data,
    "marketOffline": _collect_market_offline_data,
    "audit": _collect_audit_data,
}


def _call_single_ai(api_url, api_key, model, user_prompt):
    """调用单个 AI 网关。"""
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 1500,
    }
    resp = httpx.post(api_url, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]


def _call_ai_api(user_prompt):
    """调用 AI 网关 API，主网关失败时自动切换备用网关。"""
    errors = []

    # 主网关
    if settings.ai_api_url and settings.ai_api_key:
        try:
            content = _call_single_ai(settings.ai_api_url, settings.ai_api_key, settings.ai_model, user_prompt)
            match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
            if match:
                content = match.group(1)
            return content.strip()
        except Exception as e:
            logger.warning("主 AI 网关调用失败: %s", e)
            errors.append(f"主网关: {e}")

    # 备用网关
    if settings.ai2_api_url and settings.ai2_api_key:
        try:
            model = settings.ai2_model or settings.ai_model
            content = _call_single_ai(settings.ai2_api_url, settings.ai2_api_key, model, user_prompt)
            match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
            if match:
                content = match.group(1)
            return content.strip()
        except Exception as e:
            logger.warning("备用 AI 网关调用失败: %s", e)
            errors.append(f"备用网关: {e}")

    raise ValueError(f"所有 AI 网关均不可用: {'; '.join(errors)}" if errors else "AI API 未配置")


def analyze(module_key, filters=None, filter_params=None):
    """执行 AI 质量分析。"""
    module_name = MODULE_NAMES.get(module_key, module_key)

    collector = _COLLECTORS.get(module_key)
    if collector and filter_params and module_key in ("marketOnline", "defect", "projectManagement"):
        data = collector(filter_params=filter_params)
    else:
        data = collector() if collector else {}

    filter_summary = ""
    if filter_params:
        parts = [f"{k}={v}" for k, v in filter_params.items() if v]
        filter_summary = "；".join(parts)
    elif filters:
        filter_summary = "；".join([f"{f.get('label', '')}={f.get('value', '')}" for f in filters if f.get('value')])

    records = data.pop("records", None)
    data_json = json.dumps(data, ensure_ascii=False, indent=2)

    record_section = ""
    if records:
        display = records[:200]
        record_section = f"\n筛选后的工单明细（共 {len(records)} 条，展示前 {len(display)} 条）：\n{json.dumps(display, ensure_ascii=False, indent=2)}"

    user_prompt = f"""请分析以下【{module_name}】模块的质量数据：

统计数据：
{data_json}
{record_section}
{"筛选条件：" + filter_summary if filter_summary else ""}

请基于以上筛选后的数据给出质量分析报告。重点关注筛选结果中的问题分布、高频类型和需要优先关注的工单。"""

    try:
        raw = _call_ai_api(user_prompt)

        if "<think>" in raw:
            raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

        result = json.loads(raw)
        result["updatedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        result["filterSummary"] = filter_summary
        result["moduleKey"] = module_key
        result["dataDriven"] = True
        return result

    except json.JSONDecodeError as e:
        logger.error("AI 返回内容解析失败: %s", e)
        return {
            "summary": "AI 分析结果解析失败，请稍后重试",
            "level": "未知",
            "tags": [module_name],
            "bullets": [f"JSON 解析错误: {str(e)}"],
            "suggestions": ["请稍后重试或联系管理员"],
            "updatedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "filterSummary": filter_summary,
            "moduleKey": module_key,
            "dataDriven": False,
        }

    except Exception as e:
        logger.error("AI 分析异常: %s", e)
        return {
            "summary": f"AI 分析失败: {str(e)}",
            "level": "未知",
            "tags": [module_name],
            "bullets": [str(e)],
            "suggestions": ["请检查 AI 网关配置或稍后重试"],
            "updatedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "filterSummary": filter_summary,
            "moduleKey": module_key,
            "dataDriven": False,
        }
