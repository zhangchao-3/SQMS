"""研发缺陷请求/响应 Schema。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DefectOut(BaseModel):
    """缺陷响应体。"""

    defect_id: int
    defect_code: str
    title: str
    project_name: str
    product_name: str
    module_name: str
    owner_name: Optional[str] = None
    creator_name: Optional[str] = None
    severity: str
    defect_status: str
    source_system: str = "PingCode"
    created_at: datetime
    closed_at: Optional[datetime] = None
    description: Optional[str] = None
    root_cause: Optional[str] = None

    model_config = {"from_attributes": True}


class DefectPage(BaseModel):
    """分页响应。"""

    total: int
    page: int
    page_size: int
    list: list[DefectOut]


class DefectStats(BaseModel):
    """缺陷统计概览 — 用于卡片与图表。"""

    total_count: int
    by_severity: list[dict]
    by_module: list[dict]
    by_owner: list[dict]
    by_status: list[dict]
    by_creator: list[dict] = []
