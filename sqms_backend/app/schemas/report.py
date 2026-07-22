"""月报 / 季报 / 年报（HTML 报告）生成请求 Schema。"""

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class ReportGenerateRequest(BaseModel):
    """按需生成 HTML 报告的请求体。"""

    report_type: Literal["month", "quarter", "year"] = Field("month", description="报告类型：month | quarter | year")
    month: Optional[str] = Field(None, description="月报月份，格式 YYYY-MM")
    year: Optional[int] = Field(None, description="季度/年度所属年份，如 2026")
    quarter: Optional[int] = Field(None, description="季度值 1~4，仅季度报必填")

    @model_validator(mode="after")
    def validate_by_type(self):
        if self.report_type == "month":
            if not self.month:
                raise ValueError("月报模式必须传 month，格式 YYYY-MM")
        elif self.report_type == "quarter":
            if self.year is None:
                raise ValueError("季报模式必须传 year")
            if self.quarter not in (1, 2, 3, 4):
                raise ValueError("季报模式 quarter 只能是 1~4")
        elif self.report_type == "year":
            if self.year is None:
                raise ValueError("年报模式必须传 year")
        return self
