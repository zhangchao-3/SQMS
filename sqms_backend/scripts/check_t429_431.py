"""查 T429, T430, T431 的 suoshuxiangmu 值。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import list_ship_tickets

tickets = list_ship_tickets()
swas_test = [t for t in tickets if (t.get("identifier") or "").startswith("SWAS-TEST")]

for t in swas_test:
    code = t.get("identifier", "")
    if code in ("SWAS-TEST-T429", "SWAS-TEST-T430", "SWAS-TEST-T431"):
        props = t.get("properties") or {}
        suoshu = props.get("suoshuxiangmu", "N/A")
        print(f"{code}: suoshuxiangmu = {suoshu}")
