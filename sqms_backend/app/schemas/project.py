"""项目管理请求/响应 Schema。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


# --------------------------- 项目 ---------------------------

class ProjectOut(BaseModel):
    """项目响应体。"""

    project_id: int
    project_code: str
    project_name: str
    product_name: str
    folder_name: Optional[str] = None
    project_status: str
    owner_name: Optional[str] = None
    start_date: Optional[date] = None
    planned_end_date: Optional[date] = None
    actual_end_date: Optional[date] = None
    risk_level: str = "MEDIUM"
    summary: Optional[str] = None
    created_by: str = "system"
    created_at: datetime
    updated_by: str = "system"
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectPage(BaseModel):
    """项目分页响应。"""

    total: int
    page: int
    page_size: int
    list: list[ProjectOut]


class ProjectListOut(BaseModel):
    """项目列表（不分页，供下拉选择用）。"""

    project_id: int
    project_code: str
    project_name: str
    product_name: str

    model_config = {"from_attributes": True}


# --------------------------- 工作项 ---------------------------

class WorkItemOut(BaseModel):
    """工作项响应体。"""

    item_id: int
    item_code: Optional[str] = None
    project_id: int
    project_name: str
    folder_name: Optional[str] = None
    item_type: str
    item_title: str
    item_status: str
    owner_name: Optional[str] = None
    sprint_name: Optional[str] = None
    parent_work_item: Optional[str] = None
    priority_name: Optional[str] = None
    version_name: Optional[str] = None
    work_source: Optional[str] = None
    start_time: Optional[datetime] = None
    planned_finish_time: Optional[datetime] = None
    actual_finish_time: Optional[datetime] = None
    registered_workload: Optional[str] = None
    is_temp_task: int = 0
    progress_desc: Optional[str] = None
    risk_desc: Optional[str] = None
    source_system: str = "PingCode"
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WorkItemPage(BaseModel):
    """工作项分页响应。"""

    total: int
    page: int
    page_size: int
    list: list[WorkItemOut]


class WorkItemStats(BaseModel):
    """工作项统计 — 用于卡片与图表。"""

    total_count: int
    by_status: list[dict]
    by_owner: list[dict]
    by_type: list[dict]
    by_work_source: list[dict]
    temp_task_workload_by_owner: list[dict]
    overdue_total_count: int
    overdue_work_items_by_owner: list[dict]
    monthly_workload_by_owner: list[dict] = []
