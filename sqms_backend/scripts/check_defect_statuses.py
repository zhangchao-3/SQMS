"""查 PingCode 缺陷的状态值分布。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_work_items, list_projects
from app.core.config import get_settings

settings = get_settings()
project_names = settings.pingcode_defect_project_list
print(f"项目: {project_names}")

all_projects = list_projects()
code_set = {c.upper() for c in project_names}
matched = [p for p in all_projects if (p.get("name") or "") in project_names]
print(f"匹配项目: {len(matched)}")

state_names = {}
for proj in matched:
    pid = proj["id"]
    pname = proj.get("name", "")
    try:
        items = list_work_items(project_ids=pid)
        for item in items:
            type_name = (item.get("type") or {}).get("name", "")
            if type_name != "缺陷":
                continue
            state = item.get("state") or {}
            sname = state.get("name", "???")
            if sname not in state_names:
                state_names[sname] = 0
            state_names[sname] += 1
    except Exception as e:
        print(f"  {pname} error: {e}")

print(f"\n所有缺陷状态 ({len(state_names)}):")
for name, cnt in sorted(state_names.items(), key=lambda x: -x[1]):
    print(f"  {name}: {cnt}")
