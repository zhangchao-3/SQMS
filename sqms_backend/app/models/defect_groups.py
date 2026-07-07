# -*- coding: utf-8 -*-
"""缺陷表分组映射：project_group → ORM model。"""

from app.models.defect import QmDefectOper, QmDefectCgbas, QmDefectStar, QmDefectSwas

# 前端 group key → (表中文名, ORM model, 包含的项目名称列表)
DEFECT_GROUP_MAP: dict[str, tuple[str, type, list[str]]] = {
    "oper": (
        "运营平台缺陷明细",
        QmDefectOper,
        ["运营平台", "运营平台-新"],
    ),
    "cgbas": (
        "CGBAS商业版缺陷明细",
        QmDefectCgbas,
        ["CGBAS商业版", "CGBAS商业版-新"],
    ),
    "star": (
        "SWAS星基项目缺陷明细",
        QmDefectStar,
        ["SWAS星基项目-新", "SWAS星基敏捷项目"],
    ),
    "swas": (
        "SWAS自运营维护项目缺陷明细",
        QmDefectSwas,
        ["SWAS自运营维护项目", "SWAS自运营维护项目-新"],
    ),
}

# 所有 group key
ALL_GROUP_KEYS = list(DEFECT_GROUP_MAP.keys())

# 项目名称 → group key 快速查找
_PROJECT_NAME_TO_GROUP: dict[str, str] = {}
for _key, (_name, _model, _projects) in DEFECT_GROUP_MAP.items():
    for _p in _projects:
        _PROJECT_NAME_TO_GROUP[_p] = _key


def get_group_by_project_name(project_name: str) -> str | None:
    """根据项目名称返回 group key，不在分组内返回 None。"""
    return _PROJECT_NAME_TO_GROUP.get(project_name)


def get_model_by_group(group: str):
    """根据 group key 返回 ORM model class。"""
    entry = DEFECT_GROUP_MAP.get(group)
    return entry[1] if entry else None
