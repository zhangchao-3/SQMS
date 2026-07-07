"""尝试通过 PingCode API 查 suoshuxiangmu 选项定义。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.core.pingcode_client import _get

# 试各种可能的端点
endpoints = [
    "/v1/ship/ticket_properties",
    "/v1/ship/properties",
    "/v1/ship/products/6674e2e84b0fd472d4d60594/properties",
]
for ep in endpoints:
    try:
        data = _get(ep)
        print(f"OK {ep}: {type(data)}")
        if isinstance(data, dict):
            values = data.get("values", data)
            if isinstance(values, list):
                for v in values:
                    name = v.get("name", "") or v.get("key", "")
                    if "suoshuxiangmu" in str(v) or "所属项目" in name:
                        print(f"  FOUND: {v}")
                        break
        break
    except Exception as e:
        print(f"ERR {ep}: {e}")

# 试获取工单的自定义字段定义（通过 options 端点）
try:
    data = _get("/v1/ship/ticket_property/options", params={"product_id": "6674e2e84b0fd472d4d60594"})
    print(f"\nOK ticket_property/options: {type(data)}")
    if isinstance(data, dict):
        for v in data.get("values", []):
            print(f"  {v.get('id','')}: {v.get('name','')}")
except Exception as e:
    print(f"ERR ticket_property/options: {e}")
