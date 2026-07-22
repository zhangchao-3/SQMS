import sys
sys.path.insert(0, '.')
from app.services.ai_service import analyze
import json

for label, fp in [('ALL', {}), ('PointSky', {'project_name': 'PointSky'})]:
    print('############ analyze release | filter={} ############'.format(label))
    try:
        res = analyze('release', filter_params=fp)
        print('keys:', list(res.keys()))
        print('level:', res.get('level'))
        print('tags:', res.get('tags'))
        print('summary:', res.get('summary'))
        print('bullets:', json.dumps(res.get('bullets'), ensure_ascii=False))
        print('suggestions:', json.dumps(res.get('suggestions'), ensure_ascii=False))
        print('filterSummary:', res.get('filterSummary'))
        print('dataDriven:', res.get('dataDriven'))
    except Exception as e:
        print('ERROR:', repr(e))
    print()
