"""月报模板与任务请求/响应 Schema。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TemplateBlockOut(BaseModel):
    block_id: int
    template_id: int
    block_name: str
    block_type: str
    display_order: int
    field_mapping_desc: Optional[str] = None
    completion_rate: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TemplateBlockPayload(BaseModel):
    block_name: str = Field(..., max_length=100)
    block_type: str = Field(..., max_length=50)
    display_order: int = Field(default=1, ge=1)
    field_mapping_desc: Optional[str] = Field(None, max_length=500)
    completion_rate: Optional[float] = Field(default=0, ge=0, le=100)


class TemplateVersionOut(BaseModel):
    template_id: int
    template_name: str
    template_version: str
    scope_desc: Optional[str] = None
    publish_status: str
    ai_block_desc: Optional[str] = None
    owner_name: Optional[str] = None
    published_at: Optional[datetime] = None
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TemplateVersionDetailOut(TemplateVersionOut):
    blocks: list[TemplateBlockOut] = Field(default_factory=list)


class TemplateVersionCreate(BaseModel):
    template_name: str = Field(..., max_length=150)
    template_version: str = Field(..., max_length=50)
    scope_desc: Optional[str] = Field(None, max_length=200)
    publish_status: str = Field(default="草稿", max_length=30)
    ai_block_desc: Optional[str] = Field(None, max_length=255)
    owner_name: Optional[str] = Field(None, max_length=50)
    published_at: Optional[datetime] = None
    description: Optional[str] = Field(None, max_length=500)
    blocks: list[TemplateBlockPayload] = Field(default_factory=list)


class TemplateVersionUpdate(BaseModel):
    template_name: Optional[str] = Field(None, max_length=150)
    template_version: Optional[str] = Field(None, max_length=50)
    scope_desc: Optional[str] = Field(None, max_length=200)
    publish_status: Optional[str] = Field(None, max_length=30)
    ai_block_desc: Optional[str] = Field(None, max_length=255)
    owner_name: Optional[str] = Field(None, max_length=50)
    published_at: Optional[datetime] = None
    description: Optional[str] = Field(None, max_length=500)
    blocks: Optional[list[TemplateBlockPayload]] = None


class TemplatePublishPayload(BaseModel):
    published_at: Optional[datetime] = None
    owner_name: Optional[str] = Field(None, max_length=50)


class TemplateVersionPage(BaseModel):
    total: int
    page: int
    page_size: int
    list: list[TemplateVersionOut]


class TemplateStats(BaseModel):
    total_count: int
    published_count: int
    draft_count: int
    by_status: list[dict]


class ReportTaskOut(BaseModel):
    report_task_id: int
    report_name: str
    report_month: str
    template_version: str
    task_status: str
    duration_desc: Optional[str] = None
    operator_name: Optional[str] = None
    output_file_path: Optional[str] = None
    fail_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ReportTaskCreate(BaseModel):
    report_name: str = Field(..., max_length=150)
    report_month: str = Field(..., max_length=7)
    template_version: str = Field(..., max_length=50)
    task_status: str = Field(default="待生成", max_length=30)
    duration_desc: Optional[str] = Field(None, max_length=50)
    operator_name: Optional[str] = Field(None, max_length=50)
    output_file_path: Optional[str] = Field(None, max_length=500)
    fail_reason: Optional[str] = Field(None, max_length=500)


class ReportTaskUpdate(BaseModel):
    report_name: Optional[str] = Field(None, max_length=150)
    report_month: Optional[str] = Field(None, max_length=7)
    template_version: Optional[str] = Field(None, max_length=50)
    task_status: Optional[str] = Field(None, max_length=30)
    duration_desc: Optional[str] = Field(None, max_length=50)
    operator_name: Optional[str] = Field(None, max_length=50)
    output_file_path: Optional[str] = Field(None, max_length=500)
    fail_reason: Optional[str] = Field(None, max_length=500)


class ReportTaskPage(BaseModel):
    total: int
    page: int
    page_size: int
    list: list[ReportTaskOut]


class ReportTaskStats(BaseModel):
    total_count: int
    by_status: list[dict]
    by_month: list[dict]
