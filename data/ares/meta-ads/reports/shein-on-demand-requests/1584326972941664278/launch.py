import json, subprocess, sys
from pathlib import Path
name=sys.argv.pop(1) if len(sys.argv)>1 and sys.argv[1].endswith('.py') else 'intraday.py'
assert Path(name).name==name
p=str(Path(__file__).with_name(name))
def pretransport(root):
 import hashlib
 load=lambda n:json.loads((root/n).read_text())
 q=load('request.json');v=load('approved-review.json')
 assert v['status']=='APPROVED' and v['request_id']==q['source_message_id']
 pairs={(b['account_id'],b['thread_id']) for b in q['bindings']}
 assert len(pairs)==7 and pairs=={(b['account_id'],b['thread_id']) for b in v['bindings']}
 for rel,h in v['sha256'].items():assert hashlib.sha256((root/rel).read_bytes()).hexdigest()==h
 fixtures={
  'gate-test-results.json':{'valid_current_review','wrong_request_rejected','missing_binding_rejected','changed_artifact_hash_rejected','missing_artifact_rejected'},
  'archive-test-results.json':{'mandatory_missing','conditional_missing','conditional_present','refresh_absent','refresh_partial','refresh_complete'},
  'content-review-test-results.json':{'mixed_status_stable_partition','no_rule_preserves_original','unchanged_status_order_not_repartitioned','wrong_order_rejected_by_exact_comparison','changed_cell_rejected_by_exact_comparison','duplicate_id_rejected','missing_status_rejected'}}
 for filename,expected_fixtures in fixtures.items():
  t=load(filename);assert t['status']=='PASS' and t['tests_run']==len(expected_fixtures)
  assert len(t['fixtures'])==len(expected_fixtures) and {f['fixture'] for f in t['fixtures']}==expected_fixtures
  assert all(f['passed'] is True for f in t['fixtures']) and not t.get('failures',0) and not t.get('errors',0)
 for filename in ['prepublication-qa.json','full-content-qa.json']:
  t=load(filename);assert t['status']=='PASS' and {(b['account_id'],b['thread_id']) for b in t['accounts']}==pairs
 assert load('full-content-qa.json')['request_id']==q['source_message_id']
 live=load('live-sources-qa.json');assert live['status']=='PASS' and live['request_id']==q['source_message_id'] and {x['account_id'] for x in live['accounts']}=={a for a,_ in pairs}
 assert load('gate-test-results.json')['approved_review_sha256']==hashlib.sha256((root/'approved-review.json').read_bytes()).hexdigest()
 t=load('test-results.json');assert {s['suite'] for s in t['suites']}=={'test_shein_report_financial_source.py','test_shein_report_layout.py','test_shein_report_intraday.py','test_shein_report_daily_d1.py'}
 assert all(s['returncode']==0 and s['tests_run']>0 for s in t['suites'])
 f=t['summary_fixtures'];assert f['passed'] and f['tests_run']==5 and f['failures']==f['errors']==0
if name=='intraday.py' and sys.argv[1:]==['deliver']:
 pretransport(Path(__file__).parent)
 print('PRETRANSPORT_ALL_CURRENT_RECEIPTS_AND_HASHES_PASS',flush=True)
argv=json.loads(subprocess.check_output(['/root/.local/bin/hermes','--print-runtime-command'],text=True))
expected="runpy.run_module('hermes_cli.main', run_name='__main__', alter_sys=True)"
assert isinstance(argv,list) and all(isinstance(x,str) for x in argv) and argv[-1].count(expected)==1
argv[-1]=argv[-1].replace(expected,"sys.argv="+repr([p]+sys.argv[1:])+";runpy.run_path(sys.argv[0],run_name='__main__')",1)
raise SystemExit(subprocess.call(argv))
