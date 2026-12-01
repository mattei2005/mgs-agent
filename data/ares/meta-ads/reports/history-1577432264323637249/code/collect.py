#!/usr/bin/env python3
"""Account-bound, resumable read-only historical collection. No campaign writes."""
import os,json,importlib.util,sys
from pathlib import Path
from datetime import datetime,timedelta,date
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
os.environ['ARES_META_GRAPH_VERSION']='v26.0'
ROOT=Path('/root/mgs-agent/data/ares/meta-ads/reports/history-1577432264323637249')
ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
AID='1583000095650153'
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def stamp():return datetime.now(ZoneInfo('America/New_York')).isoformat()
def save(name,data):
 p=ROOT/(name+'.json');temp=p.with_suffix('.tmp');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2));temp.chmod(0o600);temp.replace(p)
def source(name,fn):
 p=ROOT/(name+'.json')
 if p.exists():return json.loads(p.read_text())['data']
 d=fn();save(name,{'observed_at':stamp(),'data':d});return d
m=module('meta','/root/mgs-agent/scripts/ares-meta-common.py')
t,_=m.get_token_from_1password('Meta BISU - CAR+SHEIN - Digital Trust - G001-G006')
def graph(path,params):
 st,d,_=m.graph_get(path,t,params)
 if st!=200:raise RuntimeError(json.dumps({'http':st,'error':m.safe_meta_error(d)}))
 if isinstance(d,dict) and isinstance(d.get('paging'),dict):
  for key in ('next','previous'):
   if key in d['paging']:d['paging'][key]=bool(d['paging'][key])
 return d
def paged(name,path,params):
 rows=[];cursor=None;seen=set();page=0
 while True:
  q=dict(params)
  if cursor:q['after']=cursor
  d=source(name+'-page-'+str(page),lambda:graph(path,q));rows.extend(d.get('data',[]))
  if not d.get('paging',{}).get('next'):break
  cursor=d.get('paging',{}).get('cursors',{}).get('after');assert cursor and cursor not in seen
  seen.add(cursor);page+=1;assert page<200
 return rows
account=source('account',lambda:graph('act_'+AID,{'fields':'id,name,currency,timezone_name,business,account_status'}))
assert account['id']=='act_'+AID and account['name']=='Yolokfx-US-SHEIN-EN-02-G006' and account['currency']=='USD' and account['business']['id']=='155263197283282'
if not (ROOT/'request.json').exists():
 today=datetime.now(ZoneInfo(account['timezone_name'])).date();until=today-timedelta(days=1);since=until-timedelta(days=89)
 save('request',{'source_message_id':'1577432264323637249','source_thread_id':'1558147479432601670','requester_discord_id':'1055570806945620030','account_id':AID,'started_at':stamp(),'since':since.isoformat(),'until':until.isoformat(),'days':90,'mode':'read_only','ranking':'net_profit_desc_then_real_roi_desc; aggregate complete window; separate missing financials','meta_writes':0})
request=json.loads((ROOT/'request.json').read_text());since=date.fromisoformat(request['since']);until=date.fromisoformat(request['until'])
print('PERIOD',since,until,flush=True)
mode=sys.argv[1]
if mode=='meta':
 for label,statuses in [('current',['ACTIVE','PAUSED','IN_PROCESS','WITH_ISSUES']),('terminal',['ARCHIVED'])]:
  rows=paged('campaigns-'+label,'act_'+AID+'/campaigns',{'fields':'id,account_id,name,status,effective_status,created_time,bid_strategy','effective_status':json.dumps(statuses),'limit':100})
  save('campaigns-'+label,{'observed_at':stamp(),'data':rows});print(label,len(rows),flush=True)
 fields='account_id,campaign_id,campaign_name,spend,impressions,clicks,inline_link_clicks,actions,action_values,purchase_roas'
 agg=paged('meta-total','act_'+AID+'/insights',{'level':'campaign','time_range':json.dumps({'since':since.isoformat(),'until':until.isoformat()}),'fields':fields,'use_unified_attribution_setting':'true','limit':500})
 save('meta-total',{'observed_at':stamp(),'data':agg});print('META campaign aggregates',len(agg),flush=True)
 total=source('meta-account-total',lambda:graph('act_'+AID+'/insights',{'level':'account','time_range':json.dumps({'since':since.isoformat(),'until':until.isoformat()}),'fields':'account_id,spend,impressions,clicks','limit':10}))
 print('META ACCOUNT',total.get('data'),flush=True)
 cm={x['id']:x for label in ['current','terminal'] for x in json.loads((ROOT/('campaigns-'+label+'.json')).read_text())['data']}
 missing={x['campaign_id'] for x in agg}-set(cm)
 for cid in sorted(missing):
  r=source('campaign-'+cid,lambda:graph(cid,{'fields':'id,account_id,name,status,effective_status,created_time,bid_strategy'}));assert r['account_id']==AID;cm[cid]=r
 save('campaigns-all',{'observed_at':stamp(),'data':list(cm.values())});print('META COMPLETE',len(cm),'missing recovered',len(missing),flush=True)
elif mode=='sb':
 sb=module('sb','/root/mgs-agent/scripts/ares-smartbidding-common.py')
 st,companies,_=sb.api_request('GET','/company');assert st==200
 ps=[p for c in companies for p in c.get('publishers',[]) if urlsplit(p.get('url','')).hostname=='yolokfx.com'];assert len(ps)==1
 pub=ps[0];save('publisher',{'publisherId':pub['publisherId'],'name':pub['name'],'url':pub['url']})
 start=since
 while start<=until:
  end=min(start+timedelta(days=13),until);name='sb-'+start.isoformat()+'-'+end.isoformat()
  def query():
   st,d,_=sb.api_request('POST','/report/performance_per_campaigns',payload={'initialDate':start.isoformat()+'T00:00:00.000Z','finalDate':end.isoformat()+'T23:59:59.999Z','publishers':[pub['publisherId']],'currency':'USD'})
   assert st in (200,201),f'SB HTTP {st}';assert isinstance(d,list)
   out=[r for r in d if str(r.get('CUSTOMER_ID','')).removeprefix('act_')==AID and start.isoformat()<=str(r.get('DATE',''))[:10]<=end.isoformat() and r.get('DOMAIN') in (pub['name'],'yolokfx.com') and r.get('PUBLISHER')==pub['publisherId']]
   return out
  rows=source(name,query);print(name,'rows',len(rows),'keys',list(rows[0]) if rows and start==since else '',flush=True)
  start=end+timedelta(days=1)
 print('SB COMPLETE',flush=True)
elif mode=='final-check':
 model=json.loads((ROOT/'model.json').read_text());ids=[r['campaign_id'] for r in model['top50']]
 def statuses():
  st,res,_=m.graph_batch_get(t,[{'path':cid,'params':{'fields':'id,account_id,name,status,effective_status'}} for cid in ids]);assert st==200 and len(res)==len(ids)
  out=[]
  for item in res:
   assert item['code']==200;row=item['body'];assert row['account_id']==AID and row['id'] in ids;out.append(row)
  assert len({x['id'] for x in out})==50;return out
 rows=source('top50-final-status',statuses);print('FINAL STATUS',len(rows),flush=True)
 sb=module('sb','/root/mgs-agent/scripts/ares-smartbidding-common.py');pub=json.loads((ROOT/'publisher.json').read_text())
 def no_activity():
  day=since.isoformat();st,d,_=sb.api_request('POST','/report/performance_per_campaigns',payload={'initialDate':day+'T00:00:00.000Z','finalDate':day+'T23:59:59.999Z','publishers':[pub['publisherId']],'currency':'USD'});assert st in (200,201) and isinstance(d,list)
  return [r for r in d if str(r.get('CUSTOMER_ID','')).removeprefix('act_')==AID and r.get('DATE')==day and r.get('PUBLISHER')==pub['publisherId']]
 print('GAP SB',len(source('no-activity-sb',no_activity)),flush=True)
 print('GAP META',source('no-activity-meta',lambda:graph('act_'+AID+'/insights',{'time_range':json.dumps({'since':since.isoformat(),'until':since.isoformat()}),'fields':'account_id,spend,impressions','level':'account'})),flush=True)
elif mode=='daily':
 start=since
 while start<=until:
  end=min(start+timedelta(days=29),until);name='meta-daily-campaign-'+start.isoformat()+'-'+end.isoformat()
  rows=paged(name,'act_'+AID+'/insights',{'level':'campaign','time_increment':1,'time_range':json.dumps({'since':start.isoformat(),'until':end.isoformat()}),'fields':'account_id,campaign_id,date_start,date_stop,spend,impressions','use_unified_attribution_setting':'true','limit':500})
  save(name,{'observed_at':stamp(),'data':rows});print(name,len(rows),flush=True)
  start=end+timedelta(days=1)
 sb=module('sb','/root/mgs-agent/scripts/ares-smartbidding-common.py');pub=json.loads((ROOT/'publisher.json').read_text())
 def delay():
  st,d,_=sb.api_request('POST','/estimated/delay',payload={'publisherIds':[pub['publisherId']],'currency':'USD'});assert st in (200,201);return d
 print('DELAY',source('delay',delay),flush=True)
elif mode=='audit':
 daily=paged('meta-daily-account','act_'+AID+'/insights',{'level':'account','time_increment':1,'time_range':json.dumps({'since':since.isoformat(),'until':until.isoformat()}),'fields':'account_id,date_start,date_stop,spend,impressions','limit':100})
 save('meta-daily-account',{'observed_at':stamp(),'data':daily});print('META DAILY',len(daily),flush=True)
 sb=module('sb','/root/mgs-agent/scripts/ares-smartbidding-common.py');pub=json.loads((ROOT/'publisher.json').read_text())
 def audit_query():
  st,d,_=sb.api_request('POST','/report/performance_per_campaigns',payload={'initialDate':since.isoformat()+'T00:00:00.000Z','finalDate':until.isoformat()+'T23:59:59.999Z','publishers':[pub['publisherId']],'currency':'USD'})
  assert st in (200,201) and isinstance(d,list)
  return [r for r in d if str(r.get('CUSTOMER_ID','')).removeprefix('act_')==AID and since.isoformat()<=str(r.get('DATE',''))[:10]<=until.isoformat() and r.get('PUBLISHER')==pub['publisherId'] and r.get('DOMAIN') in (pub['name'],'yolokfx.com')]
 rows=source('sb-audit-full',audit_query);print('SB INDEPENDENT',len(rows),flush=True)
else:raise ValueError('mode')
