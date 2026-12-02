import importlib.util,json
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
H=Path('/root/.hermes/profiles/ares');s=importlib.util.spec_from_file_location('intake_new',H/'scripts/shein-g004-cpr-roi-20261201.py');n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
p=n.ROOT;pf=n.load(p/'preflight.json');msg=pf['message'];a=pf['account'];tz=ZoneInfo(a['timezone_name']);end=datetime.fromisoformat(msg['timestamp']);day=end.astimezone(tz).date();start=datetime.combine(day,datetime.min.time(),tz);expiry=datetime.combine(day+timedelta(days=1),datetime.min.time(),tz)
assert day.isoformat()==n.DAY and str(tz)==str(n.NY)
if (p/'manifest.json').exists() and n.load(p/'manifest.json').get('cohort_frozen'):raise SystemExit('Already frozen')
m={'request_id':n.REQUEST,'source_message_id':n.REQUEST,'requester_discord_id':n.USER,'request_time':end.isoformat(),'request_text':msg['content'],'mode':'finite_read_only_periodic_cpr_roi','account_id':n.AID,'account_name':a['name'],'domain':'yolokfx.com','thread_id':n.TID,'parent_id':pf['thread']['parent_id'],'date':day.isoformat(),'timezone':str(tz),'timezone_name':str(tz),'currency':a['currency'],'dynamic_discovery':{'enabled':False,'criterion':'created_time','date':day.isoformat()},'cadence_minutes':30,'expires_at':expiry.isoformat(),'meta_writes':False,'dashboard_writes':False,'runner':str(H/'scripts/shein-g004-cpr-roi-20261201.py'),'wrapper':str(H/'scripts/shein-g004-cpr-roi-20261201.sh'),'metric_cpr':'Meta spend/offsite_conversion.fb_pixel_add_to_wishlist','metric_roi':'100*(SB_NET_REVENUE/SB_INVESTIMENT_ADJUSTED-1)','campaigns':[],'slots':[],'cohort_frozen':False,'antecedent_request_id':'1573371023603142820','cohort_cutoff':end.isoformat()}
n.save(p/'manifest.json',m);b=n.scope(m);d,_=n.helpers();r=d.Runner({'policy_id':n.REQUEST},p,[b],n.DAY)
rows=r.source(p,'intake-campaigns',lambda:r.paged('act_'+n.AID+'/campaigns',{'fields':'id,name,account_id,created_time,status,configured_status,effective_status','filtering':json.dumps([{'field':'effective_status','operator':'IN','value':['ACTIVE','PAUSED','DELETED','ARCHIVED','IN_PROCESS','WITH_ISSUES']}]),'limit':500}))
members=n.candidates(rows,end);m.update(campaigns=list(members.values()),cohort_frozen=True)
n.save(p/'manifest.json',m);n.save(p/'selection.json',{'ids':sorted(members),'cutoff':end.isoformat(),'criterion':'created_time','complete_pagination':True,'future_creations':False,'future_changes':False})
print(json.dumps({'status':'FROZEN','campaigns':[c['number'] for c in members.values()],'date':m['date'],'expires_at':m['expires_at']},ensure_ascii=False))
