"""应用启动入口。"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.routing import Mount

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging_middleware import RequestLoggingMiddleware

settings = get_settings()


def _setup_logging() -> None:
    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    for name in ("sqms", "sqms.access"):
        lg = logging.getLogger(name)
        lg.setLevel(logging.DEBUG if settings.app_debug else logging.INFO)
        if not lg.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(fmt)
            lg.addHandler(handler)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(_: FastAPI):
    _setup_logging()
    from app.core.scheduler import start_scheduler, stop_scheduler
    start_scheduler(hour=2, minute=0)
    yield
    stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

# ---- 全局中间件（执行顺序 = 注册顺序的逆序） ----
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- 全局异常处理 ----
register_exception_handlers(app)

# ---- 路由注册 ----
app.include_router(api_router)

# ---- 前端静态文件托管（生产模式） ----
_STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static")
if os.path.isdir(_STATIC_DIR):
    _INDEX_HTML = os.path.join(_STATIC_DIR, "index.html")

    app.mount("/assets", StaticFiles(directory=os.path.join(_STATIC_DIR, "assets")), name="static-assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = os.path.join(_STATIC_DIR, full_path)
        if full_path and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(_INDEX_HTML)
