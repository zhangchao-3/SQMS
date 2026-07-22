"""每日自动同步 PingCode 数据的后台调度器。"""

import logging
import threading
import time
from datetime import datetime, timedelta

logger = logging.getLogger("sqms")

_scheduler_thread: threading.Thread | None = None
_stop_event = threading.Event()
_last_sync_result: dict = {}
_last_sync_time: str = ""
_sync_running = False


def get_scheduler_status() -> dict:
    return {
        "running": _scheduler_thread is not None and _scheduler_thread.is_alive(),
        "last_sync_time": _last_sync_time,
        "last_sync_result": _last_sync_result,
        "sync_in_progress": _sync_running,
    }


def _do_sync():
    """执行三个 PingCode 同步任务。"""
    global _last_sync_result, _last_sync_time, _sync_running
    _sync_running = True
    results = {}

    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        from app.services.defect_service import sync_defects_from_pingcode
        try:
            r = sync_defects_from_pingcode(db)
            results["defects"] = r
            logger.info("[定时同步] 缺陷数据同步完成: %s", r)
        except Exception as e:
            results["defects"] = {"error": str(e)}
            logger.error("[定时同步] 缺陷数据同步失败: %s", e)

        from app.services.market_service import sync_online_issues_from_pingcode
        try:
            r = sync_online_issues_from_pingcode(db)
            results["online_issues"] = r
            logger.info("[定时同步] 线上工单同步完成: %s", r)
        except Exception as e:
            results["online_issues"] = {"error": str(e)}
            logger.error("[定时同步] 线上工单同步失败: %s", e)

        from app.services.project_service import sync_workitems_from_pingcode
        try:
            r = sync_workitems_from_pingcode(db)
            results["work_items"] = r
            logger.info("[定时同步] 工作项快照同步完成: %s", r)
        except Exception as e:
            results["work_items"] = {"error": str(e)}
            logger.error("[定时同步] 工作项快照同步失败: %s", e)
    finally:
        db.close()
        _sync_running = False

    _last_sync_result = results
    _last_sync_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logger.info("[定时同步] 全部同步完成，结果: %s", results)


def _scheduler_loop(hour: int, minute: int):
    """后台线程：每天在指定时间执行同步。"""
    logger.info("[调度器] 已启动，每天 %02d:%02d 自动同步 PingCode 数据", hour, minute)

    while not _stop_event.is_set():
        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)

        wait_seconds = (target - now).total_seconds()
        logger.info("[调度器] 下次同步时间: %s（%.0f 秒后）", target.strftime("%Y-%m-%d %H:%M:%S"), wait_seconds)

        _stop_event.wait(wait_seconds)
        if _stop_event.is_set():
            break

        logger.info("[调度器] 开始执行每日同步...")
        try:
            _do_sync()
        except Exception as e:
            logger.error("[调度器] 同步异常: %s", e)


def start_scheduler(hour: int = 2, minute: int = 0):
    """启动后台调度线程。在 FastAPI lifespan 中调用。"""
    global _scheduler_thread
    if _scheduler_thread and _scheduler_thread.is_alive():
        logger.info("[调度器] 已在运行中，跳过重复启动")
        return

    _stop_event.clear()
    _scheduler_thread = threading.Thread(
        target=_scheduler_loop,
        args=(hour, minute),
        daemon=True,
        name="pingcode-daily-sync",
    )
    _scheduler_thread.start()
    logger.info("[调度器] 后台同步线程已启动")


def stop_scheduler():
    """停止后台调度线程。"""
    _stop_event.set()
    logger.info("[调度器] 已发送停止信号")
