# -*- coding: utf-8 -*-
"""项目管理分组映射。"""

PROJECT_GROUP_MAP: dict[str, tuple[str, list[str]]] = {
    "oper": (
        "运营平台项目管理",
        ["运营平台", "运营平台-新", "运营平台 审计整改闭环"],
    ),
    "cgbas": (
        "CGBAS商业版项目管理",
        ["CGBAS商业版", "CGBAS商业版-新", "CGBAS 版本发布准备", "CGBAS"],
    ),
    "star": (
        "SWAS星基项目管理",
        ["SWAS星基项目-新", "SWAS星基敏捷项目", "PointSky 航测平台升级", "PointSky"],
    ),
    "swas": (
        "SWAS自运营维护项目管理",
        ["SWAS自运营维护项目", "SWAS自运营维护项目-新", "PointNet 设备接入优化", "PointNet"],
    ),
}

ALL_PROJECT_GROUP_KEYS = list(PROJECT_GROUP_MAP.keys())


def get_project_names_by_group(group: str | None) -> list[str]:
    if not group:
        return []
    entry = PROJECT_GROUP_MAP.get(group)
    return entry[1] if entry else []
