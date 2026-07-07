"""请求日志中间件。

记录每次 HTTP 请求的核心信息：
- 方法、路径、状态码
- 处理耗时（毫秒）
- 客户端 IP
"""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("sqms.access")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """记录请求方法、路径、耗时、状态码到 access logger。"""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        client_ip = request.headers.get("x-forwarded-for") or request.client.host if request.client else "-"

        logger.info(
            "%s %s → %s | %.0f ms | %s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            client_ip,
        )
        return response
