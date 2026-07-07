"""发版记录请求/响应 Schema。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class ReleaseRecordOut(BaseModel):
    """发版记录响应体。"""

    release_id: int
    serial_no: Optional[int] = None
    business_type: str
    project_name: str
    version_no: str
    version_desc: str
    version_type: str
    release_date: date
    is_success: str
    process_monitor: str
    created_by: str = "system"
    created_at: datetime
    updated_by: str = "system"
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReleaseRecordCreate(BaseModel):
    """新增发版记录。"""

    business_type: str
    project_name: str
    version_no: str
    version_desc: str
    version_type: str
    release_date: date
    is_success: str
    process_monitor: str


class ReleaseRecordUpdate(BaseModel):
    """编辑发版记录，所有字段可选。"""

    business_type: Optional[str] = None
    project_name: Optional[str] = None
    version_no: Optional[str] = None
    version_desc: Optional[str] = None
    version_type: Optional[str] = None
    release_date: Optional[date] = None
    is_success: Optional[str] = None
    process_monitor: Optional[str] = None


class ReleaseRecordPage(BaseModel):
    """分页响应。"""

    total: int
    page: int
    page_size: int
    list: list[ReleaseRecordOut]


class ReleaseStats(BaseModel):
    """发版统计概览。"""

    total_count: int
    success_count: int
    fail_count: int
    by_project: list[dict]
    by_month: list[dict]
