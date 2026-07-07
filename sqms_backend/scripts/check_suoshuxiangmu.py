"""查 suoshuxiangmu 字段的选项定义，以及反查ID对应的名称。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import _get, list_ship_products

# 方法1: 查 Ship 产品的自定义属性
swas_test_product = "6674e2e84b0fd472d4d60594"  # SWAS增强服务（提测单）
try:
    data = _get(f"/v1/ship/products/{swas_test_product}/ticket_properties")
    print("=== ticket_properties ===")
    for prop in (data.get("values", []) if isinstance(data, dict) else data if isinstance(data, list) else []):
        key = prop.get("key", "")
        name = prop.get("name", "")
        prop_id = prop.get("id", "")
        options = prop.get("options", [])
        if "suoshuxiangmu" in key or "所属项目" in name or "项目" in name:
            print(f"  FOUND: id={prop_id}, key={key}, name={name}")
            for opt in options:
                print(f"    option: id={opt.get('id','')}, name={opt.get('name','')}")
except Exception as e:
    print(f"ticket_properties error: {e}")

# 方法2: 尝试直接用 suoshuxiangmu 的 ID 查询
suoshu_ids = ["698487aa207e5185ffd598c0", "66d6caaa6ddcfc056d57b779", "698487aa207e5185ffd598c1", "698487aa207e5185ffd598bf", "698487aa207e5185ffd598c2"]
print("\n=== 尝试用 /v1/project/projects/{id} 查询 ===")
for sid in suoshu_ids:
    try:
        data = _get(f"/v1/project/projects/{sid}")
        print(f"  {sid} => {data.get('name', '???')} (identifier={data.get('identifier', '???')})")
    except Exception as e:
        print(f"  {sid} => error: {e}")
