"""统一业务异常类。

所有业务异常最终都会被全局 handler 转为统一响应格式：
{"code": <业务状态码>, "message": "...", "data": null}
"""


class BusinessException(Exception):
    """业务异常基类。

    Attributes:
        message: 面向用户的错误提示。
        status_code: HTTP 状态码，默认 400。
        code: 业务状态码，可用于前端区分不同错误场景。
    """

    def __init__(self, message: str, status_code: int = 400, code: int = 1) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(self.message)


class NotFoundException(BusinessException):
    """资源不存在（404）。"""

    def __init__(self, message: str = "请求的资源不存在") -> None:
        super().__init__(message=message, status_code=404, code=1001)


class UnauthorizedException(BusinessException):
    """未登录 / Token 无效（401）。"""

    def __init__(self, message: str = "请先登录") -> None:
        super().__init__(message=message, status_code=401, code=1002)


class ForbiddenException(BusinessException):
    """无权限访问（403）。"""

    def __init__(self, message: str = "无权限访问该资源") -> None:
        super().__init__(message=message, status_code=403, code=1003)


class BadRequestException(BusinessException):
    """请求参数有误（400）。"""

    def __init__(self, message: str = "请求参数有误") -> None:
        super().__init__(message=message, status_code=400, code=1004)


class ConflictException(BusinessException):
    """数据冲突，例如唯一键重复（409）。"""

    def __init__(self, message: str = "数据已存在，请勿重复提交") -> None:
        super().__init__(message=message, status_code=409, code=1005)
