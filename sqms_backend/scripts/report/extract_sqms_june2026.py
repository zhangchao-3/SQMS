# -*- coding: utf-8 -*-
"""从 SQMS MySQL 抽取指定月份 五个质量模块真实数据，输出 JSON。
用法：python extract_sqms_june2026.py --month 2026-07

模块：研发缺陷中心 / 研发过程质量审计 / 发版记录 / 市场线上反馈 / 市场线下反馈
"""
import json
import os
import sys
import argparse
import calendar
import datetime
import pymysql
from collections import Counter, OrderedDict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB = dict(host='127.0.0.1', port=3306, user='root', password='123456',
          database='sqms_dev', charset='utf8mb4')

# ===== 统计月份参数（默认 2026-06）=====
parser = argparse.ArgumentParser(description='抽取 SQMS 指定月份质量数据')
parser.add_argument('--month', default='2026-06',
                    help='统计月份，格式 YYYY-MM，例如 2026-07 表示 7 月')
_args = parser.parse_args()
try:
    _y = int(_args.month[:4]); _m = int(_args.month[5:7])
    if _m < 1 or _m > 12:
        raise ValueError
except Exception:
    print('月份格式错误，应为 YYYY-MM，例如 2026-07'); sys.exit(1)
PERIOD_START = f'{_y:04d}-{_m:02d}-01'
_PERIOD_LAST = calendar.monthrange(_y, _m)[1]
PERIOD_END_DATE = f'{_y:04d}-{_m:02d}-{_PERIOD_LAST:02d}'
PERIOD_END = f'{PERIOD_END_DATE} 23:59:59'
MONTH_LABEL = f'{_y}年{_m}月'
MONTH_SHORT = f'{_m}月'
GEN_DATE = datetime.date.today().strftime('%Y-%m-%d')

conn = pymysql.connect(**DB)
cur = conn.cursor(pymysql.cursors.DictCursor)


def q(sql, args=None):
    cur.execute(sql, args or ())
    return cur.fetchall()


def counter(rows, key):
    c = Counter()
    for r in rows:
        v = r.get(key)
        c[v if v is not None else '(空)'] += 1
    return dict(c)


def pct(n, d):
    return round(n * 100.0 / d, 1) if d else 0.0


result = {'meta': {
    'month': _args.month,
    'month_label': MONTH_LABEL,
    'month_short': MONTH_SHORT,
    'period_start': PERIOD_START,
    'period_end': PERIOD_END_DATE,
    'generated_date': GEN_DATE,
    'source': 'SQMS MySQL (sqms_dev)'
}, 'modules': {}}

# ============ 1. 研发缺陷中心 (4 张子表 union) ============
defect_tables = ['qm_defect_oper', 'qm_defect_cgbas', 'qm_defect_star', 'qm_defect_swas']
defect_rows = []
for t in defect_tables:
    rows = q(
        f"SELECT defect_code,title,project_name,product_name,module_name,owner_name,"
        f"severity,defect_status,source_system,created_at,closed_at "
        f"FROM {t} WHERE deleted_flag=0 AND created_at BETWEEN %s AND %s",
        (PERIOD_START, PERIOD_END))
    defect_rows.extend(rows)

raw_total_def = len(defect_rows)
# 新增缺陷口径：剔除「创建审核不通过」「关闭（非缺陷）」的非有效缺陷
NON_DEFECT_STATUS = ('创建审核不通过', '关闭（非缺陷）')
excluded_rows = [r for r in defect_rows if r['defect_status'] in NON_DEFECT_STATUS]
effective_rows = [r for r in defect_rows if r['defect_status'] not in NON_DEFECT_STATUS]
excl_breakdown = counter(excluded_rows, 'defect_status')

total_def = len(effective_rows)
closed_def = sum(1 for r in effective_rows if r['closed_at'])
sev_dist = counter(effective_rows, 'severity')
status_dist = counter(effective_rows, 'defect_status')
module_dist = counter(effective_rows, 'module_name')
owner_dist = counter(effective_rows, 'owner_name')
project_dist = counter(effective_rows, 'project_name')
# 严重缺陷（按常见严重级别）：严重 + 致命
severe_levels = [k for k in sev_dist if k and ('严重' in k or '致命' in k or k.upper() in ('S', 'A', 'CRITICAL', 'HIGH'))]
severe_count = sum(sev_dist.get(k, 0) for k in severe_levels)
severe_rows = [r for r in effective_rows if r['severity'] in ('严重', '致命')]
# 未关闭
open_count = total_def - closed_def

# 按项目拆分详细对比
defect_by_project = []
for pname in sorted(project_dist.keys()):
    p_rows = [r for r in effective_rows if r['project_name'] == pname]
    p_total = len(p_rows)
    p_closed = sum(1 for r in p_rows if r.get('closed_at'))
    p_open = p_total - p_closed
    p_severe = sum(1 for r in p_rows if r['severity'] in ('严重', '致命'))
    p_module_dist = counter(p_rows, 'module_name')
    defect_by_project.append({
        'name': pname,
        'total': p_total,
        'closed': p_closed,
        'open': p_open,
        'severe': p_severe,
        'close_rate': pct(p_closed, p_total),
        'module_dist': dict(sorted(p_module_dist.items(), key=lambda x: -x[1])),
    })
defect_by_project.sort(key=lambda x: -x['total'])

result['modules']['defect'] = {
    'total': total_def,                       # 新增有效缺陷数（已剔除非缺陷/审核不通过）
    'raw_total': raw_total_def,               # 本月新建（未剔除）
    'excluded_count': len(excluded_rows),
    'excluded_breakdown': excl_breakdown,
    'closed': closed_def,
    'open': open_count,
    'close_rate': pct(closed_def, total_def),
    'severe_count': severe_count,
    'severe_levels': severe_levels,
    'severity_dist': sev_dist,
    'status_dist': status_dist,
    'module_dist': dict(sorted(module_dist.items(), key=lambda x: -x[1])),
    'owner_dist': dict(sorted(owner_dist.items(), key=lambda x: -x[1])[:10]),
    'project_dist': project_dist,
    'by_project': defect_by_project,
    'sample': [
        {k: (str(v)[:60] if isinstance(v, str) else (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else v))
         for k, v in r.items()}
        # 明细仅展示严重缺陷（严重 + 致命）
        for r in sorted(severe_rows, key=lambda r: (r['created_at'] or ''), reverse=True)
    ],
}

# ============ 2. 发版记录 ============
release_rows = q(
    "SELECT serial_no,business_type,project_name,version_no,version_desc,version_type,"
    "release_date,is_success,process_monitor FROM qm_release_record "
    "WHERE deleted_flag=0 AND release_date BETWEEN %s AND %s",
    (PERIOD_START, PERIOD_END_DATE))
rel_total = len(release_rows)
# is_success 字段实际取值为「是」/「否」（非「成功」/「失败」）
rel_success = sum(1 for r in release_rows if str(r['is_success']).strip() in ('是', '成功', 'Y', '1', 'true', 'True'))
rel_fail = rel_total - rel_success
rel_type = counter(release_rows, 'version_type')
rel_project = counter(release_rows, 'project_name')
result['modules']['release'] = {
    'total': rel_total,
    'success': rel_success,
    'fail': rel_fail,
    'success_rate': pct(rel_success, rel_total),
    'version_type_dist': rel_type,
    'project_dist': rel_project,
    'detail': [
        {k: (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else v) for k, v in r.items()}
        for r in release_rows
    ],
}

# ============ 3. 市场线上反馈问题 ============
# 正确口径（2026年6月，与用户核对一致）：
#   ① SWAS增强服务产品（不含提测单）的全部 RDM问题 = 3条（SWAS_PD-T334/T335/T336）
#   ② 运营平台：RDM问题 库内 6月共 11 条，按「问题类型(issue_category) 不含数据运维类」过滤——
#      仅计入 issue_category='功能问题' 的 T451 / T461 共 2 条；其余 9 条均为 数据运维类 排除。
#      （与用户口径“运营平台数据问题类型不包含数据运维类”完全对齐，改用规则而非写死编号）
#   合计 5条
OPER_EXCLUDE_CATEGORY = '数据运维类'   # 运营平台 RDM问题 中需排除的问题类型
mo_rows = q(
    "SELECT issue_code,issue_title,product_name,project_name,issue_type,severity,"
    "found_version,issue_category,owner_name,expect_close_at,closed_at,issue_status,created_at "
    "FROM qm_market_online_issue WHERE deleted_flag=0 AND created_at BETWEEN %s AND %s "
    "AND ((product_name LIKE 'SWAS增强服务%%' AND product_name != 'SWAS增强服务（提测单）' "
    "      AND issue_type = 'RDM问题') "
    "OR (product_name='运营平台' AND issue_type='RDM问题' "
    "    AND issue_category != %s))",
    (PERIOD_START, PERIOD_END, OPER_EXCLUDE_CATEGORY))
mo_total = len(mo_rows)
# 口径说明：运营平台 RDM问题 库内总数 vs 实际计入数（差额即按数据运维类规则排除部分）
mo_oper_rdm_all = q(
    "SELECT COUNT(*) c FROM qm_market_online_issue "
    "WHERE deleted_flag=0 AND created_at BETWEEN %s AND %s "
    "AND product_name='运营平台' AND issue_type='RDM问题'",
    (PERIOD_START, PERIOD_END))
mo_oper_rdm_total = mo_oper_rdm_all[0]['c'] if mo_oper_rdm_all else 0
mo_oper_included = len([r for r in mo_rows if r['product_name'] == '运营平台'])
mo_oper_excluded = mo_oper_rdm_total - mo_oper_included
mo_closed = sum(1 for r in mo_rows if r['closed_at'])
mo_sev = counter(mo_rows, 'severity')
mo_status = counter(mo_rows, 'issue_status')
mo_product = counter(mo_rows, 'product_name')
mo_project = counter(mo_rows, 'project_name')
mo_type = counter(mo_rows, 'issue_type')
mo_severe = sum(mo_sev.get(k, 0) for k in mo_sev if k and ('严重' in k or '致命' in k or k.upper() in ('S', 'A', 'CRITICAL', 'HIGH')))
result['modules']['market_online'] = {
    'total': mo_total,
    'closed': mo_closed,
    'open': mo_total - mo_closed,
    'close_rate': pct(mo_closed, mo_total),
    'severe_count': mo_severe,
    'severity_dist': mo_sev,
    'status_dist': mo_status,
    'product_dist': mo_product,
    'project_dist': mo_project,
    'type_dist': mo_type,
    'oper_rdm_total': mo_oper_rdm_total,
    'oper_included': mo_oper_included,
    'oper_excluded': mo_oper_excluded,
    'include_codes': [r['issue_code'] for r in mo_rows if r['product_name'] == '运营平台'],
    'oper_exclude_category': OPER_EXCLUDE_CATEGORY,
    'sample': [
        {k: (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else v) for k, v in r.items()}
        for r in sorted(mo_rows, key=lambda r: r['created_at'] or '', reverse=True)[:25]
    ],
}

# ============ 4. 市场线下反馈问题 ============
mof_rows = q(
    "SELECT offline_issue_id,device_sn,feedback_date,reporter_name,region_name,product_name,"
    "project_name,domain_name,issue_desc,progress_status FROM qm_market_offline_issue "
    "WHERE deleted_flag=0 AND feedback_date BETWEEN %s AND %s",
    (PERIOD_START, PERIOD_END_DATE))
mof_total = len(mof_rows)
mof_product = counter(mof_rows, 'product_name')
mof_region = counter(mof_rows, 'region_name')
mof_domain = counter(mof_rows, 'domain_name')
mof_progress = counter(mof_rows, 'progress_status')
# 未关闭明细：progress_status != '已关闭'（含排查中 / 状态未填写），全量保留不截断
mof_unclosed = [r for r in mof_rows if str(r['progress_status']).strip() != '已关闭']
mof_unclosed_sorted = sorted(mof_unclosed, key=lambda r: r['feedback_date'] or '', reverse=True)
result['modules']['market_offline'] = {
    'total': mof_total,
    'unclosed_count': len(mof_unclosed),
    'product_dist': mof_product,
    'region_dist': mof_region,
    'domain_dist': mof_domain,
    'progress_dist': mof_progress,
    'sample': [
        {k: (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else (str(v)[:50] if isinstance(v, str) else v))
         for k, v in r.items()}
        for r in sorted(mof_rows, key=lambda r: r['feedback_date'] or '', reverse=True)[:25]
    ],
    'unclosed': [
        {k: (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else (str(v)[:80] if isinstance(v, str) else v))
         for k, v in r.items()}
        for r in mof_unclosed_sorted
    ],
}

# ============ 5. 研发过程质量审计 (6月：整改期限或实际闭环在 2026-06) ============
audit_rows = q(
    "SELECT project_name,version_or_sprint,stage_name,issue_type,owner_name,"
    "expected_fix_date,issue_desc,issue_status,actual_fix_date FROM qm_audit_issue "
    "WHERE deleted_flag=0 AND ("
    "(expected_fix_date BETWEEN %s AND %s) OR (actual_fix_date BETWEEN %s AND %s))",
    (PERIOD_START, PERIOD_END, PERIOD_START, PERIOD_END))

au_total = len(audit_rows)
au_closed = sum(1 for r in audit_rows if str(r['issue_status']).strip() in ('已关闭', '已闭环', '关闭', '已完成', 'CLOSED', 'DONE'))
au_open = au_total - au_closed
# 超期：期望修复日 <= 6月底 且 未关闭
au_overdue = sum(1 for r in audit_rows
                 if r['expected_fix_date'] and str(r['issue_status']).strip() not in ('已关闭', '已闭环', '关闭', '已完成', 'CLOSED', 'DONE')
                 and r['expected_fix_date'].strftime('%Y-%m-%d') <= PERIOD_END_DATE)
au_status = counter(audit_rows, 'issue_status')
au_project = counter(audit_rows, 'project_name')
au_type = counter(audit_rows, 'issue_type')
au_stage = counter(audit_rows, 'stage_name')
result['modules']['audit'] = {
    'total': au_total,
    'closed': au_closed,
    'open': au_open,
    'overdue': au_overdue,
    'close_rate': pct(au_closed, au_total),
    'status_dist': au_status,
    'project_dist': au_project,
    'type_dist': au_type,
    'stage_dist': au_stage,
    'detail': [
        {k: (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else v) for k, v in r.items()}
        for r in audit_rows
    ],
}

# ============ 6. 项目管理中心 (qm_work_item_snapshot, PingCode 工作项快照) ============
# 口径：created_at 在 2026年6月（6月新建工作项），deleted_flag=0；按 project_name 分组展示。
# 注：本表 is_temp_task 字段恒为 0，故"临时插入任务"以 work_source='临时插入任务' 判定。
import re as _re

def parse_hours(v):
    if v is None:
        return 0.0
    s = str(v).strip()
    if not s or s.lower() == 'none':
        return 0.0
    m = _re.search(r'(\d+(?:\.\d+)?)', s)
    return float(m.group(1)) if m else 0.0

def is_overdue(r):
    """超期完成：①完成时间与计划结束时间之差（日历日）>1天；②若计划结束为周五，完成下周一不算超期，下周二及之后算。"""
    a, p = r['actual_finish_time'], r['planned_finish_time']
    if not a or not p:
        return False
    delta = (a.date() - p.date()).days
    if p.weekday() == 4:  # 周五
        return delta > 3
    return delta > 1

pm_rows = q(
    "SELECT item_id,item_code,project_name,folder_name,item_type,item_title,item_status,"
    "owner_name,planned_finish_time,actual_finish_time,is_temp_task,created_at,"
    "sprint_name,priority_name,work_source,start_time,registered_workload "
    "FROM qm_work_item_snapshot WHERE deleted_flag=0 AND created_at BETWEEN %s AND %s",
    (PERIOD_START, PERIOD_END))
pm_total = len(pm_rows)
pm_status = counter(pm_rows, 'item_status')
pm_type = counter(pm_rows, 'item_type')
pm_source = counter(pm_rows, 'work_source')
pm_owner = counter(pm_rows, 'owner_name')
pm_project = counter(pm_rows, 'project_name')

pm_total_workload = round(sum(parse_hours(r['registered_workload']) for r in pm_rows), 1)
# 临时插入任务：以 work_source='临时插入任务' 判定（is_temp_task 字段本表恒为 0）
pm_temp_rows = [r for r in pm_rows if str(r['work_source']).strip() == '临时插入任务']
pm_temp_count = len(pm_temp_rows)
pm_temp_workload = round(sum(parse_hours(r['registered_workload']) for r in pm_temp_rows), 1)
pm_overdue_rows = [r for r in pm_rows if is_overdue(r)]
pm_overdue = len(pm_overdue_rows)
pm_overdue_by_owner = counter(pm_overdue_rows, 'owner_name')

# 未完成工作项：排除终态（已完成/已关闭/异常关闭），保留进行中/待办/待开发/阻塞等
_PM_DONE_STATUSES = {'已完成', '已关闭', '异常关闭', '关闭'}
pm_unfinished_rows = [r for r in pm_rows
                      if str(r['item_status']).strip() not in _PM_DONE_STATUSES]
pm_unfinished = len(pm_unfinished_rows)

# 按项目对比
from collections import defaultdict as _defdict
_proj_map = _defdict(list)
for r in pm_rows:
    _proj_map[r['project_name']].append(r)
pm_project_compare = []
for _pn, _rs in _proj_map.items():
    _tw = round(sum(parse_hours(r['registered_workload']) for r in _rs if str(r['work_source']).strip() == '临时插入任务'), 1)
    _tot = round(sum(parse_hours(r['registered_workload']) for r in _rs), 1)
    pm_project_compare.append({
        'name': _pn,
        'total': len(_rs),
        'temp_task': sum(1 for r in _rs if str(r['work_source']).strip() == '临时插入任务'),
        'overdue': sum(1 for r in _rs if is_overdue(r)),
        'total_workload': _tot,
        'temp_workload': _tw,
        'done': sum(1 for r in _rs if str(r['item_status']).strip() == '已完成'),
    })
pm_project_compare.sort(key=lambda x: -x['total'])

# 按项目拆分分布（供报告"各项目分布明细"逐项目展示）
pm_by_project = []
for _pn, _rs in sorted(_proj_map.items(), key=lambda kv: -len(kv[1])):
    _src_dist = {}
    for r in _rs:
        _s = r['work_source']
        _sk = '未填写' if (_s is None or str(_s).strip() == '' or str(_s).strip().lower() == 'none') else str(_s)
        _src_dist[_sk] = _src_dist.get(_sk, 0) + 1
    pm_by_project.append({
        'name': _pn,
        'total': len(_rs),
        'done': sum(1 for r in _rs if str(r['item_status']).strip() == '已完成'),
        'temp_task': sum(1 for r in _rs if str(r['work_source']).strip() == '临时插入任务'),
        'overdue': sum(1 for r in _rs if is_overdue(r)),
        'total_workload': round(sum(parse_hours(r['registered_workload']) for r in _rs), 1),
        'temp_workload': round(sum(parse_hours(r['registered_workload']) for r in _rs
                                    if str(r['work_source']).strip() == '临时插入任务'), 1),
        'status_dist': dict(sorted(counter(_rs, 'item_status').items(), key=lambda x: -x[1])),
        'type_dist': dict(sorted(counter(_rs, 'item_type').items(), key=lambda x: -x[1])),
        'source_dist': dict(sorted(_src_dist.items(), key=lambda x: -x[1])),
    })

result['modules']['project_mgmt'] = {
    'total': pm_total,
    'status_dist': pm_status,
    'type_dist': pm_type,
    'source_dist': {('未填写' if (k is None or str(k).strip() == '' or str(k).strip().lower() == 'none') else k): v
                    for k, v in pm_source.items()},
    'owner_dist': dict(sorted(pm_owner.items(), key=lambda x: -x[1])[:10]),
    'project_dist': pm_project,
    'total_workload': pm_total_workload,
    'temp_count': pm_temp_count,
    'temp_workload': pm_temp_workload,
    'overdue': pm_overdue,
    'overdue_by_owner': dict(sorted(pm_overdue_by_owner.items(), key=lambda x: -x[1])[:10]),
    'project_compare': pm_project_compare,
    'by_project': pm_by_project,
    'unfinished_count': pm_unfinished,
    'detail': [
        {k: (v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else (str(v)[:60] if isinstance(v, str) else v))
         for k, v in r.items()}
        for r in sorted(pm_unfinished_rows, key=lambda r: r['created_at'] or '', reverse=True)
    ],
}

conn.close()

out_path = os.path.join(BASE_DIR, f'sqms_{_args.month}_data.json')
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2, default=str)

print('提取完成 ->', out_path)
print('缺陷(June):', total_def, '| 发版:', rel_total, '| 线上:', mo_total, '| 线下:', mof_total, '| 审计:', au_total, '| 项目管理工作项:', pm_total)
