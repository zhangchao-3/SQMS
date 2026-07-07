"""首页总览 Schema。"""

from pydantic import BaseModel, Field
from typing import Optional


class DashboardOverview(BaseModel):
    """首页总览聚合数据。"""

    # 顶部统计卡片
    total_projects: int = Field(..., description="项目总数")
    active_projects: int = Field(..., description="进行中项目数")
    overdue_items: int = Field(..., description="超期完成工作项数")
    monthly_releases: int = Field(..., description="本月发版次数")

    # 产品质量活跃度（按产品）
    product_trend: list[dict] = Field(..., description="各产品活跃度")

    # 重点指标达成率
    defect_close_rate: float = Field(..., description="缺陷关闭率%")
    ontime_release_rate: float = Field(..., description="按期发版率%")
    req_ontime_rate: float = Field(..., description="需求准时交付率%")
    audit_close_rate: float = Field(..., description="审计闭环完成率%")

    # 跨产品重点统计明细
    product_summary: list[dict] = Field(..., description="各产品汇总行")

    class Config:
        from_attributes = True
