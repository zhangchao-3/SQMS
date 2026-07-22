# -*- coding: utf-8 -*-
"""系统管理 API 路由。"""

import os
import signal
import subprocess
import sys
import threading
from datetime import datetime

from fastapi import APIRouter, Depends

from app.core.security import get_current_user

router = APIRouter(prefix="/api/system", tags=["系统管理"])

_start_time = datetime.now()
_restart_pending = False


def _restart_server():
    """后台线程：延迟重启 uvicorn 服务。"""

    import time
    time.sleep(2)

    pid = os.getpid()
    python_exe = sys.executable
    work_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    subprocess.Popen(
        [python_exe, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd=work_dir,
        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
    )

    time.sleep(1)
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        pass


@router.get("/restart")
def api_restart(
    _current_user: dict = Depends(get_current_user),
):
    """重启后端服务。"""
    global _restart_pending
    if _restart_pending:
        return {"success": False, "message": "重启已在进行中"}
    _restart_pending = True

    t = threading.Thread(target=_restart_server, daemon=True)
    t.start()

    return {"success": True, "message": "系统正在重启，请稍候刷新页面"}


@router.get("/status")
def api_system_status(
    _current_user: dict = Depends(get_current_user),
):
    """获取系统运行状态。"""
    uptime = datetime.now() - _start_time
    hours = int(uptime.total_seconds() // 3600)
    minutes = int((uptime.total_seconds() % 3600) // 60)
    return {
        "status": "running",
        "uptime": f"{hours}小时{minutes}分钟",
        "start_time": _start_time.strftime("%Y-%m-%d %H:%M:%S"),
    }


@router.get("/scheduler/status")
def api_scheduler_status(
    _current_user: dict = Depends(get_current_user),
):
    """获取每日自动同步调度器状态。"""
    from app.core.scheduler import get_scheduler_status
    return get_scheduler_status()


@router.post("/scheduler/sync-now")
def api_scheduler_sync_now(
    _current_user: dict = Depends(get_current_user),
):
    """立即手动触发一次 PingCode 全量同步。"""
    import threading as _t
    from app.core.scheduler import _do_sync, _sync_running

    if _sync_running:
        return {"success": False, "message": "同步正在进行中，请稍后重试"}

    _t.Thread(target=_do_sync, daemon=True).start()
    return {"success": True, "message": "已触发全量同步，后台执行中"}
