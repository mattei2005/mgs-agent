import hashlib,json,os,re,sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
import requests
sys.path.insert(0,'/root/mgs-agent/scripts')
import mgs_google_workspace_auth as g
os.umask(0o077)
d=Path(__file__).resolve().parent;b=d.parent
load=lambda p:json.loads(Path(p).read_text())
def save(p,value):
    with (d/p).open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2)
c=load(b/'contract-before.json'); plan_path=Path(load(b/'refresh_workbook.log')['run_dir'])/'plan.json'; plan=load(plan_path)
q,=plan['pending_ui'];aid=q['account_id']; row=next(p for p in plan['planned'] if p['id']==aid)
route=load(d/'from-accounts.log'); orig=Path(route['receipt']); r=load(orig)
assert aid in c['account_ids'] and aid==r['account_requested'] and r['status']=='read'
assert load(orig.parent/'tab-cleanup.json')['status']=='own_tab_closed'
assert (c['business_id'],aid)==('155263197283282','1062446663435585')
pixels=[('Dec 31, 2026','American Express ···· 1003','$1,192.00','Paid'),('Dec 23, 2026','American Express ···· 1003','$900.00','Paid'),('Dec 18, 2026','American Express ···· 1003','$1,192.00','Paid')]
marker='\nDate\nPayment method\nAmount\nStatus\n'; text=Path(r['text_path']).read_text(); assert text.split(marker,1)[1].split('\nView all activity',1)[0].strip().splitlines()==[y for x in pixels for y in x]
ax=load(r['elements_path']); assert all(z in [x.get('label') for x in ax['elements']] for xs in pixels for z in xs)
r['visual_verification']={'business_id':c['business_id'],'asset_id':aid,'payment_account_id':aid,'pixel_ax_parity':True,'rows':pixels,'image_inspected':True}
old=load('/root/mgs-agent/data/meta-manual-payments/pc1-card-ledger.json')['accounts'][aid]
start=datetime.fromisoformat(old['read_at']); cutoff=datetime.fromisoformat(plan['collected_at']); until=datetime.fromisoformat(r['read_at']); assert start<cutoff<until
zone=ZoneInfo(row['timezone']);g.load_env();obj=g._op_item_json(c['meta_token_item_id'],'MGS Conteúdo'); token=next(f['value'] for k in ['credential','token'] for f in obj['fields'] if f.get('value') and (f.get('id','').lower()==k or f.get('label','').lower()==k));s=requests.Session()
def get(path,params):
    try: p=s.get('https://graph.facebook.com/v26.0/'+path,params={**params,'access_token':token},timeout=50)
    except requests.RequestException as e:raise RuntimeError(type(e).__name__) from None
    body=p.json(); assert p.status_code==200 and 'error' not in body,('meta_read_failed',p.status_code,(body.get('error') or {}).get('code'));return body
assert get('me',{'fields':'id'})['id']==c['meta_actor_id']
identity=get('act_'+aid,{'fields':'account_id,currency,timezone_name,business'});assert (identity['account_id'],identity['currency'],identity['timezone_name'],identity['business']['id'])==(aid,'USD',row['timezone'],c['business_id'])
params={'fields':'event_type,event_time,extra_data','business_id':c['business_id'],'category':'BUDGET','limit':100,'since':int(start.timestamp()),'until':int(until.timestamp())}; events=[]; pages=0
while True:
    page=get('act_'+aid+'/activities',params);pages+=1
    for event in page['data']:
        at=datetime.fromisoformat(event['event_time']);
        if event['event_type']!='ad_account_billing_charge' or not(start<at<=until):continue
        x=event.get('extra_data');x=json.loads(x) if isinstance(x,str) else x
        assert x.get('type')=='payment_amount' and re.fullmatch(r'\d+',str(x.get('new_value'))), ('unexpected_event_shape',sorted(x))
        v=Decimal(str(x['new_value']))/100; date=at.astimezone(zone).date(); matches=[p for p in pixels if datetime.strptime(p[0],'%b %d, %Y').date()==date and Decimal(p[2][1:].replace(',',''))==v and p[3]=='Paid']
        assert len(matches)==1 and re.fullmatch(r'American Express ···· \d{4}',matches[0][1]),('event_instrument_not_unique',date.isoformat(),len(matches))
        events.append({'time':event['event_time'],'date':date.isoformat(),'amount':str(v),'instrument':matches[0][1],'window':'initial' if at<=cutoff else 'during_ui','reference_sha256':hashlib.sha256(str(x.get('transaction_id','')).encode()).hexdigest() if x.get('transaction_id') else None})
    if not page.get('paging',{}).get('next'):break
    assert pages<20;params['after']=page['paging']['cursors']['after']
assert any(e['window']=='initial' for e in events) and len({(e['date'],e['amount']) for e in events})==len(events)
assert max(events,key=lambda e:e['time'])['date']==datetime.strptime(pixels[0][0],'%b %d, %Y').date().isoformat()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
save(aid+'-publish-input.json',r)
paths=[orig,plan_path,orig.parent/'exact-account-list-row.png',*[Path(r[k]) for k in ('screenshot','text_path','elements_path')],d/(aid+'-publish-input.json')]
save('events-reconciled.json',{aid:{'read_at':r['read_at'],'pages':pages,'events':events,'sha256':{str(p):sha(p) for p in paths}}})
print(json.dumps({'status':'unique_paid_card_matches','events':len(events),'pages':pages,'pending_account':aid,'meta_mutations':0}))
