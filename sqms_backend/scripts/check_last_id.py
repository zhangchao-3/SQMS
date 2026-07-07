"""查 suoshuxiangmu=698487aa207e5185ffd598c1 的4个工单。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_ship_tickets

tickets = list_ship_tickets()
swas_test = [t for t in tickets if (t.get("identifier") or "").startswith("SWAS-TEST")]

target = "698487aa207e5185ffd598c1"
for t in swas_test:
    props = t.get("properties") or {}
    if str(props.get("suoshuxiangmu", "")) == target:
        print(t.get("identifier", ""))
