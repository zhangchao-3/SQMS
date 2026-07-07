"""ORM 模型包，所有模型通过此 __init__ 统一导入，确保 Base.metadata 包含全部表。"""

from app.models.user import SysCaptchaRecord, SysLoginLog, SysRole, SysUser  # noqa: F401
from app.models.permission import SysPermission, SysRolePermission  # noqa: F401
from app.models.project import QmProject, QmWorkItemSnapshot  # noqa: F401
from app.models.defect import QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas  # noqa: F401
from app.models.release import QmReleaseRecord  # noqa: F401
from app.models.market import (  # noqa: F401
    QmMarketOfflineAttachment,
    QmMarketOfflineIssue,
    QmMarketOnlineIssue,
)
from app.models.audit import QmAuditAttachment, QmAuditIssue  # noqa: F401
from app.models.report import QmReportTask, QmTemplateBlock, QmTemplateVersion  # noqa: F401
