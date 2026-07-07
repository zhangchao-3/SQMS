"""市场问题请求/响应 Schema。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class MarketOnlineIssueOut(BaseModel):
    issue_id: int
    issue_code: Optional[str] = None
    issue_title: str
    product_name: str
    project_name: str
    issue_type: str
    severity: str
    found_version: Optional[str] = None
    issue_category: Optional[str] = None
    creator_name: Optional[str] = None
    owner_name: Optional[str] = None
    expect_close_at: Optional[date] = None
    closed_at: Optional[date] = None
    issue_status: str
    remark: Optional[str] = None
    source_system: str
    created_at: datetime
    test_smoke_result: Optional[str] = None
    dev_smoke_result: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class MarketOnlineIssuePage(BaseModel):
    total: int
    page: int
    page_size: int
    list: list[MarketOnlineIssueOut]


class MarketOnlineIssueStats(BaseModel):
    total_count: int
    by_severity: list[dict]
    by_type: list[dict]
    by_project: list[dict]
    by_status: list[dict]


class MarketOfflineAttachmentOut(BaseModel):
    attachment_id: int
    offline_issue_id: int
    file_name: str
    file_type: Optional[str] = None
    file_size_kb: Optional[int] = None
    file_path: Optional[str] = None
    uploader_name: Optional[str] = None
    uploaded_at: datetime
    upload_status: str

    model_config = {"from_attributes": True}


class MarketOfflineIssueOut(BaseModel):
    offline_issue_id: int
    device_sn: Optional[str] = None
    controller_sn: Optional[str] = None
    feedback_date: Optional[date] = None
    reporter_name: Optional[str] = None
    region_name: Optional[str] = None
    product_name: Optional[str] = None
    project_name: Optional[str] = None
    domain_name: Optional[str] = None
    issue_desc: Optional[str] = None
    root_cause: Optional[str] = None
    progress_status: Optional[str] = None
    progress_detail: Optional[str] = None
    remark: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class MarketOfflineIssueDetailOut(MarketOfflineIssueOut):
    attachments: list[MarketOfflineAttachmentOut] = Field(default_factory=list)


class MarketOfflineIssueCreate(BaseModel):
    device_sn: Optional[str] = None
    controller_sn: Optional[str] = None
    feedback_date: Optional[date] = None
    reporter_name: Optional[str] = None
    region_name: Optional[str] = None
    product_name: Optional[str] = None
    project_name: Optional[str] = None
    domain_name: Optional[str] = None
    issue_desc: Optional[str] = None
    root_cause: Optional[str] = None
    progress_status: Optional[str] = None
    progress_detail: Optional[str] = None
    remark: Optional[str] = None


class MarketOfflineIssueUpdate(BaseModel):
    device_sn: Optional[str] = Field(None, max_length=100)
    controller_sn: Optional[str] = Field(None, max_length=100)
    feedback_date: Optional[date] = None
    reporter_name: Optional[str] = Field(None, max_length=50)
    region_name: Optional[str] = Field(None, max_length=50)
    product_name: Optional[str] = Field(None, max_length=50)
    project_name: Optional[str] = Field(None, max_length=100)
    domain_name: Optional[str] = Field(None, max_length=50)
    issue_desc: Optional[str] = None
    root_cause: Optional[str] = Field(None, max_length=500)
    progress_status: Optional[str] = Field(None, max_length=30)
    progress_detail: Optional[str] = Field(None, max_length=500)
    remark: Optional[str] = Field(None, max_length=500)


class MarketOfflineIssuePage(BaseModel):
    total: int
    page: int
    page_size: int
    list: list[MarketOfflineIssueOut]


class MarketOfflineIssueStats(BaseModel):
    total_count: int
    by_progress: list[dict]
    by_product: list[dict]
    by_project: list[dict]
    by_domain: list[dict]
