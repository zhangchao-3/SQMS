"""查 PingCode 项目列表，将 suoshuxiangmu 的 ID 映射为项目名称。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_projects, list_ship_tickets

projects = list_projects()
print(f"项目总数: {len(projects)}")
for p in projects:
    pid = p.get("id", "")
    name = p.get("name", "")
    identifier = p.get("identifier", "")
    print(f"  {pid} => {name} ({identifier})")

# 查提测单中 suoshuxiangmu 的所有值
tickets = list_ship_tickets()
swas_test = [t for t in tickets if (t.get("identifier") or "").startswith("SWAS-TEST")]
suoshuxiangmu_ids = set()
for t in swas_test:
    props = t.get("properties") or {}
    val = props.get("suoshuxiangmu")
    if val:
        suoshuxiangmu_ids.add(str(val))

print(f"\n提测单中 suoshuxiangmu 的值:")
pid_to_name = {p["id"]: p.get("name", "") for p in projects}
for sid in suoshuxiangmu_ids:
    name = pid_to_name.get(sid, "???")
    print(f"  {sid} => {name}")
