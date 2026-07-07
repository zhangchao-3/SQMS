"""查 PingCode Ship 产品列表及子项目。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_ship_products, _get

products = list_ship_products()
print(f"Ship 产品总数: {len(products)}")
for p in products:
    pid = p.get("id", "")
    name = p.get("name", "")
    identifier = p.get("identifier", "")
    print(f"  {pid} => {name} ({identifier})")
    # 查子项目
    try:
        data = _get(f"/v1/ship/products/{pid}/projects")
        sub_projects = data.get("values", []) if isinstance(data, dict) else data if isinstance(data, list) else []
        for sp in sub_projects:
            spid = sp.get("id", "")
            spname = sp.get("name", "")
            print(f"    子项目: {spid} => {spname}")
    except Exception as e:
        print(f"    (无法获取子项目: {e})")
