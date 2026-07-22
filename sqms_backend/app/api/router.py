# -*- coding: utf-8 -*-
"""Router registration."""

from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.release import router as release_router
from app.api.defect import router as defect_router
from app.api.project import router as project_router
from app.api.dashboard import router as dashboard_router
from app.api.market import router as market_router
from app.api.audit import router as audit_router
from app.api.report import router as report_router
from app.api.ai import router as ai_router
from app.api.system import router as system_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(release_router)
api_router.include_router(defect_router)
api_router.include_router(project_router)
api_router.include_router(dashboard_router)
api_router.include_router(market_router)
api_router.include_router(audit_router)
api_router.include_router(report_router)
api_router.include_router(ai_router)
api_router.include_router(system_router)
