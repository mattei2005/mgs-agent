"""Read-only same-occurrence reconciliation and desktop evidence."""
import contextlib, fcntl, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
from datetime import datetime
os.umask(0o077)
RUN=Path(__file__).parent
BASE=Path('/root/mgs-agent')
KEY='d4ac4624177b2427cc4cd460'
checkout=Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0,str(checkout))
from pm.environments import activate_dependencies
with open(os.devnull,'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink): activate_dependencies(checkout)
sys.path.insert(0,str(BASE/'scripts'))
from mgs_automation_continuity import native_contract_hash
from mgs_finance_continuity import authored,read_workbook
from mgs_alert_transport import bot_token,collection_url

def load(p): return json.loads(Path(p).read_text())
def save(n,d):
 with (RUN/n).open('x') as f: json.dump(d,f,ensure_ascii=False,indent=2)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ticks(pid): return Path('/proc',str(pid),'stat').read_text().rsplit(')',1)[1].split()[19]
prior=load(RUN/'recovery-round9-receipt.json')
c=load(BASE/'data/meta-manual-payments/digital-trust-workbook-contract.json')
assert '344196393512075265' in load(BASE/'data/authorized-users.json')['agents']['zeus']['authorized_user_discord_ids']
authority=[]
for item in prior['authority']['original_commands_GET_verified']:
 url=collection_url(item['thread_id'])+'/'+item['message_id']
 for attempt in range(3):
  req=urllib.request.Request(url,headers={'Authorization':'Bot '+bot_token(),'User-Agent':'MGS-Zeus-recovery/1'})
  try:
   with urllib.request.urlopen(req,timeout=20) as response: message=json.load(response)
   break
  except urllib.error.HTTPError as e:
   if e.code!=429: raise RuntimeError('Discord GET HTTP '+str(e.code)) from None
   body=json.loads(e.read()); delay=float(e.headers.get('Retry-After') or body.get('retry_after') or 5)
   if delay>45 or attempt==2: raise RuntimeError('Discord cooldown; preserve pending') from None
   time.sleep(delay+1)
 assert message['id']==item['message_id'] and message['channel_id']==item['thread_id'] and message['author']['id']=='344196393512075265' and message['content']==item['content']
 authority.append(item)
 time.sleep(1)
db=sqlite3.connect('file:/root/.hermes/shared/automation-continuity/queue.sqlite3?mode=ro',uri=True);db.row_factory=sqlite3.Row
row=dict(db.execute('select * from requests where key=?',(KEY,)).fetchone());source=json.loads(row['source'])
worker=load('/root/.hermes/shared/automation-continuity/runs/'+KEY+'/worker.json')
assert row['state']=='running' and ticks(int(row['owner'].split(':')[1]))
assert worker['state']=='running' and ticks(worker['pid'])==str(worker['start_ticks'])
assert not [r for r in db.execute('select * from requests where owner is not null and key!=?',(KEY,)) if json.loads(r['source']).get('job_id')==source['job_id']]
j=next(j for j in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if j['id']==source['job_id'])
assert j['enabled'] and j['state']=='scheduled' and not j.get('fire_claim')
assert native_contract_hash(j)==source['contract_hash']==prior['authority']['native_contract_hash'] and j['last_dispatch']['scheduled_at']==source['scheduled_at']
assert c['recurring_scope']['mode']=='active_tab_only' and c['sheet_id']==794137639 and not c['balance_views']['enabled'] and not c['payments_authorized']
assert set(c['account_ids'])==set(c['recurring_scope']['account_ids'])
assert set(source['pending_account_ids_H'])<=set(c['pay_now_account_ids']) and set(source['pending_account_ids_D'])<=set(c['account_ids'])
workers=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  args=(p/'cmdline').read_bytes().split(b'\0')
  for a in args[1:]:
   if Path(a.decode(errors='replace')).name in ('refresh_workbook.py','regroup_funding.py','refresh_september_invoices.py','read_pc1_accounts_list.py','read_pc1_billing_history.py','publish_pay_now.py'):workers.append(p.name)
 except OSError:pass
assert not workers
lease=Path('/root/.hermes/shared/locks/pc1-computer-use.json')
assert not lease.exists(),'PC1 occupied; do not force lease'
with (BASE/'data/meta-manual-payments/writer.lock').open('a+') as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN)
paths={'partial-financial-validation.json':RUN/'partial-financial-validation.json','partial-full-workbook-readback.json':RUN/'partial-full-workbook-readback.json','pc1-card-ledger.json':BASE/'data/meta-manual-payments/pc1-card-ledger.json','pc1-pay-now-ledger.json':BASE/'data/meta-manual-payments/pc1-pay-now-ledger.json'}
hashes={n:sha(p) for n,p in paths.items()};assert hashes==prior['evidence_hashes']
live=read_workbook(c); frozen=load(RUN/'partial-full-workbook-readback.json')
before={s['properties']['sheetId']:s for s in frozen['sheets']};after={s['properties']['sheetId']:s for s in live['sheets']}
assert set(before)==set(after)
parity={str(k):authored(before[k])==authored(after[k]) for k in before};assert all(parity.values())
ids=[]
for g in after[c['sheet_id']].get('data',[]):
 for r in g.get('rowData',[]):
  v=r.get('values',[]);m=re.search(r'^ID da conta: (\d+)\b',v[0].get('note','')) if v else None
  if m:ids.append(m[1])
assert len(ids)==len(set(ids)) and set(ids)==set(c['account_ids'])
save('recovery-round10-workbook-readback.json',live)
status=json.loads(subprocess.check_output(['tailscale','status','--json'],timeout=20));peer=next(p for p in status['Peer'].values() if p.get('HostName','').lower()=='pc1')
result={'operation_key':KEY,'source_key':row['source_key'],'mode':'resume_safe','checked_at':datetime.now().astimezone().isoformat(),'authority':authority,'ownership':{'supervisor':row['owner'],'worker':worker,'financial_workers':workers,'fire_claim':None,'writer_free':True,'pc1_lease_absent':True},'source':source,'authored_sheet_parity':parity,'active_accounts':len(ids),'evidence_hashes':hashes,'pc1':{k:peer.get(k) for k in ('Online','Active','LastSeen')},'business_writes':0,'status':'reconciled_desktop_preflight_pending'}
save('recovery-round10-preflight.json',result)
print(json.dumps({k:result[k] for k in ('checked_at','active_accounts','authored_sheet_parity','pc1','status')}))
assert peer['Online'],'PC1 offline; no desktop retry'
os.environ['HERMES_CUA_DRIVER_CMD']=str(BASE/'scripts/mgs-pc1-cua-driver-ssh.sh')
from tools.computer_use_tool import handle_computer_use,release_computer_use_session
from tools.computer_use import cua_backend
cua_backend._computer_use_max_image_dimension=lambda:3200
cua_backend._cua_configured_ax_max_elements=lambda:2400
session=os.environ.get('HERMES_SESSION_ID') or 'finance-recovery-'+KEY
lock=str(BASE/'scripts/mgs-pc1-computer-use-lock.py')
p=subprocess.run([sys.executable,lock,'acquire','--agent','zeus','--session-id',session,'--thread-id',c['thread_id'],'--ttl','300'],capture_output=True,text=True)
if p.returncode: raise RuntimeError('PC1 occupied; no forced lease')
try:
 p=subprocess.run([str(BASE/'scripts/mgs-pc1-cua-driver-ssh.sh'),'call','list_windows'],capture_output=True,text=True,timeout=50)
 assert p.returncode==0,'list_windows transport unavailable'
 windows=json.loads(p.stdout)['windows'];binding=load(BASE/'data/meta-manual-payments/pc1-browser-surface.json')
 candidates=[w for w in windows if 'chrome' in str(w.get('app_name','')).lower() or any(s in str(w.get('title','')).lower() for s in ('windows security','segurança do windows','save as','salvar como'))]
 reduced=[{'pid':w['pid'],'window_id':w['window_id'],'minimized':w.get('minimized'),'approved_handle':w['pid']==binding['pid'] and w['window_id']==binding['window_id'],'save_dialog':str(w.get('title','')).lower() in ('save as','salvar como'),'native_security':any(s in str(w.get('title','')).lower() for s in ('windows security','segurança do windows'))} for w in candidates]
 save('recovery-round10-windows.json',reduced);print('windows',json.dumps(reduced))
 exact=[w for w in candidates if w['pid']==binding['pid'] and w['window_id']==binding['window_id']]
 targets=exact or [w for w in candidates if 'chrome' in str(w.get('app_name','')).lower()][:3]
 assert targets,'No Chrome candidate; do not invent surface'
 for i,w in enumerate(targets):
  args={'action':'capture','pid':w['pid'],'window_id':w['window_id'],'mode':'ax'}
  raw=handle_computer_use(args,session_id=session);d=json.loads(raw) if isinstance(raw,str) else raw
  save(f'recovery-round10-surface-{i}.json',d)
  es=load(d['elements_file']) if d.get('elements_file') else d;save(f'recovery-round10-elements-{i}.json',es)
  raw=handle_computer_use({**args,'mode':'vision'},session_id=session);v=json.loads(raw) if isinstance(raw,str) else raw
  pic=v.get('screenshot_path');assert pic and Path(pic).is_file(),'Capture unavailable'
  shutil.copy2(pic,RUN/f'recovery-round10-surface-{i}.png')
  labels='\n'.join(e.get('label','') for e in es.get('elements',[]))
  print(json.dumps({'screenshot':str(RUN/f'recovery-round10-surface-{i}.png'),'pid':w['pid'],'window_id':w['window_id'],'rodolfo_profile':'Rodolfo' in labels,'passkey_gate':bool(re.search(r'If you don.t have a passkey for Facebook|security/twofactor/reauth|Confirm it.s you',labels,re.I)),'accounts':'Accounts' in labels,'business_id_match':c['business_id'] in labels}))
finally:
 release_computer_use_session(session)
 subprocess.run([sys.executable,lock,'release','--agent','zeus','--session-id',session],capture_output=True,text=True)
