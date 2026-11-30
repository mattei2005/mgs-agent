import json,sys,pathlib,subprocess,datetime,re,hashlib,importlib.util
from zoneinfo import ZoneInfo
BASE=pathlib.Path('/root/mgs-agent');D=BASE/'data/ares/meta-ads/audit/yolo09-cron-1576795371005288541';MODE=sys.argv[1]
sp=importlib.util.spec_from_file_location('schedule_cron_stdlib',BASE/'apps/finance-system/deploy/cron_stdlib.py');cm=importlib.util.module_from_spec(sp);sys.modules[sp.name]=cm;sp.loader.exec_module(cm)
TZ=ZoneInfo('America/New_York');start=datetime.datetime.now(TZ).replace(hour=0,minute=0,second=0,microsecond=0);end=start+datetime.timedelta(days=8);entries=[];unknown=[]
def dates(expr,tz=TZ):return [t.astimezone(TZ) for t in cm.cron_dates_between(expr,start,end,tz)]
def push(source,name,ds,expr,command='',baseline=None):
 entries.append({'source':source,'name':name,'schedule':expr,'command':command,'ticks':ds,'baseline':len(ds)>=8*24*4 if baseline is None else baseline})
raw=[('root',subprocess.check_output(['crontab','-l'],text=True))]+[(str(p),p.read_text()) for p in [pathlib.Path('/etc/crontab'),*pathlib.Path('/etc/cron.d').glob('*')] if p.is_file()]
for source,text in raw:
 zone=TZ
 for line in text.splitlines():
  line=line.strip();parts=line.split()
  if not parts or line.startswith('#'):continue
  if line.startswith('CRON_TZ='):zone=ZoneInfo(line.split('=',1)[1].strip().strip('\"').strip("'"));continue
  if '=' in parts[0] and not line.startswith('@'):continue
  if len(parts)>=6 and (line[0].isdigit() or line[0]=='*'):
   expr=' '.join(parts[:5]);cmd=' '.join(parts[5:]);name=next((pathlib.Path(x.strip("'\"")).name for x in parts[5:] if '.py' in x or '.sh' in x),'system')
   try:push(source,name,dates(expr,zone),expr,cmd)
   except Exception:unknown.append({'source':source,'reason':'unparsed_cron','schedule':expr})
  elif line.startswith('@') and not line.startswith('@reboot'):unknown.append({'source':source,'reason':'unparsed_macro'})
for p in list(pathlib.Path('/root/.hermes/profiles').glob('*/cron/jobs.json'))+[pathlib.Path('/root/.hermes/cron/jobs.json')]:
 if not p.exists():continue
 data=json.loads(p.read_text());jobs=data if isinstance(data,list) else data.get('jobs',[])
 for j in jobs:
  if not j.get('enabled',True) or j.get('state') in ['paused','completed','cancelled']:continue
  s=j['schedule'];tz=ZoneInfo(j.get('timezone') or str(TZ));ds=[]
  try:
   if s.get('expr'):ds=dates(s['expr'],tz)
   elif s.get('minutes') and j.get('next_run_at'):
    step=datetime.timedelta(minutes=s['minutes']);t=datetime.datetime.fromisoformat(j['next_run_at']).astimezone(TZ)
    while t>=start:t-=step
    while t<end:
     if t>=start:ds.append(t)
     t+=step
   elif j.get('next_run_at'):
    t=datetime.datetime.fromisoformat(j['next_run_at']).astimezone(TZ)
    if start<=t<end:ds=[t]
   else:raise ValueError()
   push(p.parent.parent.name,j.get('name',j.get('id')),ds,s)
  except Exception:unknown.append({'source':p.parent.parent.name,'name':j.get('name',j.get('id')),'reason':'unparsed_job'})
osnames={'sysstat-collect','phpsessionclean','ua-timer','fwupd-refresh','dpkg-db-backup','logrotate','sysstat-summary','apt-daily','motd-news','apt-daily-upgrade','man-db','update-notifier-download','systemd-tmpfiles-clean','update-notifier-motd','e2scrub_all','fstrim','apport-autoreport','snapd.snap-repair'}
timers=[]
for line in subprocess.check_output(['systemctl','list-units','--type=timer','--all','--no-legend','--no-pager'],text=True).splitlines():
 names=[x for x in line.split() if x.endswith('.timer')]
 if not names:continue
 unit=names[0];base=unit[:-6];show=subprocess.check_output(['systemctl','show',unit,'-p','TimersCalendar','-p','TimersMonotonic','-p','RandomizedDelayUSec'],text=True);timers.append({'unit':unit,'definition':show.strip(),'os_baseline':base in osnames})
 if base not in osnames:unknown.append({'source':'systemd','name':unit,'reason':'custom_timer_requires_classification'})
 for expr in re.findall(r'OnCalendar=([^;]+)',show):
  p=subprocess.run(['systemd-analyze','calendar','--iterations=2000','--base-time='+start.isoformat(),expr.strip()],capture_output=True,text=True,timeout=30)
  if p.returncode:unknown.append({'source':'systemd','name':unit,'reason':'timer_calendar_expansion_failed'});continue
  ds=[]
  for stamp in re.findall(r'(?:Next elapse|Iter\. #\d+):[^\n]*?(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})',p.stdout):
   t=datetime.datetime.fromisoformat(stamp).replace(tzinfo=TZ)
   if start<=t<end:ds.append(t)
  push('systemd',unit,ds,expr.strip(),baseline=True)
policy=json.loads((BASE/'data/ares/meta-ads/policies/shein-intraday-report.json').read_text());own=[e for e in entries if e['source']=='root' and 'shein-intraday-cron.py' in e['command']];assert len(own)==5
assert {e['schedule'] for e in own}==set(policy['schedules'])
for e in own:assert 'sleep 25' in e['command'] and 'timeout 2400s' in e['command'] and '--scheduled' in e['command']
keys={t.strftime('%Y-%m-%d %H:%M') for e in own for t in e['ticks']};ops=[];baselines=[]
for e in entries:
 if e in own:continue
 n=sum(t.strftime('%Y-%m-%d %H:%M') in keys for t in e['ticks'])
 if n:(baselines if e['baseline'] else ops).append({'source':e['source'],'name':e['name'],'schedule':e['schedule'],'hits':n})
# Backup/readback exact scheduler fingerprints without republishing its global content.
fingerprints={source:hashlib.sha256(text.encode()).hexdigest() for source,text in raw};same=True
if MODE=='post':
 pre=json.loads((D/'schedule-pre.json').read_text());same=fingerprints==pre['scheduler_fingerprints']
result={'pass':not ops and not unknown,'generated_at':datetime.datetime.now(TZ).isoformat(),'horizon':[start.isoformat(),end.isoformat()],'unknown':unknown,'operational_conflicts':ops,'baseline_collisions':baselines,'self_exclusion':'only exact five existing root Intraday runner+schedule+slot identities','schedule_unchanged':same,'schedule_timezone':str(TZ),'slots':policy['slots'],'scheduler_fingerprints':fingerprints,'resource_review':{'report_lock':'existing shein-daily-report/run.lock exclusive','scheduler_lock':'existing ares-shein-intraday-scheduler.lock','Meta_API':'original corporate identity GET only; common quota throttling; bounded source workers','SB_API':'read-only report/delay; no financial dashboard writes','browser':'isolated Ares storage session; no shared writer','timeout_seconds':2400,'stagger_seconds':25,'custom_schedulers':'contract policy maps to exact existing root jobs; no added scheduler; landing observer event-driven with separate journal; Hermes profiles and all systemd timers inventoried','new_crons':0},'inventory_entries':len(entries),'timers':timers,'own_jobs':[{k:([t.isoformat() for t in v] if k=='ticks' else v) for k,v in e.items()} for e in own]}
(D/('schedule-'+MODE+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
if MODE=='pre':
 for source,text in raw:
  if source=='root':(D/'root-crontab-pre.txt').write_text(text)
print(json.dumps({k:v for k,v in result.items() if k not in ['scheduler_fingerprints','own_jobs','timers']},ensure_ascii=False));assert result['pass']
