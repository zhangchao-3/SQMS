"""发版记录 API 路由。"""

import io
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.schemas.release import ReleaseRecordCreate, ReleaseRecordUpdate
from app.services import release_service

router = APIRouter(prefix="/api/release", tags=["发版记录"])


@router.get("/list")
def api_release_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_name: str | None = Query(None),
    version_type: str | None = Query(None),
    release_month: str | None = Query(None, description="YYYY-MM"),
    release_date_start: str | None = Query(None, description="YYYY-MM-DD"),
    release_date_end: str | None = Query(None, description="YYYY-MM-DD"),
    year: int | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """分页查询发版记录。"""

    return release_service.list_releases(
        db,
        page=page,
        page_size=page_size,
        project_name=project_name,
        version_type=version_type,
        release_month=release_month,
        release_date_start=release_date_start,
        release_date_end=release_date_end,
        year=year,
    )


@router.get("/export")
def api_release_export(
    project_name: str | None = Query(None),
    version_type: str | None = Query(None),
    release_month: str | None = Query(None),
    release_date_start: str | None = Query(None),
    release_date_end: str | None = Query(None),
    year: int | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """导出 Excel 发版记录。"""
    excel_bytes = release_service.export_releases_to_excel(
        db, project_name=project_name, version_type=version_type, release_month=release_month, release_date_start=release_date_start, release_date_end=release_date_end, year=year,
    )
    return StreamingResponse(
        io.BytesIO(excel_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=release_records_{date.today().isoformat()}.xlsx"},
    )


@router.post("/import")
def api_release_import(
    file: UploadFile = File(...),
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """导入 Excel 发版记录。"""
    content = file.file.read()
    default_user = current_user.get("login_account", "system")
    return release_service.import_releases_from_excel(db, content, default_user=default_user)


@router.get("/stats/overview")
def api_release_stats(
    project_name: str | None = Query(None),
    version_type: str | None = Query(None),
    release_month: str | None = Query(None, description="YYYY-MM"),
    release_date_start: str | None = Query(None, description="YYYY-MM-DD"),
    release_date_end: str | None = Query(None, description="YYYY-MM-DD"),
    year: int | None = Query(None),
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """发版统计概览。"""

    return release_service.release_stats(db, project_name=project_name, version_type=version_type, release_month=release_month, release_date_start=release_date_start, release_date_end=release_date_end, year=year)


@router.get("/{release_id}")
def api_release_detail(
    release_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """获取单条发版记录。"""

    return release_service.get_release(db, release_id)


@router.post("/")
def api_release_create(
    payload: ReleaseRecordCreate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """新增发版记录。"""
    created_by = current_user.get("login_account", "system")
    try:
        return release_service.create_release(db, payload, created_by=created_by)
    except Exception as e:
        msg = str(e)
        raise HTTPException(status_code=500, detail=f"新增失败：{msg[:200]}")


@router.put("/{release_id}")
def api_release_update(
    release_id: int,
    payload: ReleaseRecordUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """编辑发版记录。"""
    updated_by = current_user.get("login_account", "system")
    try:
        return release_service.update_release(db, release_id, payload, updated_by=updated_by)
    except Exception as e:
        msg = str(e)
        if "Duplicate" in msg or "1062" in msg:
            raise HTTPException(status_code=400, detail="该项目已存在相同版本号的发版记录")
        raise HTTPException(status_code=500, detail=f"更新失败：{msg[:200]}")


@router.delete("/{release_id}")
def api_release_delete(
    release_id: int,
    db=Depends(get_db),
    _current_user: dict = Depends(get_current_user),
):
    """软删除发版记录。"""

    release_service.delete_release(db, release_id)
    return success_response(message="删除成功")
