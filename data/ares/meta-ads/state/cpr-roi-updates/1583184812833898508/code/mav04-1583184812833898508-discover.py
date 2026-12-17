import json,runpy
from pathlib import Path
from datetime import datetime,timedelta,time
from zoneinfo import ZoneInfo
H=Path('/root/.hermes/profiles/ares'); B=Path('/root/mgs-agent'); T='1558147152528674957'; P='1558147066826334309'; A='2852476828464907'; J='1214246869484576890'; Q='1583184812833898508'
root=B/'data/ares/meta-ads/state/cpr-roi-updates'/Q
impl=runpy.run_path(str(H/'scripts/shein-g004-mavroa-cpr-roi-20261117.py')); save=impl['save']; load=impl['load']; mod=impl['module']; d=mod('current_daily_cpr',H/'scripts/shein-daily-report.py'); dc=d.Discord()
b=next(x for x in load(B/'data/ares/discord/shein-intraday-report-bindings.json')['bindings'] if x['thread_id']==T)
c=next(x for x in load(B/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json')['accounts'] if x['account_id']==A)
assert (b['account_id'],b['channel_id'],c['manager_discord_id'])==(A,P,J) and J in load(B/'data/authorized-users.json')['agents']['ares']['authorized_user_discord_ids']
origin=dc.verify([b]); q=dc.call('GET',f'/channels/{T}/messages/{Q}'); assert q['id']==Q and q['channel_id']==T and q['author']['id']==J and not q['author'].get('bot') and q['content']=='Me envie um relatório, a cada meia hora, até o final do dia, do custo por resultado e do ROI das campanhas que subi hoje'
auth=datetime.fromisoformat(q['timestamp']); root.mkdir(parents=True,exist_ok=True,mode=0o700)
save(root/'checkpoint.json',{'request_id':Q,'thread_id':T,'goal':'CPR e ROI das campanhas criadas até o pedido, 30 minutos até o fim do dia','stage':'discovery','next':'freeze and validate Meta and SB','timestamp':q['timestamp']})
r=d.Runner({'policy_id':Q},root,[b],auth.date().isoformat()); acct=r.source(root,'account-live',lambda:r.graph('act_'+A,{'fields':'id,name,currency,timezone_name,business{id}'})); assert (acct['id'],acct['name'],acct['currency'],acct['business']['id'])==('act_'+A,c['name'],'USD','155263197283282')
z=ZoneInfo(acct['timezone_name']); day=auth.astimezone(z).date(); cutoff=auth.astimezone(z); expiry=datetime.combine(day+timedelta(days=1),time.min,z)
assert datetime.now(z)<expiry
statuses=['ACTIVE','PAUSED','ARCHIVED','IN_PROCESS','WITH_ISSUES']
def discover():
 rows=r.paged('act_'+A+'/campaigns',{'fields':impl['META_FIELDS'],'filtering':json.dumps([{'field':'effective_status','operator':'IN','value':statuses}]),'limit':500}); assert all(x['account_id']==A for x in rows)
 hits={}
 for x in rows:
  ct=datetime.fromisoformat(x['created_time']); assert ct.tzinfo
  if ct.astimezone(z).date()==day and ct<=cutoff:
   assert hits.get(x['id'],x)==x;hits[x['id']]=x
 return {'total_visible_unique':len({x['id'] for x in rows}),'campaigns':list(hits.values()),'statuses':statuses}
e=r.source(root,'discovery',discover)
print(json.dumps({'account':acct,'cutoff':cutoff.isoformat(),'visible':e['total_visible_unique'],'candidates':[{k:x.get(k) for k in ('id','name','status','created_time')} for x in e['campaigns']]},ensure_ascii=False))
r.publishers(); pub=r.pub['mavroa.com']; assert pub['publisherId']
m={'request_id':Q,'requester_discord_id':J,'thread_id':T,'parent_id':P,'account_id':A,'account_name':acct['name'],'currency':acct['currency'],'timezone_name':str(z),'date':day.isoformat(),'expires_at':expiry.isoformat(),'request_time':q['timestamp'],'selection_cutoff':cutoff.isoformat(),'request_text':q['content'],'domain':'mavroa.com','publisher':pub,'mode':'finite_read_only_periodic_cpr_roi','meta_writes':False,'cohort_frozen':True,'dynamic_discovery':{'enabled':False,'future_creations':False,'future_changes':False},'discover_future_edits':False,'campaigns':[{**x,'number':x['name'].split(' - ')[0],'reasons':['created_today']} for x in e['campaigns']],'slots':[]}
assert all(x['number'].isdigit() and x['id'].isdigit() for x in m['campaigns']); assert not (root/'manifest.json').exists() or load(root/'manifest.json')==m
save(root/'authorization.json',{'origin':origin,'message_id':Q,'author_id':J,'content':q['content'],'timestamp':q['timestamp']});save(root/'manifest.json',m)
print(json.dumps({'frozen':len(m['campaigns']),'publisher_bound':True,'expires':m['expires_at']}))
