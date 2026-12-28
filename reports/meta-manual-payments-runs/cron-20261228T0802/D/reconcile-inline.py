import os, re, json, hashlib, sys, shutil
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from urllib.parse import urlparse, parse_qs
os.umask(0o077)
b=Path(__file__).resolve().parent; run=b.parent
repo=Path(shutil.which('hermes')).resolve().parents[2]; sys.path[:0]=[str(repo),'/root/mgs-agent/scripts']
from pm.environments import activate_dependencies
activate_dependencies(repo)
import requests
import mgs_google_workspace_auth as g
read=lambda p:json.loads(Path(p).read_text())
def save(p,v):
 with p.open('x') as f:json.dump(v,f,ensure_ascii=False,indent=2)
c=read(run/'contract-before.json'); first=read(run/'refresh_workbook.log'); plan=read(Path(first['run_dir'])/'plan.json')
job=next(x for x in read('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==c['cron_job_id']); previous=read(run/'job-before.json'); assert all(job[k]==previous[k] for k in ('last_dispatch','schedule','timezone')) and job['fire_claim']['by']==previous['fire_claim']['by']
v=read(b/'visual-inline.json'); aid=v['asset_id']; bm=v['business_id']; assert aid==v['payment_account_id'] and bm==c['business_id'] and {a['account_id'] for a in first['pending_ui']}=={aid}<=set(c['account_ids']) and not v['authentication_gate'] and not v['page_error']
orig=read(b/'scroll-receipt.json'); assert orig['account_requested']==aid and orig['status']=='read'
ax=b/'scroll-ax.json'; img=b/'scroll.png'; txt=b/'scroll.txt'; es=read(ax)['elements']; assert orig['billing_excerpt'].strip().splitlines()[:4]==['Date','Payment method','Amount','Status']
actual=orig['billing_excerpt'].strip().splitlines()[4:]; vis=v['transactions']; assert len(actual)==4*len(vis) and vis
for i,r in enumerate(vis):
 actual_date,actual_method,actual_amount,actual_status=actual[i*4:i*4+4]; assert (r['date'],r['method'].replace('•','·'),r['amount'],r['status'])==(actual_date,actual_method,actual_amount,actual_status); assert any(x.get('label')==actual_date and x.get('bounds',[0,0])[1]>500 for x in es)
assert vis[0]['status']=='Paid' and vis[0]['method']==v['latest_paid_card']
prior=read('/root/mgs-agent/data/meta-manual-payments/pc1-card-ledger.json')['accounts'][aid]; since=datetime.fromisoformat(prior['read_at']); cut=datetime.fromisoformat(plan['collected_at']); observed=datetime.fromisoformat(orig['read_at']); assert since<cut<=observed
account=next(x for x in plan['planned'] if x['id']==aid); tz=ZoneInfo(account['timezone']); assert account['name']==first['pending_ui'][0]['name']
g.load_env(); item=g._op_item_json(c['meta_token_item_id'],'MGS Conteúdo'); token=next(f['value'] for name in ('credential','token') for f in item['fields'] if name in {str(f.get('label','')).lower(),str(f.get('id','')).lower()} and f.get('value'))
def graph(path,params):
 assert path in ('me','act_'+aid+'/activities'); response=requests.get('https://graph.facebook.com/v26.0/'+path,params={**params,'access_token':token},timeout=45); body=response.json(); assert response.status_code==200 and 'error' not in body,(response.status_code,(body.get('error') or {}).get('code'));return body
assert graph('me',{'fields':'id'})['id']==c['meta_actor_id']
params={'business_id':bm,'category':'BUDGET','since':int(since.timestamp()),'until':int(observed.timestamp())+1,'fields':'event_time,event_type,extra_data','limit':100}; events=[]; cursors=set(); used=set()
while True:
 doc=graph('act_'+aid+'/activities',params)
 for e in doc.get('data',[]):
  et=datetime.fromisoformat(e['event_time']);
  if e['event_type']!='ad_account_billing_charge' or not since<et<=observed:continue
  x=e['extra_data']; x=json.loads(x) if isinstance(x,str) else x
  if x.get('type')!='payment_amount':continue
  day=et.astimezone(tz).date(); cents=Decimal(str(x['new_value'])); assert x['currency']=='USD'
  matched=[i for i,r in enumerate(vis) if r['status']=='Paid' and datetime.strptime(r['date'],'%b %d, %Y').date()==day and Decimal(r['amount'].replace('$','').replace(',',''))*100==cents]; assert len(matched)==1 and matched[0] not in used,('unmatched_or_duplicate_event',et.isoformat()); used.add(matched[0]); events.append(dict(time=et.isoformat(),local_day=day.isoformat(),cents=str(cents),currency='USD',evidence='unique_account_local_date_currency_amount_and_explicit_paid_card'))
 if not doc.get('paging',{}).get('next'):break
 cursor=doc['paging']['cursors']['after']; assert cursor not in cursors and len(cursors)<20; cursors.add(cursor); params['after']=cursor
assert 0 in used and any(datetime.fromisoformat(e['time'])<=cut for e in events)
rb={**orig,'text_path':str(txt),'elements_path':str(ax),'screenshot':str(img),'source':'verified_inline_paid_card','visual_ax_event_reconciliation':str(b/'events-reconciled.json')}; save(b/(aid+'-publish-input.json'),rb)
save(b/'events-reconciled.json',{aid:dict(events=events,prior_proof=prior,visual=v,sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ax,img,txt)},read_at=orig['read_at'])});print(json.dumps({'status':'card_events_matched', 'events':len(events)}))
