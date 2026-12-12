import os,sys,json,shutil,subprocess,runpy,re,fcntl
from pathlib import Path
from datetime import datetime
os.umask(0o077)
B=Path(__file__).parent
R=Path(shutil.which('hermes')).resolve().parents[2];sys.path.insert(0,str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
S=Path('/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts');H=Path('/root/mgs-agent/data/meta-manual-payments')
def save(name,d):
 path=B/name
 if path.exists():
  old=json.loads(path.read_text())
  if name=='job-before.json':
   assert old['last_dispatch']==d['last_dispatch'] and old['fire_claim']['by']==d['fire_claim']['by'] and old['schedule']==d['schedule'] and old['timezone']==d['timezone']
  else:assert d==old,'immutable_preflight_changed_'+name
  return
 with path.open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def job():return next(x for x in json.loads(Path('/root/.hermes/profiles/zeus/cron/jobs.json').read_text())['jobs'] if x['id']=='2ee720363d7d')
if sys.argv[1]=='surface':
 os.environ['HERMES_CUA_DRIVER_CMD']='/root/mgs-agent/scripts/mgs-pc1-cua-driver-ssh.sh'
 from tools.computer_use.tool import handle_computer_use,release_computer_use_session
 from tools.computer_use import cua_backend
 from tools.computer_use import tool
 tool._should_route_through_aux_vision=lambda:False
 cua_backend._computer_use_max_image_dimension=lambda:3200;cua_backend._cua_configured_ax_max_elements=lambda:2400
 session=os.environ['HERMES_SESSION_ID'];lock='/root/mgs-agent/scripts/mgs-pc1-computer-use-lock.py';p=subprocess.run([sys.executable,lock,'acquire','--agent','zeus','--session-id',session,'--thread-id','1563926766286803004','--ttl','300'],capture_output=True,text=True)
 if p.returncode:save('surface-lease-busy.json',json.loads(p.stdout));raise RuntimeError('pc1_lease_busy')
 try:
  approved=json.loads((H/'pc1-browser-surface.json').read_text()); binding=approved if len(sys.argv)<5 else {'pid':int(sys.argv[3]),'window_id':int(sys.argv[4])};w=subprocess.run(['/root/mgs-agent/scripts/mgs-pc1-cua-driver-ssh.sh','call','list_windows'],capture_output=True,text=True,timeout=45);assert w.returncode==0;windows=json.loads(w.stdout)['windows'];candidates=[x for x in windows if 'chrome' in str(x.get('app_name','')).lower() or 'credential' in str(x.get('app_name','')).lower() or str(x.get('title','')).casefold() in ('windows security','save as','salvar como')]
  save('recovery-window-discovery.json',[{'pid':x['pid'],'window_id':x['window_id'],'minimized':x.get('minimized'),'approved_handle':x['pid']==approved['pid'] and x['window_id']==approved['window_id'],'save_dialog':str(x.get('title','')).lower() in ['save as','salvar como'],'native_credential':'credential' in str(x.get('app_name','')).lower()} for x in candidates]);assert sum(x['pid']==binding['pid'] and x['window_id']==binding['window_id'] and 'chrome' in str(x.get('app_name','')).lower() for x in candidates)==1,'approved_chrome_not_live'
  args={'action':'capture','pid':binding['pid'],'window_id':binding['window_id'],'mode':'ax'};raw=handle_computer_use(args,session_id=session);d=json.loads(raw) if isinstance(raw,str) else raw;assert not d.get('error');save(f"candidate-{binding['window_id']}-surface.json",d);es=json.loads(Path(d['elements_file']).read_text()) if d.get('elements_file') else d;save(f"candidate-{binding['window_id']}-surface-elements.json",es)
  raw=handle_computer_use({**args,'mode':'vision'},session_id=session);v=json.loads(raw) if isinstance(raw,str) else raw;pic=(v.get('meta') if v.get('_multimodal') else v).get('screenshot_path');assert pic and Path(pic).is_file();shutil.copy2(pic,B/f"candidate-{binding['window_id']}-surface.png")
  labels='\n'.join(x.get('label','') for x in es.get('elements',[]));print(json.dumps({'screenshot':str(B/f"candidate-{binding['window_id']}-surface.png"),'pid':binding['pid'],'window_id':binding['window_id'],'profile_rodolfo':'Rodolfo' in labels,'passkey_gate':bool(re.search(r'If you don.t have a passkey for Facebook|security/twofactor/reauth|Confirm it.s you',labels,re.I)),'native_gate':'Windows Security' in labels,'accounts':'Accounts' in labels,'expected_bm_ax':'155263197283282' in labels,'login_ax':bool(re.search(r'Log in to Facebook|Entrar no Facebook',labels,re.I)),'windows':json.loads((B/'recovery-window-discovery.json').read_text())}))
  if len(sys.argv)>2 and sys.argv[2]=='native':
   for x in candidates:
    if 'credential' not in x.get('app_name','').lower():continue
    raw=handle_computer_use({'action':'capture','pid':x['pid'],'window_id':x['window_id'],'mode':'vision'},session_id=session); v=json.loads(raw) if isinstance(raw,str) else raw; pic=(v.get('meta') if v.get('_multimodal') else v).get('screenshot_path')
    if pic and Path(pic).is_file():shutil.copy2(pic,B/f"native-{x['pid']}-{x['window_id']}.png")
 finally:release_computer_use_session(session);subprocess.run([sys.executable,lock,'release','--agent','zeus','--session-id',session],capture_output=True,text=True)
