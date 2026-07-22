# -*- coding: utf-8 -*-
"""PingCode API client."""

import logging
import time

import httpx

from app.core.config import get_settings

logger = logging.getLogger("sqms")
settings = get_settings()

_token_cache = {"access_token": None, "expires_at": 0}


def _get_access_token():
    """Get PingCode enterprise token with caching."""
    now = time.time()
    if _token_cache["access_token"] and _token_cache["expires_at"] > now + 60:
        return _token_cache["access_token"]

    if not settings.pingcode_client_id or not settings.pingcode_client_secret:
        raise ValueError("PingCode CLIENT_ID / CLIENT_SECRET not configured")

    url = f"{settings.pingcode_base_url}/v1/auth/token"
    params = {
        "grant_type": "client_credentials",
        "client_id": settings.pingcode_client_id,
        "client_secret": settings.pingcode_client_secret,
    }

    resp = httpx.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    _token_cache["access_token"] = data["access_token"]
    _token_cache["expires_at"] = now + data.get("expires_in", 2592000)

    logger.info("PingCode token obtained, expires in %s seconds", data.get("expires_in"))
    return _token_cache["access_token"]


def _headers():
    """Build request headers with Bearer Token."""
    return {
        "Authorization": f"Bearer {_get_access_token()}",
        "Content-Type": "application/json",
    }


def _get(path, params=None):
    """Send GET request to PingCode API."""
    url = f"{settings.pingcode_base_url}{path}"
    resp = httpx.get(url, headers=_headers(), params=params or {}, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _paginate_all(path, params=None, page_size=100):
    """Fetch all pages of data."""
    all_values = []
    page_index = 0
    while True:
        p = {"page_size": page_size, "page_index": page_index}
        if params:
            p.update(params)
        data = _get(path, params=p)
        values = data.get("values", [])
        all_values.extend(values)
        total = data.get("total", 0)
        if len(all_values) >= total or not values:
            break
        page_index += 1
    return all_values


def list_projects():
    """Get all projects."""
    return _paginate_all("/v1/project/projects")


def get_project(project_id):
    """Get project details."""
    return _get(f"/v1/project/projects/{project_id}")


def find_projects_by_codes(codes):
    """Find projects by identifier codes."""
    all_projects = list_projects()
    code_set = {c.upper() for c in codes}
    return [p for p in all_projects if (p.get("identifier") or p.get("key") or "").upper() in code_set]


def find_projects_by_names(names):
    """Find projects by name (exact or partial match)."""
    all_projects = list_projects()
    name_set = {n.strip().lower() for n in names if n.strip()}
    matched = []
    for p in all_projects:
        pname = (p.get("name") or "").strip().lower()
        if pname in name_set:
            matched.append(p)
    if not matched:
        for p in all_projects:
            pname = (p.get("name") or "").strip().lower()
            if any(n.lower() in pname for n in names if n.strip()):
                matched.append(p)
    return matched


def list_work_items(project_ids=None, type_ids=None, page_size=100):
    """Get work items, optionally filtered by project and type.

    Args:
        project_ids: comma-separated project IDs (max 20)
        type_ids: comma-separated type IDs, e.g. 'bug' for non-waterfall
        page_size: items per page (max 100)
    """
    params: dict = {}
    if project_ids:
        params["project_ids"] = project_ids
    if type_ids:
        params["type_ids"] = type_ids
    return _paginate_all("/v1/project/work_items", params=params, page_size=page_size)


def get_work_item(work_item_id):
    """Get work item details."""
    return _get(f"/v1/project/work_items/{work_item_id}")


def list_releases(project_id):
    """Get releases for a project."""
    return _paginate_all(f"/v1/project/projects/{project_id}/versions")


def list_iterations(project_id):
    """Get iterations for a project."""
    return _paginate_all(f"/v1/project/projects/{project_id}/iterations")


def list_groups():
    """Get team groups."""
    return _paginate_all("/v1/directory/groups")


def list_members(group_id=None):
    """Get members."""
    if group_id:
        return _paginate_all(f"/v1/directory/groups/{group_id}/members")
    return _paginate_all("/v1/directory/members")


def list_work_item_types(project_id):
    """Get work item types for a project.

    Uses the standard work_item_types endpoint with project_id query param.
    """
    return _paginate_all("/v1/project/work_item/types", params={"project_id": project_id})


def list_ship_products():
    """List all ship products."""
    return _paginate_all("/v1/ship/products")


def list_ship_tickets(product_id=None):
    """Get ship tickets, optionally filtered by product."""
    params = {}
    if product_id:
        params["product_id"] = product_id
    return _paginate_all("/v1/ship/tickets", params=params)


# ── Wiki / 知识管理 ──


def list_wiki_spaces():
    """获取所有知识空间。"""
    return _paginate_all("/v1/wiki/spaces")


def list_wiki_pages(space_id):
    """获取空间下所有页面（平铺列表，含 parent 字段）。"""
    return _paginate_all("/v1/wiki/pages", params={"space_id": space_id})


def get_wiki_page_content(page_id, fmt="markdown"):
    """获取页面正文内容。返回 dict，含 content 字段。"""
    return _get(f"/v1/wiki/pages/{page_id}/content", params={"format_type": fmt})
