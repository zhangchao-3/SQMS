# -*- coding: utf-8 -*-
"""AI analysis API routes."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from app.core.security import get_current_user
from app.services import ai_service

router = APIRouter(prefix="/api/ai", tags=["AI Analysis"])


class FilterItem(BaseModel):
    label: str = ""
    value: str = ""


class AiAnalysisRequest(BaseModel):
    module_key: str
    filters: list[FilterItem] = []
    filter_params: dict | None = None


@router.post("/analysis")
def api_ai_analysis(
    body: AiAnalysisRequest,
    _current_user: dict = Depends(get_current_user),
):
    """AI quality analysis endpoint."""
    filters = [f.model_dump() for f in body.filters]
    return ai_service.analyze(body.module_key, filters=filters, filter_params=body.filter_params)


@router.get("/analysis/{module_key}")
def api_ai_analysis_get(
    module_key: str,
    project_name: str | None = Query(None),
    severity: str | None = Query(None),
    defect_status: str | None = Query(None),
    _current_user: dict = Depends(get_current_user),
):
    """AI quality analysis via GET."""
    filters = []
    if project_name:
        filters.append({"label": "Project", "value": project_name})
    if severity:
        filters.append({"label": "Severity", "value": severity})
    if defect_status:
        filters.append({"label": "Status", "value": defect_status})
    return ai_service.analyze(module_key, filters=filters)
