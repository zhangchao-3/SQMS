"""查指定工单的原始状态。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_work_items, list_projects, list_work_item_types
from app.core.config import get_settings

settings = get_settings()
project_names = settings.pingcode_defect_project_list

all_projects = list_projects()
matched = [p for p in all_projects if (p.get("name") or "") in project_names]

for proj in matched:
    pid = proj["id"]
    pname = proj.get("name", "")
    try:
        work_item_types = list_work_item_types(pid)
        defect_type_ids = set()
        for wt in work_item_types:
            wt_name = (wt.get("name") or "").lower()
            if "缺陷" in wt_name or "bug" in wt_name:
                defect_type_ids.add(wt.get("id") or wt.get("template_id"))
        if not defect_type_ids:
            defect_type_ids = {"bug"}
        type_ids_str = ",".join(defect_type_ids)
        items = list_work_items(project_ids=pid, type_ids=type_ids_str)
        for item in items:
            code = item.get("identifier", "")
            if code in ("SWASADMINJECT-388", "SWASADMINJECT-384"):
                state = item.get("state") or {}
                print(f"{code}: state.name='{state.get('name', '')}', state.id='{state.get('id', '')}'")
    except Exception as e:
        pass
