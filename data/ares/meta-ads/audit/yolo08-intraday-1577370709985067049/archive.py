import json,hashlib,shutil
from pathlib import Path
R=Path(__file__).parent;A=Path('/root/mgs-agent/data/ares/meta-ads/audit/yolo08-intraday-1577370709985067049');A.mkdir(parents=True,exist_ok=True,mode=0o700)
load=lambda p:json.loads(p.read_text())
q=load(R/'request.json');fin=load(R/'final-reconciliation.json');assert fin['status']=='COMPLETE_GET_VERIFIED_AND_RECONCILED'
root_names=['request.json','authorization.json','destinations-readback.json','preflight.json','publishers.json','collection-progress.json','sb-visible-rps-capture.json','acceptance.json','prepublication-qa.json','full-content-qa.json','approved-review.json','test-results.json','original-test-results.json','original-financial-test.log','gate-test-results.json','delivery-progress.json','final-reconciliation.json']
code=['intraday.py','launch.py','full_review.py','run_tests.py','approve.py','test_gate.py','archive.py','scoped-tests/test_shein_report_financial_source.py']
account_names=['account','account-observed-at','campaigns','campaigns-observed-at','insights','insights-observed-at','selected','sb','sb-observed-at','delay','delay-observed-at','daily','daily-observed-at','adsets','adsets-observed-at','ads','ads-observed-at','refresh-observed-at','model','receipt','report.parts','delivery']
files=[(Path(n),'reusable_code' if n in code else 'evidence') for n in root_names+code]
for b in q['bindings']:
 aid=b['account_id'];files +=[(Path(aid)/(n+'.json'),'evidence') for n in account_names]
 files +=[(Path(aid)/'report.md','report')]+[(Path(aid)/f'delivery-intent-{i}.json','evidence') for i in range(fin['integral_parts'])]
files +=[(p.relative_to(R),'evidence') for p in R.glob('rps-page-*.json')]
files +=[(p.relative_to(R),'test_log') for p in R.glob('test_*.py.log')]
assert len(files)==len({str(p) for p,_ in files})
manifest=[]
for rel,role in files:
 src=R/rel;assert src.exists(),str(rel)
 dst=A/rel;dst.parent.mkdir(parents=True,exist_ok=True,mode=0o700);shutil.copyfile(src,dst);dst.chmod(0o600)
 digest=hashlib.sha256(src.read_bytes()).hexdigest();assert hashlib.sha256(dst.read_bytes()).hexdigest()==digest
 manifest.append({'source':str(src),'path':str(dst),'role':role,'sha256':digest})
res={'status':'ARCHIVED_HASH_VERIFIED','request_id':q['source_message_id'],'source_root':str(R),'files':manifest,'session_excluded':True,'tests_run':sum(s['tests_run'] for s in load(R/'test-results.json')['suites'])+load(R/'gate-test-results.json')['tests_run']}
(A/'artifact-manifest.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(json.dumps({'status':res['status'],'files':len(manifest),'tests_run':res['tests_run'],'archive':str(A)}))
