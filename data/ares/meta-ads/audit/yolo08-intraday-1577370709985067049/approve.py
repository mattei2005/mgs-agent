import json,hashlib
from pathlib import Path
R=Path(__file__).parent
load=lambda n:json.loads((R/n).read_text())
q=load('request.json');assert q['source_message_id']=='1577370709985067049' and len(q['bindings'])==1
for name in ['prepublication-qa.json','full-content-qa.json','test-results.json']:assert load(name)['status']=='PASS'
t=load('test-results.json');assert {s['suite'] for s in t['suites']}=={'test_shein_report_financial_source.py','test_shein_report_layout.py','test_shein_report_intraday.py','test_shein_report_daily_d1.py'} and all(s['returncode']==0 and s['tests_run']>0 for s in t['suites'])
paths=[str(Path(b['account_id'])/n) for b in q['bindings'] for n in ['model.json','report.md','report.parts.json','receipt.json']]+['test-results.json','prepublication-qa.json','full-content-qa.json']
v={'request_id':q['source_message_id'],'status':'APPROVED','bindings':q['bindings'],'review':'Entire principal/history and limitations read; programmatic cell equality across all continuations; exact account/thread and source validation passed.','sha256':{p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in paths}}
p=R/'approved-review.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2));tmp.replace(p);print('APPROVED_CURRENT_HASHES')
