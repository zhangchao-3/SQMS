"""全局异常处理注册。

将所有未捕获异常统一转为 {"code", "message", "data"} 格式，
确保前端总能拿到可预期的响应结构。
"""

import logging
from collections.abc import Callable

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import BusinessException

logger = logging.getLogger("sqms")
settings = get_settings()


def _build_error_response(code: int, message: str, *, detail: str | None = None) -> JSONResponse:
    """构造统一错误响应体。"""

    if settings.app_debug and detail:
        message = f"{message} (detail: {detail})"
    return JSONResponse(
        status_code=status.HTTP_200_OK if code < 500 else status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"code": code, "message": message, "data": None},
    )


def _business_exception_handler(request: Request, exc: BusinessException) -> JSONResponse:  # noqa: ARG001
    """业务异常 → 按预设的状态码和 code 返回。"""

    logger.warning("业务异常 | path=%s | code=%s | message=%s", request.url.path, exc.code, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


def _validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:  # noqa: ARG001
    """Pydantic 校验失败 → 提取首个错误信息。"""

    first_error = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(loc) for loc in first_error.get("loc", ["unknown"]))
    msg = first_error.get("msg", "参数校验失败")
    detail = f"{field}: {msg}"
    logger.warning("校验失败 | path=%s | detail=%s", request.url.path, detail)
    return _build_error_response(code=1004, message="参数校验失败", detail=detail)


def _generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:  # noqa: ARG001
    """兜底：未预期的服务端错误。"""

    logger.exception("未捕获异常 | path=%s | type=%s", request.url.path, type(exc).__name__)
    return _build_error_response(code=9999, message="服务器内部错误，请稍后重试", detail=str(exc))


def register_exception_handlers(app: FastAPI) -> None:
    """在 FastAPI 实例上挂载所有异常处理器。"""

    app.add_exception_handler(BusinessException, _business_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _generic_exception_handler)  # type: ignore[arg-type]
