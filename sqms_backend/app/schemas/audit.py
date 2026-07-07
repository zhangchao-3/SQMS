"""审计与闭环请求/响应 Schema。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AuditAttachmentOut(BaseModel):
    attachment_id: int
    audit_issue_id: int
    file_name: str
    file_path: Optional[str] = None
    file_size_kb: Optional[int] = None
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class AuditIssueOut(BaseModel):
    audit_issue_id: int
    project_name: Optional[str] = None
    version_or_sprint: Optional[str] = None
    stage_name: Optional[str] = None
    issue_type: Optional[str] = None
    owner_name: Optional[str] = None
    expected_fix_date: Optional[date] = None
    issue_desc: Optional[str] = None
    issue_status: Optional[str] = None
    actual_fix_date: Optional[date] = None
    image_label: Optional[str] = None
    remark: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class AuditIssueDetailOut(AuditIssueOut):
    attachments: list[AuditAttachmentOut] = Field(default_factory=list)


class AuditIssueCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    project_name: Optional[str] = Field(None, max_length=100)
    version_or_sprint: Optional[str] = Field(None, max_length=100)
    stage_name: Optional[str] = Field(None, max_length=50)
    issue_type: Optional[str] = Field(None, max_length=50)
    owner_name: Optional[str] = Field(None, max_length=50)
    expected_fix_date: Optional[date] = None
    issue_desc: Optional[str] = None
    issue_status: Optional[str] = Field(None, max_length=30)
    actual_fix_date: Optional[date] = None
    image_label: Optional[str] = Field(None, max_length=1000)
    remark: Optional[str] = None

    @field_validator("expected_fix_date", "actual_fix_date", mode="before")
    @classmethod
    def _empty_str_to_none(cls, v):
        if v == "":
            return None
        return v


class AuditIssueUpdate(BaseModel):
    model_config = ConfigDict(extra="ignore")

    project_name: Optional[str] = Field(None, max_length=100)
    version_or_sprint: Optional[str] = Field(None, max_length=100)
    stage_name: Optional[str] = Field(None, max_length=50)
    issue_type: Optional[str] = Field(None, max_length=50)
    owner_name: Optional[str] = Field(None, max_length=50)
    expected_fix_date: Optional[date] = None
    issue_desc: Optional[str] = None
    issue_status: Optional[str] = Field(None, max_length=30)
    actual_fix_date: Optional[date] = None
    image_label: Optional[str] = Field(None, max_length=1000)
    remark: Optional[str] = Field(None, max_length=500)

    @field_validator("expected_fix_date", "actual_fix_date", mode="before")
    @classmethod
    def _empty_str_to_none(cls, v):
        if v == "":
            return None
        return v


class AuditIssuePage(BaseModel):
    total: int
    page: int
    page_size: int
    list: list[AuditIssueOut]


class AuditIssueStats(BaseModel):
    total_count: int
    by_status: list[dict]
    by_stage: list[dict]
    by_type: list[dict]
    by_owner: list[dict]
