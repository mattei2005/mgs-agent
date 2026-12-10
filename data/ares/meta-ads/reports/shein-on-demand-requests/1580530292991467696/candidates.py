from intraday import *
from collections import defaultdict, Counter
from decimal import Decimal, ROUND_HALF_UP
import hashlib, re
P=R/AID
fin=d.module('fin_exact', H/'scripts/shein_financial_source.py')
def read(n):return d.load(P/(n+'.json'))
def stamp(n):return read(n+'-observed-at')['observed_at']

def supplement_sources():
 r=runner(); dates=r.dates; end=datetime.now(ZoneInfo(read('account')['timezone_name'])); start=datetime.fromisoformat(dates[0]).replace(tzinfo=end.tzinfo)
 r.source(P,'week-meta',lambda:r.paged('act_'+AID+'/insights',{'level':'campaign','time_increment':1,'time_range':json.dumps({'since':dates[0],'until':dates[-1]}),'fields':'campaign_id,date_start,date_stop,impressions,spend','use_unified_attribution_setting':'true','limit':500}))
 try:
  r.source(P,'recent-status-events',lambda:[{k:x[k] for k in ('event_type','event_time','object_id','extra_data') if k in x} for x in r.paged('act_'+AID+'/activities',{'since':start.isoformat(),'until':end.isoformat(),'fields':'event_time,event_type,object_id,extra_data','category':'CAMPAIGN','limit':100}) if x.get('event_type')=='update_campaign_run_status'])
 except (RuntimeError,AssertionError) as e:
  d.save(P/'events-limitation.json',{'status':'unavailable','reason':type(e).__name__,'observed_at':d.now()})
 print('Cobertura Meta diária disponível:',len(read('week-meta')))

def latest_pauses(events, ids, dates, zone, cutoff):
 out={}
 for e in events:
  cid=str(e.get('object_id'));raw=e.get('extra_data')
  if cid not in ids or e.get('event_type')!='update_campaign_run_status': continue
  if isinstance(raw,str):
   try: raw=json.loads(raw)
   except ValueError: continue
  if not isinstance(raw,dict) or not isinstance(raw.get('run_status'),dict):continue
  n=str(raw['run_status'].get('new_value')); old=str(raw['run_status'].get('old_value'))
  if (old,n) not in (('1','15'),('15','1')):continue
  t=datetime.fromisoformat(e['event_time']).astimezone(zone)
  if t.date().isoformat() not in dates or t>cutoff:continue
  if cid not in out or t>out[cid][0]: out[cid]=(t,n)
 return {c:t for c,(t,n) in out.items() if n=='15'}

def metrics(rows):
 inv=fin.sum_metric(rows,'INVESTIMENT'); est=fin.sum_metric(rows,'REVENUE_ESTIMATED'); net=fin.sum_metric(rows,'NET_REVENUE')
 return {'inv':inv,'est':est,'net':net,'roi_e':fin.roi(est,inv),'roi_real':fin.roi(net,inv)}

def pct(v):return 'n/d' if v is None else v.quantize(Decimal('.01'),rounding=ROUND_HALF_UP).__format__('f').replace('.',',')+'%'
def money(v):return 'n/d' if v is None else (f'US$ {v:,.2f}'.replace(',','X').replace('.',',').replace('X','.'))
def daylabel(s):return date.fromisoformat(s).strftime('%d/%m')
def shortname(c):
 n=re.match(r'\d+',c['name']); assert n
 cp=re.search(r'\bCOPY[\s-]*(\d+)',c['name'],re.I)
 return n[0]+(' CP'+cp[1] if cp else '')

def compute(cs,group,mday,dates,events):
 ids={x['id'] for x in cs};out=[];cov={'no_prior_valid_roi_e':0,'no_prior_sb_investment':0,'active_meta_prior_roi_e_missing':0,'meta_days_missing_roi_e':0,'valid_prior_days':0}
 for c in cs:
  cid=c['id']; v=[{'day':dt,**metrics(group[cid,dt]),'meta':mday.get((cid,dt),False)} for dt in dates]; prev=v[:-1]
  vals=[x for x in prev if x['roi_e'] is not None]; good=[x for x in vals if x['roi_e']>25]; miss=sum(1 for x in prev if x['meta'] and x['roi_e'] is None)
  cov['valid_prior_days']+=len(vals);cov['no_prior_valid_roi_e']+=not vals;cov['no_prior_sb_investment']+=not any(x['inv'] is not None and x['inv']>0 for x in prev);cov['active_meta_prior_roi_e_missing']+=miss>0;cov['meta_days_missing_roi_e']+=miss
  if not good:continue
  spend=sum((x['inv'] for x in vals),Decimal(0));rev=sum((x['est'] for x in vals),Decimal(0));balanced=fin.roi(rev,spend)
  peak=max(good,key=lambda x:(x['roi_e'],x['inv'],x['day']))
  prior_rows=[x for x in prev if x['inv'] is not None and x['inv']>0]
  t=events.get(cid)
  out.append({'id':cid,'name':c['name'],'number':shortname(c),'all_days':v,'above':len(good),'valid':len(vals),'peak':peak,'period_roi_e':balanced,'period_inv':spend,'period_est':rev,'missing_spend_days':len(prior_rows)-len(vals),'pause_at':t.isoformat() if t else None,'prior_includes_pause_day':bool(t and any(x['day']>=t.date().isoformat() for x in good))})
 out.sort(key=lambda x:(-x['above'],-x['period_roi_e'],-x['period_inv'],x['number'],x['id']))
 assert len(ids)==len(cs) and len({x['id'] for x in out})==len(out)
 verified={c for c in ids if any(metrics(group[c,dt])['roi_e'] is not None and 4*metrics(group[c,dt])['est']>5*metrics(group[c,dt])['inv'] for dt in dates[:-1])}
 assert verified=={x['id'] for x in out}
 return out,cov

def build():
 r=runner(True); q=request(); days=r.dates; cs=read('paused-final'); sb=read('sb'); a=read('account'); zone=ZoneInfo(a['timezone_name']); s=stamp('sb'); status=stamp('paused-final'); ids={x['id'] for x in cs}
 assert r.layout.financial_source_rule({'account':a,'source_timestamps':{'sb':s}},r.layout.policy())
 source=fin.scoped_evidence(sb,AID,days);group=defaultdict(list)
 for x in source:
  cid=str(x['CAMPAIGN_ID']);
  if cid in ids:group[cid,x['DATE']].append(x)
 mday={}
 for x in read('week-meta'):
  key=(x['campaign_id'],x['date_start']);assert key not in mday and key[1] in days and x['date_stop']==key[1]
  mday[key]=Decimal(x['spend'])>0 or int(x['impressions'])>0
 ev=(P/'recent-status-events.json').exists(); t=datetime.fromisoformat(status)
 event=latest_pauses(read('recent-status-events') if ev else [],ids,days,zone,t)
 rows,cov=compute(cs,group,mday,days,event); current=read('model'); now_by_id={x['id']:x for x in current['rows']}
 for row in rows:
  x=now_by_id.get(row['id']); a1=row['all_days'][-1]
  if x:assert fin.number(x['estimated_roi'])==a1['roi_e'] and fin.number(x['spend'])==a1['inv'] and x['campaign_status']=='PAUSED'
  row['product']=d.reporting_product(row['name'],r.layout)
 stats={'paused':len(cs),'matches':len(rows),'pos_today':sum(1 for x in rows if x['all_days'][-1]['roi_e'] is not None and x['all_days'][-1]['roi_e']>0),'recurring':sum(1 for x in rows if x['above']>=2),'single_day':sum(1 for x in rows if x['above']==1),'paused_today':sum(1 for x in rows if x['pause_at'] and x['pause_at'][:10]==r.day),'dates':days,'cutoff':s,'status_cutoff':status,'coverage':cov,'events_available':ev}
 d.save(P/'candidate-audit.json',{'stats':stats,'rows':rows,'history_source_hash':fin.evidence_hash(source),'criterion':'configured PAUSED and same-day ROI E > 25% unrounded in any of six prior closed dates; today not used'})
 print(json.dumps(stats,ensure_ascii=False))

def selftest():
 def f(name,inv,est):return {'INVESTIMENT':inv,'REVENUE_ESTIMATED':est,'NET_REVENUE':name}
 da=['2026-12-08','2026-12-09','2026-12-10']; grp=defaultdict(list,{('1',da[0]):[f(10,4,5)],('1',da[1]):[f(20,4,'5.000001')],('2',da[0]):[f(2,4,None)],('2',da[1]):[f(2,0,12)],('2',da[2]):[f(2,4,100)],('3',da[0]):[f(1,4,0)],('4',da[0]):[f(3,'.01',1)],('5',da[0]):[f(3,4,10)],('5',da[1]):[f(3,4,6)]})
 t=datetime.fromisoformat('2026-12-09T12:00:00-05:00');rows,c=compute([{'id':str(i),'name':str(i)+' sample'} for i in range(1,6)],grp,{},da,{'1':t})
 assert [x['id'] for x in rows]==['5','4','1'] and rows[-1]['above']==1 and rows[-1]['prior_includes_pause_day']
 assert c['no_prior_valid_roi_e']==1 and metrics([f(2,4,0)])['roi_e']==-100 and metrics([])['roi_e'] is None
 e=lambda old,new,time:{'object_id':'1','event_type':'update_campaign_run_status','extra_data':json.dumps({'run_status':{'old_value':old,'new_value':new}}),'event_time':time}
 assert latest_pauses([e(1,15,t.isoformat()),e(1,17,'2026-12-10T01:00:00-05:00')],{'1'},da,d.NY,t+timedelta(days=1))=={'1':t}
 assert not latest_pauses([e(1,15,t.isoformat()),e(15,1,'2026-12-10T01:00:00-05:00')],{'1'},da,d.NY,t+timedelta(days=1))
 print('Fronteira 25%, ranking, zero, ausência, dia parcial e transições: OK')

if __name__=='__main__': globals()[sys.argv[1]]()
