"""月报 / 季报 / 年报 HTML 报告生成 API（按需生成，调用报告脚本）。"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.core.security import get_current_user
from app.schemas.report import ReportGenerateRequest
from app.services.report_script_service import generate_report

router = APIRouter(prefix="/api/report", tags=["质量报告"])


@router.post("/generate")
def api_report_generate(
    body: ReportGenerateRequest,
    _current_user: dict = Depends(get_current_user),
):
    """按需生成 HTML 报告。

    请求体：
      - 月报：{ report_type: 'month', month: '2026-06' }
      - 季报：{ report_type: 'quarter', year: 2026, quarter: 2 }
      - 年报：{ report_type: 'year', year: 2026 }

    返回：{ html, filename, months, report_type, period_label, period_range }
    """
    try:
        html, filename, months, period_label, period_range = generate_report(
            report_type=body.report_type,
            month=body.month,
            year=body.year,
            quarter=body.quarter,
        )
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"报告生成失败: {e}")
    return {
        "html": html,
        "filename": filename,
        "months": months,
        "report_type": body.report_type,
        "period_label": period_label,
        "period_range": period_range,
    }


@router.get("/download/{month}")
def api_report_download(
    month: str,
    _current_user: dict = Depends(get_current_user),
):
    """直接下载指定月份的月报 HTML 文件。"""
    try:
        html, filename, _, _, _ = generate_report(report_type="month", month=month)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"报告生成失败: {e}")
    return Response(
        content=html,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
