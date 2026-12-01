#!/usr/bin/env python3
"""Offline, exact-decimal historical ranking and coverage checks."""
from pathlib import Path
import json,re,importlib.util,collections,hashlib
from datetime import date,timedelta
from decimal import Decimal as D,ROUND_HALF_UP
ROOT=Path('/root/mgs-agent/data/ares/meta-ads/reports/history-1577432264323637249')
def read(n):return json.loads((ROOT/(n+'.json')).read_text())
def data(n):return read(n)['data']
def save(n,d):
 p=ROOT/(n+'.json');p.write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str));p.chmod(0o600)
spec=importlib.util.spec_from_file_location('finance','/root/.hermes/profiles/ares/scripts/shein_financial_source.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
request=read('request');since=date.fromisoformat(request['since']);until=date.fromisoformat(request['until']);dates=[(since+timedelta(days=i)).isoformat() for i in range((until-since).days+1)];assert len(dates)==90
sb=[r for p in sorted(ROOT.glob('sb-20*.json')) for r in json.loads(p.read_text())['data']]
meta=data('meta-total');daily=[r for p in sorted(ROOT.glob('meta-daily-campaign-20*.json')) if '-page-' not in p.name for r in json.loads(p.read_text())['data']]
cm={r['id']:r for r in data('campaigns-all')};mm={r['campaign_id']:r for r in meta}
evidence=f.scoped_evidence(sb,'1583000095650153',dates)
assert len(evidence)==len(sb)==3216
assert len({(r['CAMPAIGN_ID'],r['DATE'],r['ADGROUP_ID'],r['UTM_ADGROUP']) for r in sb})==len(sb)
assert sorted(sb,key=lambda r:r['PK_JBF_PERFORMANCE_PER_ADGROUP'])==sorted(data('sb-audit-full'),key=lambda r:r['PK_JBF_PERFORMANCE_PER_ADGROUP'])
assert len({(r['campaign_id'],r['date_start']) for r in daily})==len(daily)
meta_by=collections.defaultdict(lambda:D(0))
for r in daily:meta_by[r['campaign_id']]+=D(r['spend'])
assert set(meta_by)==set(mm)
assert all(meta_by[cid]==D(r['spend']) for cid,r in mm.items())
assert sum(meta_by.values())==D(data('meta-account-total')['data'][0]['spend'])
sp={(str(r['CAMPAIGN_ID']),r['DATE'][:10]) for r in sb};mp={(r['campaign_id'],r['date_start']) for r in daily if D(r['spend'])>0};assert not mp-sp
assert {r['date_start'] for r in data('meta-daily-account')}=={r['DATE'] for r in sb}
g=collections.defaultdict(list)
for r in sb:g[str(r['CAMPAIGN_ID'])].append(r)
assert set(g)==set(mm)
def metric(rs):
 s=f.sum_metric(rs,'INVESTIMENT');r=f.sum_metric(rs,'NET_REVENUE');e=f.sum_metric(rs,'REVENUE_ESTIMATED')
 return {'spend':s,'revenue':r,'estimated_revenue':e,'balance':r-s if r is not None and s is not None else None,'roi':f.roi(r,s),'estimated_roi':f.roi(e,s)}
def product(name):
 modern=re.match(r'^\d+ - \d{2}/\d{2} - v[123] - (.*?) - (?:COCAP|MAXVOL|BIDCAP) -',name)
 if modern:return modern.group(1).replace('_',' ')
 legacy=re.match(r'^\d+ - (.*?) - US-EN',name)
 return legacy.group(1) if legacy else name
rows=[]
for cid,rs in g.items():
 x=metric(rs);x.update({'campaign_id':cid,'name':cm[cid]['name'],'number':re.match(r'^\d+',cm[cid]['name']).group(),'product':product(cm[cid]['name']),'current_status':cm[cid]['status'],'meta_spend':D(mm[cid]['spend'])})
 gd=collections.defaultdict(list)
 for r in rs:gd[r['DATE']].append(r)
 days={day:metric(v) for day,v in gd.items()};valid=[v for v in days.values() if v['roi'] is not None]
 x.update({'positive_days':sum(v['balance']>0 for v in valid),'valid_days':len(valid),'first_financial_date':min(days),'last_financial_date':max(days),'daily':days})
 rows.append(x)
rows.sort(key=lambda r:(r['balance'] is not None,r['balance'] if r['balance'] is not None else D('-Infinity'),r['roi'] if r['roi'] is not None else D('-Infinity'),r['campaign_id']),reverse=True)
top=rows[:50];assert len(top)==len({r['campaign_id'] for r in top})==50
assert all(top[i]['balance']>=top[i+1]['balance'] for i in range(49))
tot=metric(sb);topids={r['campaign_id'] for r in top};toprs=[r for r in sb if r['CAMPAIGN_ID'] in topids];tt=metric(toprs)
assert sum(r['spend'] for r in rows)==tot['spend'] and sum(r['revenue'] for r in rows)==tot['revenue']
assert sum(r['balance'] for r in rows)==tot['balance']
assert sum(r['balance'] for r in top)==tt['balance']
months={month:metric([r for r in sb if r['DATE'].startswith(month)]) for month in ['2026-09','2026-10','2026-11']}
maximum=max((r for r in rows if r['roi'] is not None),key=lambda r:r['roi'])
# Boundary tests: unknown vs explicit zero, zero denominator, duplicate rejection, absent date.
assert f.sum_metric([], 'NET_REVENUE') is None
assert f.sum_metric([{'NET_REVENUE':None}], 'NET_REVENUE') is None
assert f.sum_metric([{'NET_REVENUE':0}], 'NET_REVENUE')==0
assert f.roi(1,0) is None and f.roi(0,1)==-100
try:f.scoped_evidence([sb[0],sb[0]],'1583000095650153',dates)
except f.FinancialSourceError:pass
else:raise AssertionError('duplicate not rejected')
assert '2026-09-02' not in {r['DATE'] for r in sb}
qa={'passed':True,'account_id':'1583000095650153','window_days':90,'meta_campaigns':len(meta),'meta_campaign_daily_rows':len(daily),'sb_rows':len(sb),'matched_campaigns':len(g),'positive':sum(r['balance']>0 for r in rows),'negative':sum(r['balance']<0 for r in rows),'break_even':sum(r['balance']==0 for r in rows),'top50_count':len(top),'top50_current_statuses':dict(collections.Counter(r['current_status'] for r in top)),'meta_account_spend':sum(meta_by.values()),'sb_minus_meta_spend':tot['spend']-sum(meta_by.values()),'campaign_day_meta_without_sb':len(mp-sp),'campaign_day_sb_without_meta':len(sp-mp),'no_metrics_dates':sorted(set(dates)-{r['DATE'] for r in sb}),'sb_independent_query_exact':True,'meta_daily_campaign_account_aggregate_exact':True,'sb_evidence_sha256':f.evidence_hash(evidence),'boundary_tests_passed':6}
model={'request':request,'totals':tot,'top50_totals':tt,'top50_profit_share_percent':tt['balance']/tot['balance']*100,'top50_spend_share_percent':tt['spend']/tot['spend']*100,'monthly':months,'largest_roi':{k:v for k,v in maximum.items() if k!='daily'},'top50':top,'all_campaigns':rows,'qa':qa,'source_timestamps':{p.name:json.loads(p.read_text()).get('observed_at') for p in ROOT.glob('sb-20*.json')}}
save('model',model);save('validation',qa)
print('QA',json.dumps(qa,default=str));print('TOTALS',json.dumps(tot,default=str));print('TOP50',json.dumps(tt,default=str));print('SHARE',model['top50_profit_share_percent']);print('MONTHS',json.dumps(months,default=str));print('MAXROI',json.dumps(model['largest_roi'],default=str))
for i,r in enumerate(top,1):print(i,r['number'],r['product'],'plusdays',str(r['positive_days'])+'/'+str(r['valid_days']),'last',r['last_financial_date'])
