"""Bounded same-slot H read using the canonical Accounts collector."""
import contextlib
import importlib.util

import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import time

os.umask(0o077)
root = B
from types import SimpleNamespace
from datetime import datetime
import hashlib
load=lambda p:json.loads(Path(p).read_text())
def exclusive(p,v):
    with p.open('x') as f:json.dump(v,f)
m=SimpleNamespace(load=load,BASE=Path('/root/mgs-agent'),SKILL=S,exclusive=exclusive,stamp=lambda:datetime.now().astimezone().isoformat(),digest=lambda x:hashlib.sha256(json.dumps(x).encode()).hexdigest())
root=B
c=load(H/'digital-trust-workbook-contract.json'); j=job(); bj=load(B/'job-before.json'); assert j['last_dispatch']==bj['last_dispatch'] and j['fire_claim']['by']==bj['fire_claim']['by']; owner_guard(c)
assert set(c['account_ids'])==set(load(B/'contract-before.json')['account_ids'])
home=Path(load(B/'prepare.log')['run_dir']); attempt='native'
assert load(B/'first-h-cleanup.json')['original_tabs_equal']
targets=m.load(home/'targets.json'); assert set(c['pay_now_account_ids'])=={x['account_id'] for x in targets}
aids=sys.argv[1:]; assert 1<=len(aids)<=6 and len(set(aids))==len(aids) and set(aids)<=set(c['pay_now_account_ids'])
assert all(not (home/(aid+'-receipt.json')).exists() for aid in aids)
assert not any((m.load(p).get('cleanup_ok') is not True and m.load(p).get('input_sent')) for p in home.glob('batch-*-status.json')), 'prior_pc1_cleanup_unresolved'
lock=str(m.BASE/'scripts/mgs-pc1-computer-use-lock.py')
status=lambda: json.loads(subprocess.check_output([sys.executable,lock,'status'],text=True,timeout=10))
if status().get('locked') is not False:
 print('Pendente: PC1 ocupado'); sys.exit(3)
os.environ['HERMES_CUA_DRIVER_CMD']=str(m.BASE/'scripts/mgs-pc1-cua-driver-ssh.sh')
from tools.computer_use import tool
pinned=m.load(home/'pc1-surface.json'); pid=pinned['pid']; wid=pinned['window_id']
pre=[None]; current=[None]; ax=[None]; owned=[False]; input_sent=[False]; new_tab_no_effect=[False]
raw_handler=tool.handle_computer_use; tool._should_route_through_aux_vision=lambda:False
batch=f'batch-{attempt}-{time.time_ns()}'

def root_tabs(es):
 tab=[e for e in es if e.get('role')=='TabItem' and (e.get('bounds') or [0,99999])[1]<50];tab.sort(key=lambda e:e['bounds'][0]);return tab

def names(tab):return [re.split(r'\s+[-–]\s+Memory usage:',e.get('label',''),maxsplit=1)[0] for e in tab]

def handler(args,*xs,**ks):
 action=args['action']
 if action!='capture': args={'pid':pid,'window_id':wid,**args}
 assert args.get('pid')==pid and args.get('window_id')==wid, 'pc1_binding_drift'
 if action!='capture':
  assert pre[0] is not None and current[0] is not None
  k=args.get('keys'); now=current[0]; b=pre[0]
  if action=='key' and k=='ctrl+t':
   fallback=args.get('delivery_mode')=='foreground' and new_tab_no_effect[0]
   assert (not input_sent[0] or fallback) and names(now)==names(b),'cannot_attribute_new_tab'
   buttons=[e for e in ax[0] if e.get('role')=='Button' and e.get('label')=='New Tab' and (e.get('bounds') or [0,99999])[1]<50]
   assert len(buttons)==1,'new_tab_button_not_unique'
   args={k:v for k,v in args.items() if k!='keys'}|{'action':'click','element':buttons[0]['index']}
   input_sent[0]=True
  else:
   assert len(now)==len(b)+1 and names(now[:len(b)])==names(b) and names(now[-1:])[0].startswith(('New Tab','Meta Business Suite','Business Manager')),'owned_tab_not_unique'
   owned[0]=True
   if action=='key' and k=='ctrl+w':
    x,y,w,ht=now[-1]['bounds']; close=[e for e in ax[0] if e.get('role')=='Button' and e.get('label')=='Close' and x<=e.get('bounds',[99999])[0]<x+w and e.get('bounds',[0,99999])[1]<50];assert len(close)==1,'cannot_attribute_close'
    args={k:v for k,v in args.items() if k!='keys'}|{'action':'click','element':close[0]['index']}
 result=raw_handler(args,*xs,**ks); d=json.loads(result) if isinstance(result,str) else result
 if action=='key' and k=='ctrl+t': new_tab_no_effect[0]=d.get('code')=='background_unavailable' and not fallback
 if isinstance(d,dict) and d.get('_multimodal'):
  assert action=='capture' and args.get('mode')=='vision'; d=d['meta']
 if isinstance(d,dict) and action=='capture' and args.get('mode')=='ax' and not d.get('error'):
  full=m.load(d['elements_file']) if d.get('elements_file') else d; es=full.get('elements',[]); ax[0]=es; current[0]=root_tabs(es)
  if pre[0] is None:
   assert current[0] and any('Rodolfo' in (e.get('label') or '') for e in es if (e.get('bounds') or [0,99999])[1]<130),'rodolfo_profile_not_confirmed'
   assert not any(e.get('role') in ('Window','Dialog') and re.search(r'Windows Security|Salvar como|Save As',e.get('label') or '',re.I) for e in es),'native_dialog_detected'
   pre[0]=current[0]
   m.exclusive(home/f'{batch}-tabs-before.json',{'chrome_pid':pid,'chrome_window_id':wid,'tab_count':len(pre[0]),'tab_fingerprint': m.digest(names(pre[0]))})
 return d

tool.handle_computer_use=handler
script=m.SKILL/'read_pc1_accounts_list.py';sys.argv=[str(script),'--run-dir',str(home),'--account-ids',*aids]
rc=0; raw=tempfile.TemporaryFile(mode='w+',dir=os.environ.get('TMPDIR'))
try:
 with contextlib.redirect_stdout(raw),contextlib.redirect_stderr(raw):
  try: runpy.run_path(str(script),run_name='__main__')
  except SystemExit as e: rc=e.code or 0
except Exception as e:
 rc=2; print('H gate:',str(e) if re.fullmatch(r'[a-z0-9_ ]{1,100}',str(e)) else type(e).__name__)
finally:
 tool.handle_computer_use=raw_handler
 raw.seek(0)
 final=next((r for l in reversed(raw.read().splitlines()) if l.startswith('{') and (r:=json.loads(l)).get('status') in ('blocked','account_search_batch_captured')), {})
 raw.close()
 receipts=[aid for aid in aids if (home/(aid+'-receipt.json')).exists()]; gate=final.get('reason') or ''; gate=gate if re.fullmatch(r"[A-Za-z0-9_ .:()'\-]{1,130}",gate) else None
 released=status().get('locked') is False
 ev={'operation':root.name,'when':m.stamp(),'targets':aids,'receipts':receipts,'input_sent':input_sent[0],'own_tab_confirmed':owned[0], 'cleanup_ok':not input_sent[0] or (current[0] is not None and names(current[0])==names(pre[0])), 'lease_free':released,'gate':gate,'worker_exit':rc}
 m.exclusive(home/f'{batch}-status.json',ev); print(json.dumps(ev)); assert ev['cleanup_ok']
sys.exit(rc)
