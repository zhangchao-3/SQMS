import sys, json, httpx
sys.path.insert(0, r"D:\SQMS\sqms_backend")
from app.core.pingcode_client import _headers, settings, _paginate_all

base = settings.pingcode_base_url
headers = _headers()

# 1) Check project detail for work_items_enabled or similar flags
pid = "64df3ff5be59b61bc6f9cd50"
url = f"{base}/v1/project/projects/{pid}"
resp = httpx.get(url, headers=headers, timeout=15)
print(f"Project detail status: {resp.status_code}")
if resp.status_code == 200:
    proj = resp.json()
    print(json.dumps(proj, ensure_ascii=False, indent=2, default=str))

# 2) Try work_items without template_id, with different query params
print("\n--- Trying work_items with different params ---")
test_url = f"{base}/v1/project/projects/{pid}/work-items"
for params in [
    {"page_size": 5, "page_index": 0},
    {"page_size": 5, "page": 0},
    {"page_size": 5},
]:
    try:
        r = httpx.get(test_url, headers=headers, params=params, timeout=15)
        print(f"  params={params} -> {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"  params={params} -> ERROR: {e}")

# 3) Check work_item types again with full response
print("\n--- Work item types full response ---")
types_url = f"{base}/v1/project/work_item/types"
r = httpx.get(types_url, headers=headers, params={"project_id": pid, "page_size": 50}, timeout=15)
print(f"Status: {r.status_code}")
if r.status_code == 200:
    data = r.json()
    print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
