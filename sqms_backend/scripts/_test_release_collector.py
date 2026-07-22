import sys
sys.path.insert(0, '.')
from app.services.ai_service import _collect_release_data


def show(title, d):
    print('=== {} ==='.format(title))
    print('  total={} success={} failed={} success_rate={}%'.format(
        d['total'], d['success'], d['failed'], d['success_rate']))
    print('  by_version_type={}'.format(d['by_version_type']))
    print('  monitor_full_rate={}%'.format(d['monitor_full_rate']))
    print('  monitor_coverage={}'.format(d['monitor_coverage']))
    print('  by_project={}'.format(d['by_project']))
    print('  failed_records_count={}'.format(len(d['failed_records'])))
    print('  by_month={}'.format(d['by_month']))
    print()


show('ALL (no filter)', _collect_release_data())
show('filter project=PointSky', _collect_release_data({'project_name': 'PointSky'}))
show('filter version_type=hotfix版', _collect_release_data({'version_type': 'hotfix版'}))
show('filter date 2026-01..2026-06',
     _collect_release_data({'release_date_start': '2026-01-01', 'release_date_end': '2026-06-30'}))
