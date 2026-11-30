import json,sys,os,importlib.util,subprocess,copy,hashlib
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
BASE=Path('/root/mgs-agent');HOME=Path('/root/.hermes/profiles/ares');AUDIT=BASE/'data/ares/meta-ads/audit/yolo09-cron-1576795371005288541';ROOT=AUDIT/'live-smoke';ROOT.mkdir(exist_ok=True);A='2392553118185242';T='1576794693788762193';MODE=sys.argv[1]
sp=importlib.util.spec_from_file_location('yolo09_intraday_smoke',HOME/'scripts/shein-intraday-report.py');m=importlib.util.module_from_spec(sp);sys.modules[sp.name]=m;sp.loader.exec_module(m);daily=m.daily
bindings=[b for b in daily.load(BASE/'data/ares/discord/shein-intraday-report-bindings.json')['bindings'] if b['account_id']==A and b['thread_id']==T];assert len(bindings)==1
policy=daily.load(m.POLICY);today=datetime.now(ZoneInfo('America/New_York')).date().isoformat();reqpath=ROOT/'request.json'
if not reqpath.exists():daily.save(reqpath,{'request_id':'ares-yolo09-g004-report-enrollment-1576795371005288541','source_message_id':'1576795371005288541','permission_approval_message_id':'1576796146297209004','bindings':bindings,'date':today,'policy':policy,'slot':'23:31','no_publication':True})
if MODE=='init':
 print(json.dumps({'stage':'init','date':today,'bindings':len(bindings),'no_publication':True}));sys.exit(0)
req=daily.load(reqpath);assert req['date']==today and req['bindings']==bindings and req['no_publication'];runner=m.Runner(policy,ROOT,bindings,today,req['slot'])
if MODE=='collect':
 runner.collect();print(json.dumps({'stage':'collect','progress':daily.load(ROOT/'collection-progress.json')}))
elif MODE=='ui':
 p=subprocess.run(['xvfb-run','-a','/root/mgs-agent/.venv-sb/bin/python',str(HOME/'scripts/shein-daily-rps-ui.py'),'--root',str(ROOT),'--preset','Today','--session',str(HOME/'cache/scratch/yolo09-enrollment-rps-session.json')],capture_output=True,text=True,timeout=900)
 daily.save(ROOT/'ui-result.json',{'returncode':p.returncode,'stdout':p.stdout[-2000:],'stderr':p.stderr[-2000:]});assert p.returncode==0,(p.returncode,p.stdout[-500:],p.stderr[-500:]);cap=daily.load(ROOT/'sb-visible-rps-capture.json');assert cap['complete'] and cap['data_date']==today;print(json.dumps({'stage':'ui','complete':cap['complete'],'target_rows':len(cap['rows'])}))
elif MODE=='render':
 runner.refresh();runner.materialize();campaigns=m.validate_models(ROOT,bindings,today,req['slot']);model=daily.load(ROOT/A/'model.json');runner.layout.validate_financial_source(model,runner.layout.policy())
 for desc,altered,dest in [('wrong_thread',model,'1576794257233154060'),('wrong_account',{**model,'account':{**model['account'],'id':'act_0000000000000000'}},T)]:
  blocked=False
  try:runner.layout.check_thread_binding(altered,dest)
  except Exception:blocked=True
  assert blocked,'negative binding was not rejected '+desc
 text=(ROOT/A/'report.md').read_text();assert 'Yolokfx-US-SHEIN-EN-09-G004' in text
 result={'pass':True,'account_id':A,'thread_id':T,'campaigns':campaigns,'date':today,'currency':model['account']['currency'],'timezone':model['account']['timezone_name'],'financial_source_validated':True,'negative_wrong_thread_rejected':True,'negative_wrong_account_rejected':True,'renderer_receipt':daily.load(ROOT/A/'receipt.json'),'publication_count':0,'report_sha256':hashlib.sha256(text.encode()).hexdigest(),'observed_at':daily.now()};daily.save(ROOT/'validation.json',result);print(json.dumps({k:v for k,v in result.items() if k!='renderer_receipt'}))
else:raise ValueError('unknown phase')
