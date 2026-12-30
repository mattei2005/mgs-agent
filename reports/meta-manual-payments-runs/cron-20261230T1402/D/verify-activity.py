import json,re,sys,os,shutil,hashlib
from pathlib import Path
from datetime import datetime,timezone,date
from decimal import Decimal
from zoneinfo import ZoneInfo
import requests
sys.path.insert(0,'/root/mgs-agent/scripts')
import mgs_google_workspace_auth as g
B=Path(__file__).resolve().parent; run=B.parent
ld=lambda p:json.loads(Path(p).read_text()); cn=ld(run/'contract-before.json'); metrics=ld(run/'refresh_workbook.log'); plan=ld(Path(metrics['run_dir'])/'plan.json'); h=Path('/root/mgs-agent/data/meta-manual-payments'); original=ld(h/'pc1-card-ledger.json')['accounts']; bind=ld(B/'visual-input.json')
expected={e['account_id'] for e in metrics['pending_ui']}; assert set(bind)==expected<=set(cn['account_ids']); slot=datetime.fromisoformat(ld(run/'job-before.json')['last_dispatch']['scheduled_at']); cutoff=datetime.fromisoformat(plan['collected_at']); assert slot<=cutoff
ps={p['id']:p for p in plan['planned']}
g.load_env(); obj=g._op_item_json(cn['meta_token_item_id'],'MGS Conteúdo'); tok=next(f['value'] for label in ('credential','token') for f in obj['fields'] if label in {str(f.get('label','')).lower(),str(f.get('id','')).lower()} and f.get('value'))
def graph(path,params):
 assert path=='me' or path in {'act_'+aid+'/activities' for aid in expected}; r=requests.get('https://graph.facebook.com/v26.0/'+path,params={**params,'access_token':tok},timeout=45); d=r.json(); assert r.status_code==200 and 'error' not in d,(r.status_code,(d.get('error') or {}).get('code'));return d
assert graph('me',{'fields':'id'})['id']==cn['meta_actor_id']; evidence={}
def save(path,data):
 with path.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2)
for aid,v in bind.items():
 assert (v['asset_id'],v['payment_account_id'],v['business_id'],v['auth_gate'],v['page_error'])==(aid,aid,cn['business_id'],False,False)
 ax=B/v['ax']; png=B/v['png']; els=ld(ax)['elements']; name=ps[aid]['name']; raw=ld(B/(aid+'-receipt.json')); assert v['account_name']==name and v['read_at']==raw['read_at'] and raw['account_requested']==aid and Path(raw['screenshot'])==png; assert sum(x.get('label')==name+' ('+aid+')' and x.get('role')=='ComboBox' for x in els)==1
 grouped={}
 for el in els:
  if el['role']=='DataItem' and len(el.get('bounds',[]))==4: grouped.setdefault(el['bounds'][1],[]).append((el['bounds'][0],el['label']))
 rows=[]
 for _, cells in sorted(grouped.items()):
  labels=[s for x,s in sorted(cells)];
  if len(labels)<5 or not re.fullmatch(r'[A-Za-z]{3} \d{1,2}, \d{4}',labels[1]):continue
  ref,day,amount,method,status=labels[:5]; assert re.fullmatch(r'\d{10,}-\d{10,}',ref); method=re.sub(r' [A-Z0-9]{10}$','',method.replace('\xa0',' ')); rows.append((ref,day,method,amount,status))
 assert [list(r[1:]) for r in rows]==v['transactions']; assert all(r[-1]=='Paid' and r[2].startswith('American Express ···· ') for r in rows)
 prior=original[aid]; since=datetime.fromisoformat(prior['read_at']); now=datetime.now().astimezone(); read_at=datetime.fromisoformat(v['read_at']); assert since < cutoff < read_at <= now
 params={'business_id':cn['business_id'],'category':'BUDGET','since':int(since.timestamp()),'until':int(now.timestamp()),'fields':'event_time,event_type,extra_data','limit':100}; events=[]; seen=set()
 while True:
  doc=graph('act_'+aid+'/activities',params)
  for e in doc.get('data',[]):
   et=datetime.fromisoformat(e['event_time']);
   if e['event_type']!='ad_account_billing_charge' or et<=since:continue
   extra=e['extra_data']; extra=json.loads(extra) if isinstance(extra,str) else extra; refs=set(re.findall(r'(?<![0-9-])[0-9]{10,}-[0-9]{10,}(?![0-9-])',json.dumps(extra))); cents=Decimal(str(extra['new_value'])); local_day=et.astimezone(ZoneInfo(ps[aid]['timezone'])).date()
   matches=[r for r in rows if {r[0]}==refs and datetime.strptime(r[1],'%b %d, %Y').date()==local_day and Decimal(r[3].replace('$','').replace(',',''))*100==cents]; assert len(matches)==1 and extra['currency']=='USD' and et<=read_at,('missing_or_later_event',aid,et.isoformat()); assert matches[0][0] not in seen; seen.add(matches[0][0]);events.append({'ref':matches[0][0],'time':et.isoformat(),'local_day':str(local_day),'cents':str(cents),'currency':'USD'})
  if not doc.get('paging',{}).get('next'): break
  params['after']=doc['paging']['cursors']['after']
 assert any(datetime.fromisoformat(e['time'])<=cutoff for e in events) and rows[0][0] in seen
 evidence[aid]={'events':events,'prior_proof':prior,'visual':v,'sha256':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in (ax,png)},'read_at':read_at.isoformat()}
for aid, ev in evidence.items():
 v=ev['visual']; text=(B/(aid+'-projection.txt')); rec=(B/(aid+'-publish-input.json'))
 with text.open('x') as f:f.write('\nDate\nPayment method\nAmount\nStatus\n'+'\n'.join(y for row in v['transactions'] for y in row)+'\nView all activity\n')
 save(rec,{'status':'read','account_requested':aid,'read_at':v['read_at'],'text_path':str(text),'elements_path':str(B/v['ax']),'screenshot':str(B/v['png']),'source':'verified_paid_card_activity_projection','visual_ax_event_reconciliation':str(B/'events-reconciled.json')})
save(B/'events-reconciled.json',evidence); print(json.dumps({'status':'exact_billing_events_matched','accounts':len(evidence),'events':sum(len(v['events']) for v in evidence.values()),'meta_writes':0,'sheets_writes':0}))
