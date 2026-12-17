import runpy,json,sys,subprocess,hashlib,re
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from croniter import croniter
H=Path('/root/.hermes/profiles/ares');S=H/'scripts';Q='1583184812833898508';N='shein-g004-mavroa04-cpr-roi-'+Q;r=runpy.run_path(str(S/(N+'.py')));p=r['ROOT'];load=r['load'];save=r['save'];m=load(p/'manifest.json');z=ZoneInfo(m['timezone_name']); now=datetime.now(z);end=datetime.fromisoformat(m['expires_at']); initial=load(p/'runs/initial/complete.json');posted=((int(initial['message_ids'][0]) >> 22)+1420070400000)/1000; anchor=datetime.fromtimestamp(posted,z)
previous=runpy.run_path(str(S/'shein-g004-cpr-roi-20261117-audit.py')); inventory=runpy.run_path(str(S/'shein-g004-cpr-roi-20261117-inventory.py'))['inventory']; jobs=H/'cron/jobs.json'; get_jobs=lambda:load(jobs)['jobs']; name='Mavroa 04 G004 · CPR e ROI · 17/12/2026'
post=sys.argv[1:] == ['--post']; inv=inventory(); assert not inv['unknown']; entries=inv['entries']; hourly=subprocess.run(['run-parts','--test','/etc/cron.hourly'],capture_output=True,text=True,check=True).stdout.splitlines()
for e in entries:
 if e['source']=='/etc/crontab' and e.get('command','').endswith('/etc/cron.hourly') and not hourly:e['ticks']=[];e['no_op_evidence']='run-parts --test empty'
mattei=[e for e in entries if e['source']=='root' and e['name']=='monitor-mattei-uptime.py' and e['schedule']=='* * * * *'];assert len(mattei)==1 and '/bin/sleep 47;' in mattei[0]['command'] and '/root/mgs-agent/data/mattei-uptime-run.lock' in mattei[0]['command']
previous['classify'].__globals__['INFRA'].add('monitor-mattei-uptime.py')
mattei[0]['independence_evidence']='Public HTTP/TCP only; different state/flock and Zeus Discord destination; existing 47 second stagger; no Meta/SB API or Ares report state.'
review=previous['review']; enabled=[j for j in get_jobs() if j['enabled'] and (j.get('script')==N+'.sh' or j.get('name')==name or ('mavroa' in str(j.get('script','')) and 'cpr-roi' in str(j.get('script','')) and 'mavroa07' not in str(j.get('script',''))))]
if post:
 assert len(enabled)==1; j=enabled[0]; slots=[datetime.fromisoformat(x) for x in m['slots']]; entries,excluded=previous['exclude'](entries,j['id']); stamp=datetime.fromisoformat(j['next_run_at']); c=review(entries,slots)
 assert j['state']=='scheduled' and j['script']==N+'.sh' and j['no_agent'] is True and j['deliver']==j['failure_deliver']=='local' and j['timezone']==str(z) and j['catch_up'] is False
 assert j['repeat']=={'times':len(slots),'completed':0} and stamp==slots[0] and j['schedule']['expr']==m['schedule'] and not c['operational_conflicts']; save(p/'scheduler-readback.json',j)
else:
 assert not enabled; options=[]
 for minute in range(30):
  expr=f'{minute},{minute+30} * {end.day-1} {anchor.month} *' if end.day>1 else f'{minute},{minute+30} * {anchor.day} {anchor.month} *'
  it=croniter(expr,now); slots=[]
  for _ in range(49):
   t=it.get_next(datetime)
   if t>=end: break
   slots.append(t)
  if not slots or slots[0]-now<timedelta(minutes=3) or not timedelta(0)<slots[0]-anchor<=timedelta(minutes=30):continue
  c=review(entries,slots);options.append((len(c['operational_conflicts']),c['baseline_count'],abs(timedelta(minutes=30)-(slots[0]-anchor)),expr,slots,c))
 assert options,'No schedule candidates'; options.sort(key=lambda x:x[:3]); score,_,_,expr,slots,c=options[0]
 if score:print('No conflict-free cadence:',[(o[3],[(q['name'],len(q['hits'])) for q in o[-1]['operational_conflicts']]) for o in options]);sys.exit(4)
 assert all(b-a==timedelta(minutes=30) for a,b in zip(slots,slots[1:])) and end-slots[-1]<=timedelta(minutes=30)
 m.update(slots=[t.isoformat() for t in slots],schedule=expr,repeat_count=len(slots),schedule_anchor=now.isoformat(),cadence_reference=anchor.isoformat());save(p/'manifest.json',m)
 if not (p/'scheduler-backup.json').exists(): (p/'scheduler-backup.json').write_bytes(jobs.read_bytes()); (p/'scheduler-backup.json').chmod(0o600)
save(p/('schedule-post.json' if post else 'schedule-pre.json'),{'pass':True,'name':name,'schedule':m['schedule'],'slots':m['slots'],'review':c,'entries':inv['entries'],'timers':inv['timers'],'hourly_noop_executables':hourly,'expiry':m['expires_at']})
print(json.dumps({'pass':True,'schedule':m['schedule'],'first':slots[0].isoformat(),'last':slots[-1].isoformat(),'repeats':len(slots),'conflicts':len(c['operational_conflicts']),'post':post},ensure_ascii=False))
