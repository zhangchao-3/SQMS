"""检查 SWAS-TEST 工单的 properties 字段，找"所属项目"属性。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_ship_tickets

tickets = list_ship_tickets()
swas_test = [t for t in tickets if (t.get("identifier") or "").startswith("SWAS-TEST")]
print(f"SWAS-TEST tickets: {len(swas_test)}")

# 找 T432
for t in swas_test:
    if t.get("identifier") == "SWAS-TEST-T432":
        props = t.get("properties") or {}
        product = t.get("product") or {}
        project = t.get("project") or {}
        print(f"\n=== {t['identifier']} ===")
        print(f"  product.name: {product.get('name')}")
        print(f"  project: {project}")
        print(f"  properties keys: {list(props.keys())}")
        for k, v in props.items():
            print(f"  property[{k}]: {str(v)[:300]}")
        break

# 再看几个有 properties 的
count = 0
for t in swas_test:
    props = t.get("properties") or {}
    if props and len(props) > 2:
        code = t.get("identifier", "")
        product = t.get("product") or {}
        print(f"\n--- {code} (product={product.get('name')}) ---")
        for k, v in props.items():
            print(f"  property[{k}]: {str(v)[:300]}")
        count += 1
        if count >= 5:
            break
