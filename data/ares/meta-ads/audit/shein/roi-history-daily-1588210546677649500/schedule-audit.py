#!/usr/bin/env python3
"""Eight civil date schedule inventory; never changes any scheduler."""
import argparse,json,subprocess,re
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from croniter import croniter
NY=ZoneInfo('America/New_York')
def inventory(exclude_runner=None):
    start=datetime.now(NY).replace(hour=0,minute=0,second=0,microsecond=0);end=start+timedelta(days=8)
    entries=[];unknown=[]
    def expand(expr,tz):
        itr=croniter(expr,start.astimezone(tz)-timedelta(seconds=1));out=[]
        for _ in range(12000):
            t=itr.get_next(datetime)
            if t>=end:return out
            out.append(t.astimezone(NY))
        raise RuntimeError('schedule expansion limit')
    raw=[('root',subprocess.run(['crontab','-l'],text=True,capture_output=True,check=True).stdout)]
    raw += [(str(p),p.read_text()) for p in [Path('/etc/crontab'),*Path('/etc/cron.d').glob('*')] if p.is_file()]
    for source,text in raw:
        tz=NY
        for line in text.splitlines():
            line=line.strip()
            if not line or line.startswith('#'):continue
            if line.startswith('CRON_TZ='):tz=ZoneInfo(line.split('=',1)[1].strip());continue
            parts=line.split()
            if len(parts)<6 or not (line[0].isdigit() or line[0]=='*'):continue
            expr=' '.join(parts[:5]);cmd=' '.join(parts[5:]);name=next((Path(x).name for x in parts[5:] if x.endswith(('.py','.sh'))),'system')
            if exclude_runner and exclude_runner in cmd:continue
            ticks=expand(expr,tz);baseline=len(ticks)>=8*24*4
            entries.append({'source':source,'name':name,'schedule':expr,'timezone':str(tz),'baseline':baseline,'ticks':ticks,'command':cmd})
    for p in [Path('/root/.hermes/cron/jobs.json'),*Path('/root/.hermes/profiles').glob('*/cron/jobs.json')]:
        if not p.exists():continue
        data=json.loads(p.read_text());jobs=data if isinstance(data,list) else data.get('jobs',[])
        for j in jobs:
            if not j.get('enabled') or j.get('state') in ('paused','completed','cancelled'):continue
            sched=j['schedule'];ticks=[];tz=ZoneInfo(j.get('timezone') or 'America/New_York')
            if sched.get('expr'):ticks=expand(sched['expr'],tz)
            elif j.get('next_run_at'):
                t=datetime.fromisoformat(j['next_run_at']).astimezone(NY);step=sched.get('minutes')
                if step:
                    while t>=start:t-=timedelta(minutes=step)
                    while t<end:
                        if t>=start:ticks.append(t)
                        t+=timedelta(minutes=step)
                elif start<=t<end:ticks=[t]
            else:unknown.append({'source':str(p),'id':j['id']})
            entries.append({'source':p.parent.parent.name,'name':j.get('name',j['id']),'schedule':sched,'timezone':str(tz),'baseline':len(ticks)>=8*24*4,'ticks':ticks,'script':j.get('script')})
    timers=[]
    output=subprocess.run(['systemctl','list-timers','--all','--no-pager'],capture_output=True,text=True,check=True).stdout
    for unit in sorted(set(re.findall(r'\b[\w.-]+\.timer\b',output))):
        definition=subprocess.run(['systemctl','show',unit,'-p','TimersCalendar','-p','TimersMonotonic','-p','RandomizedDelayUSec','-p','NextElapseUSecRealtime'],capture_output=True,text=True,check=True).stdout
        custom=unit in {'ares-landing-intake.timer','ares-landing-followup.timer'}
        timers.append({'unit':unit,'definition':definition,'classification':'continuous independent event-driven landing observer; no Meta/SB writer or report lock' if custom else 'OS baseline (may be randomized)'})
        if 'TimersCalendar=' in definition:
            for expr in re.findall(r'OnCalendar=([^;]+)',definition):
                res=subprocess.run(['systemd-analyze','calendar','--iterations=1500','--base-time='+start.isoformat(),expr.strip()],capture_output=True,text=True,timeout=30)
                if res.returncode:unknown.append({'timer':unit,'reason':'calendar_expand_failed'});continue
                ticks=[]
                for stamp in re.findall(r'(?:Next elapse|Iter\. #\d+):[^\n]*?(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})',res.stdout):
                    t=datetime.fromisoformat(stamp).replace(tzinfo=NY)
                    if start<=t<end:ticks.append(t)
                entries.append({'source':'systemd','name':unit,'schedule':expr,'baseline':True,'ticks':ticks})
    candidates=[]
    for offset in range(-8,9):
        at=start.replace(hour=10)+timedelta(minutes=offset)
        keys={(at+timedelta(days=d)).strftime('%Y-%m-%d %H:%M') for d in range(8)}
        base=[];ops=[]
        for e in entries:
            if e.get('script')==exclude_runner and exclude_runner and e['source']=='ares':continue
            hits=[t.isoformat() for t in e['ticks'] if t.strftime('%Y-%m-%d %H:%M') in keys]
            if hits:(base if e['baseline'] else ops).append({'source':e['source'],'name':e['name'],'hits':hits})
        candidates.append({'slot':at.strftime('%H:%M'),'offset':offset,'ops':ops,'baseline':base,'baseline_count':sum(len(x['hits']) for x in base)})
    configs={}
    for nm in ('shein-daily-report','shein-intraday-report','shein-campaign-creation-daily','shein-campaign-creation-weekly'):
        p=Path('/root/mgs-agent/data/ares/meta-ads/policies')/(nm+'.json')
        if p.exists():
            q=json.loads(p.read_text()); configs[nm]={k:v for k,v in q.items() if k in ('enabled','cron_enabled','schedules','slots','schedule','timezone')}
    return {'horizon':[start.isoformat(),end.isoformat()],'entry_count':len(entries),'unknown':unknown,'candidates':candidates,'configs':configs,'timers':timers}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--exclude-runner');ap.add_argument('--assert-slot');a=ap.parse_args()
 r=inventory(a.exclude_runner); free=[x for x in r['candidates'] if not x['ops'] and not any(y['name']=='sb-restricted-transition-monitor.py' for y in x['baseline'])]
 assert free and not r['unknown'], (r['unknown'], 'no operationally free minute' if not free else '')
 r['selected']=min(free,key=lambda x:(x['baseline_count'],abs(x['offset']),x['offset']))
 if a.assert_slot:assert any(c['slot']==a.assert_slot and not c['ops'] and c['baseline_count']==r['selected']['baseline_count'] for c in free)
 out=Path(a.output);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('schedules',r['entry_count'],'slot',r['selected']['slot'],'ops',len(r['selected']['ops']),'baseline',r['selected']['baseline_count']);print([(x['slot'],len(x['ops']),x['baseline_count']) for x in r['candidates']]);print('custom policies',r['configs'])
