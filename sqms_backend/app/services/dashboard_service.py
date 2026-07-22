"""首页总览聚合服务 — 跨模块汇总各维度指标。"""

from datetime import date, datetime
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.project import QmProject, QmWorkItemSnapshot
from app.models.defect import QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas

_ALL_DEFECT_MODELS = [QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas]
from app.models.release import QmReleaseRecord
from app.models.audit import QmAuditIssue
from app.models.market import QmMarketOnlineIssue

# 缺陷统计口径：与“研发缺陷中心”默认展示保持一致
_DEFECT_INCLUDED_STATUSES = [
    "创建待审核",
    "修改中",
    "重复打开",
    "PQA审核",
    "挂起待解决",
    "回归测试中",
    "修改中（回归不通过）",
    "挂起不解决",
    "回归测试通过关闭",
]
# 缺陷关闭状态列表（PingCode 中的关闭态）
_DEFECT_CLOSED_STATUSES = ["回归测试通过关闭", "挂起不解决"]
_PROJECT_GROUP_MAP = {
    "运营平台": ["运营平台", "运营平台-新"],
    "CGBAS商业版": ["CGBAS商业版", "CGBAS商业版-新"],
    "SWAS星基项目": ["SWAS星基项目-新", "SWAS星基敏捷项目"],
    "SWAS自运营维护项目": ["SWAS自运营维护项目", "SWAS自运营维护项目-新"],
}

# 发版表项目名映射（发版表用的是不同项目名）
_RELEASE_PROJECT_MAP = {
    "运营平台": ["运营平台"],
    "CGBAS商业版": ["CGBASPro"],
    "SWAS星基项目": ["PointSky"],
    "SWAS自运营维护项目": ["PointNet国内自运营", "PointNet海外自运营"],
}

# 市场线上反馈问题所属项目名映射（归并到首页四大项目）
_MARKET_ONLINE_PROJECT_MAP = {
    "运营平台": ["运营平台"],
    "CGBAS商业版": ["CGBAS商业版", "CGBASPro"],
    "SWAS星基项目": ["PointSky"],
    "SWAS自运营维护项目": ["SWAS自运营维护项目", "PointNet", "监测自运营"],
}

# 市场线上反馈问题统计口径：首页“市场线上反馈问题数量”
# - 类型：RDM问题
# - 问题类型：功能问题 / 性能问题 / 算法问题 / 数据运维类 / 环境部署类
# - 状态排除：关闭（非问题）
_MARKET_ONLINE_INCLUDED_ISSUE_TYPE = "RDM问题"
_MARKET_ONLINE_INCLUDED_CATEGORIES = [
    "功能问题",
    "性能问题",
    "算法问题",
    "数据运维类",
    "环境部署类",
]
_MARKET_ONLINE_EXCLUDED_STATUSES = ["关闭（非问题）"]


def get_dashboard_overview(db: Session, month: Optional[str] = None) -> dict:
    """计算首页总览全部指标，返回单层 dict。

    month 格式：YYYY-MM，默认当前月份。所有指标均按该月份筛选。
    """

    today = date.today()
    target_month = month or today.strftime("%Y-%m")

    # ---- 月份条件构造 ----
    month_work_filter = func.date_format(QmWorkItemSnapshot.created_at, "%Y-%m") == target_month
    month_defect_filters = [func.date_format(m.created_at, "%Y-%m") == target_month for m in _ALL_DEFECT_MODELS]
    month_audit_filter = func.date_format(QmAuditIssue.created_at, "%Y-%m") == target_month
    month_release_filter = func.date_format(QmReleaseRecord.release_date, "%Y-%m") == target_month
    month_market_online_filter = func.date_format(QmMarketOnlineIssue.created_at, "%Y-%m") == target_month

    # ---- 1. 顶部统计卡片 ----
    total_projects = db.query(QmProject).filter(QmProject.deleted_flag == 0).count()
    active_projects = (
        db.query(QmProject)
        .filter(QmProject.deleted_flag == 0, QmProject.project_status == "IN_PROGRESS")
        .count()
    )

    # 工作项（当月）
    work_total = db.query(QmWorkItemSnapshot).filter(QmWorkItemSnapshot.deleted_flag == 0, month_work_filter).count()
    work_done = db.query(QmWorkItemSnapshot).filter(
        QmWorkItemSnapshot.deleted_flag == 0, QmWorkItemSnapshot.item_status == "已完成", month_work_filter
    ).count()
    work_active = db.query(QmWorkItemSnapshot).filter(
        QmWorkItemSnapshot.deleted_flag == 0, QmWorkItemSnapshot.item_status == "进行中", month_work_filter
    ).count()

    # 缺陷（当月，统计口径与“研发缺陷中心”默认展示一致）
    defect_total_all = sum(
        db.query(m).filter(m.deleted_flag == 0, m.defect_status.in_(_DEFECT_INCLUDED_STATUSES), month_defect_filters[i]).count()
        for i, m in enumerate(_ALL_DEFECT_MODELS)
    )
    defect_closed_all = sum(
        db.query(m).filter(m.deleted_flag == 0, m.defect_status.in_(_DEFECT_CLOSED_STATUSES), month_defect_filters[i]).count()
        for i, m in enumerate(_ALL_DEFECT_MODELS)
    )
    defect_critical_all = sum(
        db.query(m).filter(m.deleted_flag == 0, m.defect_status.in_(_DEFECT_INCLUDED_STATUSES), m.severity.in_(["致命", "严重"]), month_defect_filters[i]).count()
        for i, m in enumerate(_ALL_DEFECT_MODELS)
    )

    # 本月发版
    monthly_releases = (
        db.query(QmReleaseRecord)
        .filter(QmReleaseRecord.deleted_flag == 0, month_release_filter)
        .count()
    )
    monthly_releases_ok = (
        db.query(QmReleaseRecord)
        .filter(QmReleaseRecord.deleted_flag == 0, month_release_filter, QmReleaseRecord.is_success == "是")
        .count()
    )

    # 审计问题（当月）
    audit_total = db.query(QmAuditIssue).filter(QmAuditIssue.deleted_flag == 0, month_audit_filter).count()
    audit_closed = db.query(QmAuditIssue).filter(
        QmAuditIssue.deleted_flag == 0, QmAuditIssue.issue_status == "已关闭", month_audit_filter
    ).count()

    # ---- 2. 工作项状态分布（当月）----
    work_status_rows = db.execute(
        select(QmWorkItemSnapshot.item_status, func.count())
        .where(QmWorkItemSnapshot.deleted_flag == 0, month_work_filter)
        .group_by(QmWorkItemSnapshot.item_status)
    ).all()
    work_by_status = [{"name": r[0], "count": r[1]} for r in work_status_rows]

    # ---- 3. 缺陷严重性分布（当月，统计口径与“研发缺陷中心”默认展示一致）----
    severity_rows = []
    for i, m in enumerate(_ALL_DEFECT_MODELS):
        rows = db.execute(
            select(m.severity, func.count()).where(m.deleted_flag == 0, m.defect_status.in_(_DEFECT_INCLUDED_STATUSES), month_defect_filters[i]).group_by(m.severity)
        ).all()
        severity_rows.extend(rows)
    severity_map = {}
    for name, count in severity_rows:
        severity_map[name] = severity_map.get(name, 0) + count
    defect_by_severity = [{"name": k, "count": v} for k, v in severity_map.items()]

    # ---- 4. 各项目质量概览（当月）----
    project_summary = []
    for group_name, project_names in _PROJECT_GROUP_MAP.items():
        # 工作项（当月）
        wi_total = db.query(QmWorkItemSnapshot).filter(
            QmWorkItemSnapshot.deleted_flag == 0,
            QmWorkItemSnapshot.project_name.in_(project_names),
            month_work_filter,
        ).count()
        wi_done = db.query(QmWorkItemSnapshot).filter(
            QmWorkItemSnapshot.deleted_flag == 0,
            QmWorkItemSnapshot.project_name.in_(project_names),
            QmWorkItemSnapshot.item_status == "已完成",
            month_work_filter,
        ).count()
        wi_overdue = db.query(QmWorkItemSnapshot).filter(
            QmWorkItemSnapshot.deleted_flag == 0,
            QmWorkItemSnapshot.project_name.in_(project_names),
            QmWorkItemSnapshot.actual_finish_time.isnot(None),
            QmWorkItemSnapshot.planned_finish_time.isnot(None),
            QmWorkItemSnapshot.actual_finish_time > QmWorkItemSnapshot.planned_finish_time,
            month_work_filter,
        ).count()

        # 缺陷（当月，统计口径与“研发缺陷中心”默认展示一致）
        d_total = sum(
            db.query(m).filter(m.deleted_flag == 0, m.project_name.in_(project_names), m.defect_status.in_(_DEFECT_INCLUDED_STATUSES), month_defect_filters[i]).count()
            for i, m in enumerate(_ALL_DEFECT_MODELS)
        )
        d_closed = sum(
            db.query(m).filter(
                m.deleted_flag == 0, m.project_name.in_(project_names), m.defect_status.in_(_DEFECT_CLOSED_STATUSES), month_defect_filters[i]
            ).count()
            for i, m in enumerate(_ALL_DEFECT_MODELS)
        )
        d_critical = sum(
            db.query(m).filter(
                m.deleted_flag == 0, m.project_name.in_(project_names), m.defect_status.in_(_DEFECT_INCLUDED_STATUSES), m.severity.in_(["致命", "严重"]), month_defect_filters[i]
            ).count()
            for i, m in enumerate(_ALL_DEFECT_MODELS)
        )

        # 发版（当月）
        release_project_names = _RELEASE_PROJECT_MAP.get(group_name, project_names)
        rel_total = db.query(QmReleaseRecord).filter(
            QmReleaseRecord.deleted_flag == 0,
            QmReleaseRecord.project_name.in_(release_project_names),
            month_release_filter,
        ).count()
        rel_ok = db.query(QmReleaseRecord).filter(
            QmReleaseRecord.deleted_flag == 0,
            QmReleaseRecord.project_name.in_(release_project_names),
            QmReleaseRecord.is_success == "是",
            month_release_filter,
        ).count()

        # 市场线上反馈问题（当月）
        market_project_names = _MARKET_ONLINE_PROJECT_MAP.get(group_name, project_names)
        market_online_count = db.query(QmMarketOnlineIssue).filter(
            QmMarketOnlineIssue.deleted_flag == 0,
            QmMarketOnlineIssue.project_name.in_(market_project_names),
            QmMarketOnlineIssue.issue_type == _MARKET_ONLINE_INCLUDED_ISSUE_TYPE,
            QmMarketOnlineIssue.issue_category.in_(_MARKET_ONLINE_INCLUDED_CATEGORIES),
            QmMarketOnlineIssue.issue_status.notin_(_MARKET_ONLINE_EXCLUDED_STATUSES),
            month_market_online_filter,
        ).count()

        close_rate = round(d_closed / d_total * 100, 1) if d_total else 0
        completion_rate = round(wi_done / wi_total * 100, 1) if wi_total else 0

        project_summary.append({
            "name": group_name,
            "work_total": wi_total,
            "work_done": wi_done,
            "work_overdue": wi_overdue,
            "completion_rate": completion_rate,
            "defect_total": d_total,
            "defect_closed": d_closed,
            "defect_critical": d_critical,
            "defect_close_rate": close_rate,
            "release_total": rel_total,
            "release_success": rel_ok,
            "market_online_count": market_online_count,
        })

    return {
        "total_projects": total_projects,
        "active_projects": active_projects,
        "work_total": work_total,
        "work_done": work_done,
        "work_active": work_active,
        "defect_total": defect_total_all,
        "defect_closed": defect_closed_all,
        "defect_critical": defect_critical_all,
        "monthly_releases": monthly_releases,
        "monthly_releases_ok": monthly_releases_ok,
        "audit_total": audit_total,
        "audit_closed": audit_closed,
        "work_by_status": work_by_status,
        "defect_by_severity": defect_by_severity,
        "project_summary": project_summary,
    }
