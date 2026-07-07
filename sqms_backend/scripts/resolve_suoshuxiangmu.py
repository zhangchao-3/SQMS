"""收集所有提测单 suoshuxiangmu 的值，并尝试多种方式解析名称。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_ship_tickets, _get, list_projects

# 找所有 suoshuxiangmu 值
tickets = list_ship_tickets()
swas_test = [t for t in tickets if (t.get("identifier") or "").startswith("SWAS-TEST")]

suoshu_map = {}  # id -> list of ticket codes
for t in swas_test:
    props = t.get("properties") or {}
    val = props.get("suoshuxiangmu")
    if val:
        sid = str(val)
        if sid not in suoshu_map:
            suoshu_map[sid] = []
        suoshu_map[sid].append(t.get("identifier", ""))

print(f"suoshuxiangmu 唯一值: {len(suoshu_map)}")
for sid, codes in suoshu_map.items():
    print(f"  {sid} ({len(codes)} tickets): {', '.join(codes[:5])}...")

# 所有 project 的 ID 列表
all_projects = list_projects()
pid_map = {p["id"]: p.get("name", "") for p in all_projects}
print(f"\n所有项目ID总数: {len(pid_map)}")

# 检查 suoshuxiangmu 值是否在 project 列表中
for sid in suoshu_map:
    if sid in pid_map:
        print(f"  FOUND in projects: {sid} => {pid_map[sid]}")
    else:
        # 尝试查 ship product 列表
        pass

# 也查 ship product 的 ID
from app.core.pingcode_client import list_ship_products
all_prods = list_ship_products()
prod_map = {p["id"]: p.get("name", "") for p in all_prods}
print(f"所有ship产品ID总数: {len(prod_map)}")
for sid in suoshu_map:
    if sid in prod_map:
        print(f"  FOUND in products: {sid} => {prod_map[sid]}")
