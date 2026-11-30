"""Single-account live enrollment smoke, never publishes or mutates Meta/SB."""
import sys,json,importlib.util
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path('/root/mgs-agent/data/ares/meta-ads/audit/yolo11-cron-1576795382598606849/live-smoke-final')
ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
spec=importlib.util.spec_from_file_location('intraday_enrollment','/root/.hermes/profiles/ares/scripts/shein-intraday-report.py')
assert spec and spec.loader
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
B={'account_id':'1667350644977659','account_name':'Yolokfx-US-SHEIN-EN-11-G003','manager_code':'g003','thread_id':'1576794257233154060','channel_id':'1558146737108033577','thread_name':'📈Yolokfx Conta 11 Intraday'}
mode=sys.argv[1];assert mode in ('init','collect','render')
p=ROOT/'request.json'
if not p.exists():
 m.daily.save(p,{'bindings':[B],'date':datetime.now(ZoneInfo('America/New_York')).date().isoformat(),'source_message_id':'1576795382598606849','permission_approval_message_id':'1576796160209981504','mode':'enrollment_validation_no_publish'})
req=m.daily.load(p);day=req['date'];assert day==datetime.now(ZoneInfo('America/New_York')).date().isoformat()
policy=m.daily.load(m.POLICY);r=m.Runner(policy,ROOT,[B],day,'23:31')
if mode=='init':print(json.dumps({'status':'SMOKE_INITIALIZED','date':day,'account_id':B['account_id']}))
elif mode=='collect':
 r.publishers();result=r.collect_account(B);m.daily.save(ROOT/'collection-progress.json',[result]);print(json.dumps(result))
else:
 r.refresh();r.materialize();n=m.validate_models(ROOT,[B],day,'23:31')
 model=m.daily.load(ROOT/B['account_id']/'model.json');parts=m.daily.load(ROOT/B['account_id']/'report.parts.json')
 assert len(model['history_dates'])==7 and len(set(model['history_dates']))==7
 assert {x['id'] for x in model['rows']}==set(m.daily.load(ROOT/B['account_id']/'selected.json'))
 for wrong in ['1558146852854169650','unknown-thread']:
  try:r.layout.check_thread_binding(model,wrong)
  except r.layout.LayoutError:pass
  else:raise AssertionError('Wrong destination accepted')
 bad=json.loads(json.dumps(model));bad['account']['id']='act_0'
 try:r.layout.check_thread_binding(bad,B['thread_id'])
 except r.layout.LayoutError:pass
 else:raise AssertionError('Wrong account accepted')
 receipt={'status':'LIVE_SMOKE_RENDER_VALIDATED','account_id':B['account_id'],'thread_id':B['thread_id'],'campaigns':n,'parts':len(parts),'date':day,'wrong_thread_rejected':True,'wrong_account_rejected':True,'published':False,'meta_campaign_writes':0,'dashboard_writes':0}
 m.daily.save(ROOT/'validation.json',receipt);print(json.dumps(receipt))
