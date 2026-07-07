"""批量更新数据库中提测单的 project_name 为 suoshuxiangmu 对应的项目名称。"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pymysql
from app.core.config import get_settings
from app.core.pingcode_client import list_ship_tickets

settings = get_settings()

_SUOSHUXIANGMU_MAP = {
    "66d6caaa6ddcfc056d57b779": "PointNet",
    "698487aa207e5185ffd598bf": "PointSky",
    "698487aa207e5185ffd598c0": "CGBASPro",
    "698487aa207e5185ffd598c2": "运营平台",
    "698487aa207e5185ffd598c1": "监测自运营",
}

# 1. 从 PingCode 拉取所有 SWAS-TEST 工单的 suoshuxiangmu
print("拉取 PingCode 工单...")
tickets = list_ship_tickets()
code_to_project = {}
for t in tickets:
    code = t.get("identifier", "")
    if not code.startswith("SWAS-TEST"):
        continue
    props = t.get("properties") or {}
    val = props.get("suoshuxiangmu")
    if val:
        project_name = _SUOSHUXIANGMU_MAP.get(str(val))
        if project_name:
            code_to_project[code] = project_name

print(f"映射到 {len(code_to_project)} 条工单的项目名称")

# 2. 连接数据库批量更新
conn = pymysql.connect(
    host=settings.db_host,
    port=settings.db_port,
    user=settings.db_user,
    password=settings.db_password,
    database=settings.db_name,
    charset=settings.db_charset,
)
cur = conn.cursor()

updated = 0
for code, project_name in code_to_project.items():
    cur.execute(
        "UPDATE qm_market_online_issue SET project_name=%s WHERE issue_code=%s AND deleted_flag=0",
        (project_name, code),
    )
    updated += cur.rowcount

conn.commit()
print(f"更新了 {updated} 条记录")

# 3. 验证
cur.execute("SELECT project_name, COUNT(*) FROM qm_market_online_issue WHERE deleted_flag=0 GROUP BY project_name ORDER BY COUNT(*) DESC")
for row in cur.fetchall():
    print(f"  {row[0]}: {row[1]}")

cur.close()
conn.close()
