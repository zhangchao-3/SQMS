"""检查 PingCode 工单的实际字段结构。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.pingcode_client import list_ship_tickets, list_ship_products

print("=== Products ===")
prods = list_ship_products()
for p in prods[:5]:
    identifier = p.get("identifier", "")
    name = p.get("name", "")
    pid = p.get("id", "")
    print(f"  {identifier}: {name} (id={pid})")

print()
print("=== First 3 tickets raw structure ===")
tickets = list_ship_tickets()
print(f"Total tickets: {len(tickets)}")
for t in tickets[:3]:
    code = t.get("identifier", "")
    print(f"\n--- {code} ---")
    print("  Top-level keys:", sorted(t.keys()))
    print("  project:", t.get("project"))
    print("  product:", t.get("product"))
    print("  template:", t.get("template"))
    props = t.get("properties") or {}
    print("  properties keys:", sorted(props.keys())[:20])
