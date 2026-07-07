"""检查 SWAS_PD 工单的 properties 字段。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.pingcode_client import list_ship_tickets

tickets = list_ship_tickets()
swas_tickets = [t for t in tickets if (t.get("identifier") or "").startswith("SWAS_PD")]
print(f"SWAS_PD tickets: {len(swas_tickets)}")

for t in swas_tickets[:5]:
    code = t.get("identifier", "")
    product = t.get("product") or {}
    product_name = product.get("name", "")
    props = t.get("properties") or {}
    print(f"\n--- {code} (product={product_name}) ---")
    print(f"  title: {t.get('title', '')[:60]}")
    print(f"  project: {t.get('project')}")
    if props:
        for k, v in props.items():
            val_str = str(v)[:100]
            print(f"  property[{k}]: {val_str}")
    else:
        print("  properties: {} (empty)")
