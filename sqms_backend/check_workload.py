"""检查登记工时数据格式。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.session import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    r = db.execute(text("""
        SELECT work_source, registered_workload, COUNT(*) as cnt
        FROM qm_work_item_snapshot
        WHERE work_source = '临时插入任务' AND registered_workload IS NOT NULL
        GROUP BY work_source, registered_workload
        ORDER BY cnt DESC
        LIMIT 10
    """)).fetchall()
    print("=== 临时插入任务的登记工时分布 ===")
    for row in r:
        print(f"  {row[0]} | {row[1]} | {row[2]}条")
finally:
    db.close()
