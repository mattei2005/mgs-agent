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
if sys.argv[1]=='preflight':
 c=json.loads((H/'digital-trust-workbook-contract.json').read_text());assert c['recurring_scope']['mode']=='active_tab_only' and not c['balance_views']['enabled'] and c['sheet_id']==794137639 and set(c['account_ids'])==set(c['recurring_scope']['account_ids']) and c['business_id']=='155263197283282' and not c['payments_authorized'];save('contract-before.json',c)
 j=job();assert j['last_dispatch']['scheduled_at']=='2026-12-19T14:02:00-05:00' and j['fire_claim']['by'] and os.environ.get('HERMES_CRON_SESSION')=='1' and os.environ.get('HERMES_CRON_AUTO_DELIVER_THREAD_ID')==c['thread_id'];pid=os.getpid(); ancestry=set()
 while pid>1:
  ancestry.add(pid); pid=int(Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1].split()[1])
 assert any(int(v.split(':')[1]) in ancestry for v in (j['fire_claim']['by'],j['fire_claim'].get('adopted_by')) if v); save('job-before.json',j)
 assert j['enabled'] and j['schedule']['expr']==c['cron_expression']=='2 8,14,21 * * *' and j['timezone']==c['schedule_timezone']=='America/New_York' and c['thread_id']=='1563926766286803004' and c['cron_job_id']==j['id'] and c['spreadsheet_id']=='1PrKBawAGgRxx1LPcjcf8U6QH4ZcJfJTn-niJ2SzCdyU' and '1563926766286803004' in json.dumps(j)
 assert c['account_scope_authority_message']==c['recurring_scope']['authority_message_id']=='1579207862499155989' and (c['month_since'],c['month_until'])==('2026-11-01','2026-11-30')
 exceptions=set(c['recurring_scope']['zero_balance_active_exceptions']); assert '1770569568407466' in exceptions and '1929541528211413' in exceptions and exceptions<=set(c['account_ids'])
 active=set(c['account_ids']);archive=set(c['archived_account_ids']);assert len(active)==len(c['account_ids']) and not active&archive and set(c['pay_now_account_ids'])<=active and '1770569568407466' in active and '1770569568407466' in c['recurring_scope']['zero_balance_active_exceptions']
 workers=['regroup_funding.py','refresh_september_invoices.py','refresh_workbook.py','read_pc1_accounts_list.py','read_pc1_billing_history.py','publish_pay_now.py','mgs_finance_continuity.py'];ps=subprocess.check_output(['ps','-eo','pid,comm,args'],text=True)
 assert not any(any(n in line for n in workers) and 'python' in line.split(None,2)[1].lower() for line in ps.splitlines()),'concurrent_worker'
 with (H/'writer.lock').open('a') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
 sys.path.insert(0,'/root/mgs-agent/scripts');from mgs_automation_continuity import Queue
 q=Queue();active_recoveries=[x for x in q.open() if (c['cron_job_id'] in str(x.get('source','')) or c['thread_id'] in str(x.get('source',''))) and x['owner']];assert all(x.get('cause')=='waiting_human' and x.get('state')=='running' for x in active_recoveries),'finance_recovery_writer_active'
 import mgs_google_workspace_auth as g
 g.load_env();assert all(os.getenv(k)=='service_account' for k in ['ARES_DRIVE_AUTH_MODE','MGS_DRIVE_AUTH_PRIMARY','MGS_GOOGLE_SHEETS_AUTH_MODE','MGS_META_APP_ROLES_GOOGLE_AUTH_MODE'])
 sa=g.load_service_account();assert sa['project_id']=='mgs-core-prod' and sa['client_email']=='mgsagent@mgs-core-prod.iam.gserviceaccount.com' and sa['private_key'];t=g.service_account_access_token()
 for name,url in [('drive-before.json','https://www.googleapis.com/drive/v3/files/'+c['spreadsheet_id']+'?supportsAllDrives=true&fields=id,name,capabilities,trashed'),('workbook-before.json','https://sheets.googleapis.com/v4/spreadsheets/'+c['spreadsheet_id']+'?includeGridData=true')]:
  st,d=g.api_json('GET',url,t,quota_project='mgs-core-prod');assert st==200
  if name.startswith('drive'):assert d['id']==c['spreadsheet_id'] and d['capabilities']['canEdit'] and not d.get('trashed')
  else:
   assert d['spreadsheetId']==c['spreadsheet_id']; sheets={s['properties']['sheetId']:s for s in d['sheets']}; v=sheets[c['sheet_id']]; assert v['properties']['title']==c['sheet_title'] and not v['properties'].get('hidden')
   assert set(c['recurring_scope']['frozen_sheet_ids'])<=set(sheets) and sum(s['properties']['title']=='Sheet1' for s in d['sheets'])==1
   rows=[r.get('values',[]) for data in v['data'] for r in data.get('rowData',[])]; ids=[m[1] for cs in rows if cs and (m:=re.match(r'^ID da conta: (\d+)\b',cs[0].get('note','')))];assert len(ids)==len(active) and set(ids)==active
   row=next(cs for cs in rows if cs and re.match(r'^ID da conta: 1770569568407466\b',cs[0].get('note','')));assert row[0]['userEnteredValue']['stringValue']=='Mavroa-US-SHEIN-ES-07-G004'
  save(name,d)
 print(json.dumps({'status':'preflight_pass','accounts':len(c['account_ids']),'h_targets':len(c['pay_now_account_ids']),'all_tabs_baseline':True,'concurrent_recovery_owners':0}))
elif sys.argv[1]=='surface':
 os.environ['HERMES_CUA_DRIVER_CMD']='/root/mgs-agent/scripts/mgs-pc1-cua-driver-ssh.sh'
 from tools.computer_use.tool import handle_computer_use,release_computer_use_session
 from tools.computer_use import cua_backend
 from tools.computer_use import tool
 tool._should_route_through_aux_vision=lambda:False
 cua_backend._computer_use_max_image_dimension=lambda:3200;cua_backend._cua_configured_ax_max_elements=lambda:2400
 session=os.environ['HERMES_SESSION_ID'];lock='/root/mgs-agent/scripts/mgs-pc1-computer-use-lock.py';p=subprocess.run([sys.executable,lock,'acquire','--agent','zeus','--session-id',session,'--thread-id','1563926766286803004','--ttl','300'],capture_output=True,text=True)
 if p.returncode:save('surface-lease-busy.json',json.loads(p.stdout));raise RuntimeError('pc1_lease_busy')
 try:
  binding=json.loads((H/'pc1-browser-surface.json').read_text());w=subprocess.run(['/root/mgs-agent/scripts/mgs-pc1-cua-driver-ssh.sh','call','list_windows'],capture_output=True,text=True,timeout=45);assert w.returncode==0;windows=json.loads(w.stdout)['windows'];candidates=[x for x in windows if 'chrome' in str(x.get('app_name','')).lower() or 'credential' in str(x.get('app_name','')).lower() or str(x.get('title','')).casefold() in ('windows security','save as','salvar como')]
  save('window-discovery.json',[{'pid':x['pid'],'window_id':x['window_id'],'minimized':x.get('minimized'),'approved_handle':x['pid']==binding['pid'] and x['window_id']==binding['window_id'],'save_dialog':str(x.get('title','')).lower() in ['save as','salvar como'],'native_credential':'credential' in str(x.get('app_name','')).lower()} for x in candidates]);assert sum(x['pid']==binding['pid'] and x['window_id']==binding['window_id'] for x in candidates)==1,'approved_chrome_not_live'
  args={'action':'capture','pid':binding['pid'],'window_id':binding['window_id'],'mode':'ax'};raw=handle_computer_use(args,session_id=session);d=json.loads(raw) if isinstance(raw,str) else raw;assert not d.get('error');save('surface.json',d);es=json.loads(Path(d['elements_file']).read_text()) if d.get('elements_file') else d;save('surface-elements.json',es)
  raw=handle_computer_use({**args,'mode':'vision'},session_id=session);v=json.loads(raw) if isinstance(raw,str) else raw;pic=(v.get('meta') if v.get('_multimodal') else v).get('screenshot_path');assert pic and Path(pic).is_file();shutil.copy2(pic,B/'surface.png')
  labels='\n'.join(x.get('label','') for x in es.get('elements',[]));print(json.dumps({'screenshot':str(B/'surface.png'),'pid':binding['pid'],'window_id':binding['window_id'],'profile_rodolfo':'Rodolfo' in labels,'passkey_gate':bool(re.search(r'If you don.t have a passkey for Facebook|security/twofactor/reauth|Confirm it.s you',labels,re.I)),'native_gate':'Windows Security' in labels,'accounts':'Accounts' in labels,'windows':json.loads((B/'window-discovery.json').read_text())}))
  if len(sys.argv)>2 and sys.argv[2]=='native':
   for x in candidates:
    if 'credential' not in x.get('app_name','').lower():continue
    raw=handle_computer_use({'action':'capture','pid':x['pid'],'window_id':x['window_id'],'mode':'vision'},session_id=session); v=json.loads(raw) if isinstance(raw,str) else raw; pic=(v.get('meta') if v.get('_multimodal') else v).get('screenshot_path')
    if pic and Path(pic).is_file():shutil.copy2(pic,B/f"native-{x['pid']}-{x['window_id']}.png")
 finally:release_computer_use_session(session);subprocess.run([sys.executable,lock,'release','--agent','zeus','--session-id',session],capture_output=True,text=True)
elif sys.argv[1]=='cleanup-timeout':
 os.environ['HERMES_CUA_DRIVER_CMD']='/root/mgs-agent/scripts/mgs-pc1-cua-driver-ssh.sh'
 from tools.computer_use import tool,cua_backend
 tool._should_route_through_aux_vision=lambda:False
 cua_backend._cua_configured_ax_max_elements=lambda:2400
 session=os.environ['HERMES_SESSION_ID']; lock='/root/mgs-agent/scripts/mgs-pc1-computer-use-lock.py'; lk=[sys.executable,lock]; who=['--agent','zeus','--session-id',session]; binding=json.loads((H/'pc1-browser-surface.json').read_text()); c=json.loads((B/'contract-before.json').read_text())
 subprocess.run(lk+['acquire']+who+['--thread-id',c['thread_id'],'--ttl','240'],capture_output=True,check=True)
 try:
  def call(args):
   x=tool.handle_computer_use(args|{'pid':binding['pid'],'window_id':binding['window_id']},session_id=session); return json.loads(x) if isinstance(x,str) else x
  def cap():
   x=call({'action':'capture','mode':'ax'}); assert not x.get('error'); return json.loads(Path(x['elements_file']).read_text()) if x.get('elements_file') else x
  def tablist(d):return [x for x in d['elements'] if x.get('role')=='TabItem' and (x.get('bounds') or [0,999])[1]<50]
  def titles(ts):return [x['label'].split(' - Memory usage')[0] for x in ts]
  old=titles(tablist(json.loads((B/'surface-elements.json').read_text()))); pre=cap(); recent=tablist(pre); assert len(recent)==len(old)+1 and titles(recent)[:-1]==old and re.search(r'Meta Business Suite|Billing',recent[-1]['label'],re.I)
  labels='\n'.join(x.get('label','') for x in pre['elements']);assert 'Billing & payments' in labels and not re.search(r'Windows Security|If you don.t have a passkey',labels)
  last=recent[-1]; bounds=last['bounds']; buttons=[x for x in pre['elements'] if x.get('role')=='Button' and x.get('label')=='Close' and x['index']==last['index']+1 and bounds[0]<x['bounds'][0]<bounds[0]+bounds[2] and x['bounds'][1]<40]; assert len(buttons)==1
  clicked=call({'action':'click','element':buttons[0]['index']}); assert not clicked.get('error') and not clicked.get('code')
  import time
  for i in range(4):
   time.sleep(1); post=cap()
   if titles(tablist(post))==old:break
  assert titles(tablist(post))==old,'timeout_cleanup_not_verified';save('timeout-cleanup-readback.json',{'status':'own_tab_closed','baseline_tabs':len(old),'readback_tabs':len(tablist(post))});print('own_tab_closed_readback')
 finally:tool.release_computer_use_session(session);subprocess.run(lk+['release']+who,capture_output=True,check=True)
elif sys.argv[1]=='worker':
 name=sys.argv[2];j=job();bj=json.loads((B/'job-before.json').read_text());assert j['enabled'] and j['last_dispatch']==bj['last_dispatch'] and j['fire_claim']['by']==bj['fire_claim']['by'],'claim_changed'
 if name in {'regroup_funding.py','refresh_september_invoices.py','refresh_workbook.py'}:
  from urllib.parse import urlparse
  import requests
  c0=json.loads((B/'contract-before.json').read_text()); current=json.loads((H/'digital-trust-workbook-contract.json').read_text());allowed=set(current['account_ids']); assert allowed==set(c0['account_ids']) and current['sheet_id']==c0['sheet_id']
  real_request=requests.Session.request
  account_path=re.compile(r'act_([0-9]+)(?:/(insights|activities))?')
  def is_active(path):
   m=account_path.fullmatch(path); return bool(m and m[1] in allowed)
  def guard(self,method,url,*args,**kwargs):
   u=urlparse(url)
   if u.hostname=='graph.facebook.com':
    assert u.scheme=='https' and u.path.startswith('/v26.0/') and not u.fragment
    path=u.path.removeprefix('/v26.0/')
    if method=='GET':
     assert path=='me' or (name=='refresh_september_invoices.py' and path==c0['business_id']+'/business_invoices') or is_active(path),'graph_get_outside_scope'
    else:
     assert method=='POST' and path=='' and name in {'regroup_funding.py','refresh_workbook.py'},'graph_non_read_blocked'
     batch=json.loads(kwargs['data']['batch']); assert batch and len(batch)<=40
     for ent in batch:
      assert set(ent)=={'method','relative_url'} and ent['method']=='GET'
      rel=urlparse(ent['relative_url']);assert not rel.scheme and not rel.netloc and not rel.fragment and is_active(rel.path),'graph_batch_child_outside_scope'
   return real_request(self,method,url,*args,**kwargs)
  requests.Session.request=guard
 if name in {'read_pc1_accounts_list.py','read_pc1_accounts_uia.py','read_pc1_billing_history.py','read_pc1_history_uia.py'}:
  from tools.computer_use import tool
  # Preserve full capture; this worker hands pixels to explicit vision verification, not redundant aux pre-analysis.
  tool._should_route_through_aux_vision=lambda:False
  raw_handler=tool.handle_computer_use
  def capture_metadata(args,*a,**kw):
   d=raw_handler(args,*a,**kw)
   if isinstance(d,dict) and d.get('_multimodal'):
    assert args.get('action')=='capture' and args.get('mode')=='vision'
    return d['meta']
   return d
  tool.handle_computer_use=capture_metadata
 if name=='read_pc1_history_uia.py':
  src=(S/name).read_text()
  a="r=action({'action':'key','keys':'return','delivery_mode':'foreground','bring_to_front':True});"
  b="sx,sy,sw,sh=ss[0]['bounds'];assert sx>=0 and sy>=0 and sw>=150 and sh>=15 and sx+sw<=capture_size[0] and sy+sh<=capture_size[1] and sy<300,'unsafe_suggestion_bounds';r=action({'action':'click','coordinate':[round(sx+min(150,sw/3)),round(sy+sh/2)],'delivery_mode':'background'});"
  assert src.count(a)==1; src=src.replace(a,b)
  sc="  action({'action':'scroll','coordinate':[round(capture_size[0]*.7),round(capture_size[1]*.7)],'direction':'down','amount':5,'delivery_mode':'foreground','bring_to_front':True});time.sleep(1);full,es,text=cap()"
  sr="  prior=dates[0]['bounds'][1]; result=call({'action':'scroll','coordinate':[round(capture_size[0]*.60),round(capture_size[1]*.68)],'direction':'down','amount':5,'delivery_mode':'background'}); (B/f'scroll-{attempt}.json').write_text(json.dumps({k:result.get(k) for k in ('ok','code','effect','error','delivery_mode')})); time.sleep(1);full,es,text=cap(); now=[e['bounds'][1] for e in es if e.get('role')=='Text' and e.get('label')=='Date' and e.get('bounds')];\n  if not now or now[0]>=prior:\n   marks={tuple(e['bounds']) for e in es if e.get('role')=='Text' and e.get('label')=='No payment due at this time.' and e.get('bounds') and 390<=e['bounds'][0]<=650 and 170<e['bounds'][1]<capture_size[1]-45}; assert len(marks)==1,'static_history_focus_not_unique'; x,y,w,h=next(iter(marks)); action({'action':'click','coordinate':[round(x+w/2),round(y+h/2)],'delivery_mode':'background'}); full,es,text=cap(); rr=call({'action':'key','keys':'end','delivery_mode':'background'}); (B/'history-end.json').write_text(json.dumps({k:rr.get(k) for k in ('ok','code','effect','error','delivery_mode')})); time.sleep(1);full,es,text=cap(); now=[e['bounds'][1] for e in es if e.get('role')=='Text' and e.get('label')=='Date' and e.get('bounds')]; assert now and now[0]<prior,'history_viewport_did_not_advance'"
  assert src.count(sc)==1
  if os.environ.get('MGS_HISTORY_SCROLLBAR')=='1':
   sr="  prior=dates[0]['bounds'][1];   vs=call({'action':'capture','mode':'vision','pid':bind['pid'],'window_id':bind['window_id']}); cur=B/f'history-viewport-{attempt}.png'; shutil.copy2(vs['screenshot_path'],cur);\n  from PIL import Image\n  reference=Image.open(os.environ['MGS_HISTORY_SCROLL_REFERENCE']).convert('RGB'); actual=Image.open(cur).convert('RGB'); assert actual.size==reference.size==(2558,1390),'viewport_geometry_changed'; area=(2512,909,2528,1009); assert actual.crop(area).tobytes()==reference.crop(area).tobytes(),'scrollbar_pixels_changed'; full,es,text=cap(); assert 'No payment due at this time.' in text and actual.crop((111,38,1440,77)).tobytes()==reference.crop((111,38,1440,77)).tobytes(),'billing_identity_before_scroll_unproved'; result=call({'action':'click','coordinate':[2520,1000],'delivery_mode':'background'}); (B/f'scrollbar-click-{attempt}.json').write_text(json.dumps({k:result.get(k) for k in ('ok','code','effect','error','delivery_mode')})); time.sleep(1.2);full,es,text=cap(); (B/'history-moved-ax.json').write_text(json.dumps(full,ensure_ascii=False)); now=[e['bounds'][1] for e in es if e.get('role')=='Text' and e.get('label')=='Date' and e.get('bounds')]; assert now and now[0]<prior,'scrollbar_did_not_advance_history'"
  if os.environ.get('MGS_HISTORY_ACTIVITY')=='1':
   sr="  vs=call({'action':'capture','mode':'vision','pid':bind['pid'],'window_id':bind['window_id']}); cur=B/'details-baseline.png'; shutil.copy2(vs['screenshot_path'],cur);\n  from PIL import Image\n  reference=Image.open(os.environ['MGS_HISTORY_SCROLL_REFERENCE']).convert('RGB'); actual=Image.open(cur).convert('RGB'); area=(111,38,1440,77); assert actual.size==reference.size and actual.crop(area).tobytes()==reference.crop(area).tobytes(),'details_address_pixel_changed'; full,es,text=cap(); hits=[e for e in es if e.get('label')=='Payment activity' and e.get('role') in ('Hyperlink','Button') and e.get('bounds') and 40<e['bounds'][0]<350 and 100<e['bounds'][1]<800]; (B/'details-ax.json').write_text(json.dumps(full,ensure_ascii=False)); assert len({tuple(e['bounds']) for e in hits})==1,'payment_activity_control_not_unique'; x,y,w,h=hits[0]['bounds']; action({'action':'click','coordinate':[round(x+min(70,w/2)),round(y+h/2)],'delivery_mode':'background'});\n  for _ in range(6):\n   time.sleep(2);full,es,text=cap();\n   if 'Transaction ID' in text or 'No transactions' in text or ('Payment activity' in text and '\\nDate\\nPayment method\\nAmount\\nStatus\\n' in text):break\n  (B/'activity-ax.json').write_text(json.dumps(full,ensure_ascii=False)); vs=call({'action':'capture','mode':'vision','pid':bind['pid'],'window_id':bind['window_id']}); shutil.copy2(vs['screenshot_path'],B/'activity.png'); break"
  if os.environ.get('MGS_HISTORY_ACTIVITY_CURRENT')=='1':
   # Scope the read-only navigation to the fresh Payment activity control in the owned tab.
   activity="  (B/'details-ax.json').write_text(json.dumps(full,ensure_ascii=False)); vs=call({'action':'capture','mode':'vision','pid':bind['pid'],'window_id':bind['window_id']}); shutil.copy2(vs['screenshot_path'],B/'details-baseline.png'); full,es,text=cap(); hits=[e for e in es if e.get('label')=='Payment activity' and e.get('role') in ('Hyperlink','Button') and e.get('bounds') and 40<e['bounds'][0]<350 and 100<e['bounds'][1]<800]; assert len({tuple(e['bounds']) for e in hits})==1,'payment_activity_control_not_unique'; x,y,w,h=hits[0]['bounds']; action({'action':'click','coordinate':[round(x+min(70,w/2)),round(y+h/2)],'delivery_mode':'background'});\n  for _ in range(10):\n   time.sleep(2);full,es,text=cap();\n   if 'Transaction ID' in text or 'No transactions' in text:break\n  (B/'activity-ax.json').write_text(json.dumps(full,ensure_ascii=False)); vs=call({'action':'capture','mode':'vision','pid':bind['pid'],'window_id':bind['window_id']}); shutil.copy2(vs['screenshot_path'],B/'activity.png'); break"
   # Use the activity view even when the account has a different inline history layout.
   old_condition='  if not dates or 150<=dates[0].get(\'bounds\',[0,99999])[1]<=1000:break\n'
   assert src.count(old_condition)==1; src=src.replace(old_condition,''); sr=activity
  src=src.replace(sc,sr)
  anchor='finally:\n try:\n  if created and not gate_seen:'
  block="except Exception:\n if created:\n  try:\n   diag=call({'action':'capture','mode':'vision','pid':bind['pid'],'window_id':bind['window_id']}); shutil.copy2(diag['screenshot_path'],B/'history-diagnostic.png')\n  except Exception:pass\n raise\n"
  assert src.count(anchor)==1;src=src.replace(anchor,block+anchor)
  sys.argv=[str(S/name)]+sys.argv[3:];sys.path.insert(0,str(S));exec(compile(src,str(S/name),'exec'),{'__name__':'__main__','__file__':str(S/name)});sys.exit(0)
 if name=='read_pc1_accounts_list.py' and os.environ.get('MGS_OCCURRENCE_SEARCH')=='uia_owned':
  # Occurrence-local recovery: the new UI turns a completed search into a chip.
  # Only clear the exact query already issued in the tab owned by this worker.
  src=(S/name).read_text()
  anchor=' for aid in a.account_ids:\n  t=lookup[aid];cap();gate();ss=search()'
  replacement=''' prior_query=None
 for aid in a.account_ids:
  cap();gate()
  chips=[e for e in es if e.get('role')=='Button' and e.get('label','').startswith('Clear Name contains ')]
  if chips:
   assert created and prior_query and len(chips)==1 and chips[0]['label']=='Clear Name contains '+prior_query,'unknown_filter_do_not_clear'
   result=call({'action':'click','element':chips[0]['index']});assert result.get('ok') is True and not result.get('code') and not result.get('error'),'filter_clear_failed'
   for _ in range(12):
    time.sleep(1);cap();gate()
    if len(search())==1 and any(e.get('role')=='DataItem' and ' ID: ' in e.get('label','') for e in es) and not any(e.get('label','').startswith('Clear Name contains ') for e in es):
     time.sleep(1);cap();gate()
     if len(search())==1 and any(e.get('role')=='DataItem' and ' ID: ' in e.get('label','') for e in es):break
   else:raise RuntimeError('owned_filter_rerender_not_ready')
  t=lookup[aid];prior_query=t['name'];ss=search()'''
  assert src.count(anchor)==1;src=src.replace(anchor,replacement)
  if os.environ.get('MGS_OCCURRENCE_SEARCH')=='uia_owned':
   old="act({'action':'click','coordinate':search_pixel_point(ss[0],last)});gate();act({'action':'key','keys':'ctrl+a'});act({'action':'type','text':t['name']});deadline="
   new="result=call({'action':'set_value','element':ss[0]['index'],'value':t['name']});assert result.get('ok') is True and not result.get('error') and not result.get('code'),'uia_owned_search_failed';deadline="
   assert src.count(old)==1;src=src.replace(old,new)
   src=src.replace("snap('blocked')","snap('owned-native-blocked-'+a.account_ids[0])")
   a0="cap();gate();act({'action':'key','keys':'ctrl+t'});created=True"
   a1="cap();gate();tabs_before=chrome_tabs();assert tabs_before; btn=[e for e in es if e.get('role')=='Button' and e.get('label')=='New Tab'];assert len(btn)==1; rr=call({'action':'click','element':btn[0]['index']});assert rr.get('ok') and not rr.get('code') and not rr.get('error');time.sleep(1);cap();assert chrome_tabs()[:-1]==tabs_before and len(chrome_tabs())==len(tabs_before)+1 and chrome_tabs()[-1].startswith('New Tab'),'new_owned_tab_unconfirmed';created=True"
   assert src.count(a0)==1;src=src.replace(a0,a1)
   nav="act({'action':'key','keys':'ctrl+l'});act({'action':'type','text':url});act({'action':'key','keys':'return'});deadline="
   nav2="fields=[e for e in es if e.get('role')=='Edit' and e.get('label')=='Address and search bar'];assert len(fields)==1;rr=call({'action':'set_value','element':fields[0]['index'],'value':url});assert rr.get('ok') and not rr.get('code') and not rr.get('error');time.sleep(1);cap();suggestions=[e for e in es if e.get('role')=='ListItem' and e.get('label','').startswith(url+',')];assert len(suggestions)==1,'accounts_url_not_verified';rr=call({'action':'key','keys':'return','delivery_mode':'foreground',**({'bring_to_front':True} if os.getenv('MGS_PC1_RECOVER_FOCUS')=='1' else {})});(B/('native-enter-'+a.account_ids[0]+'.json')).write_text(json.dumps({k:rr.get(k) for k in ('ok','code','effect','error','message','delivery_mode','foreground_focus')}));assert rr.get('ok') and not rr.get('code') and not rr.get('error'),'native_enter_not_confirmed';deadline="
   if os.getenv('MGS_PC1_BACKGROUND_SUGGESTION')=='1':
    before="rr=call({'action':'key','keys':'return','delivery_mode':'foreground',**({'bring_to_front':True} if os.getenv('MGS_PC1_RECOVER_FOCUS')=='1' else {})})"
    after="sx,sy,sw,sh=suggestions[0]['bounds'];assert sx>=0 and sy>=0 and sw>=150 and sh>=15 and sx+sw<=last['width'] and sy+sh<=last['height'] and sy<300,'unsafe_suggestion_bounds';rr=call({'action':'click','coordinate':[round(sx+min(150,sw/3)),round(sy+sh/2)],'delivery_mode':'background'})"
    assert nav2.count(before)==1;nav2=nav2.replace(before,after)
   assert src.count(nav)==1;src=src.replace(nav,nav2)
   marker='def gate():'
   src=src.replace(marker,"def chrome_tabs():\n return [e.get('label','').split(' - Memory usage')[0] for e in es if e.get('role')=='TabItem' and 0<=(e.get('bounds') or [0,999])[1]<50]\n"+marker)
   old_cleanup=" if created:\n  try:cap();act({'action':'key','keys':'ctrl+w'})\n  except Exception:pass\n release_computer_use_session(SESSION);subprocess.run([sys.executable,LOCK,'release','--agent','zeus','--session-id',SESSION],capture_output=True,text=True)"
   new_cleanup=""" try:
  if created:
   cap(); labels=chrome_tabs()
   assert labels[:-1]==tabs_before and len(labels)==len(tabs_before)+1 and re.search(r'Meta Business Suite|Billing|New Tab',labels[-1],re.I),'cleanup_owned_tab_not_proved'
   tabs=[e for e in es if e.get('role')=='TabItem' and 0<=(e.get('bounds') or [0,999])[1]<50]
   t=tabs[-1]; bx,by,bw,bh=t['bounds']; close=[e for e in es if e.get('role')=='Button' and e.get('label')=='Close' and e.get('index')==t['index']+1 and bx<e['bounds'][0]<bx+bw and e['bounds'][1]<50];assert len(close)==1,'owned_tab_close_not_unique'
   res=call({'action':'click','element':close[0]['index']});assert not res.get('error') and not res.get('code'),'owned_tab_close_failed'
   for _ in range(4):
    time.sleep(1);cap()
    if chrome_tabs()==tabs_before:break
   else:raise RuntimeError('owned_tab_close_not_verified')
   (B/('owned-tab-cleanup-'+a.account_ids[0]+'.json')).write_text(json.dumps({'closed_only_own_tab':True,'preserved_count':len(tabs_before)}))
 finally:
  release_computer_use_session(SESSION);subprocess.run([sys.executable,LOCK,'release','--agent','zeus','--session-id',SESSION],capture_output=True,text=True)"""
   assert src.count(old_cleanup)==1;src=src.replace(old_cleanup,new_cleanup)
  ax='  pic=snap(aid);matches='
  assert src.count(ax)==1;src=src.replace(ax,"  full=json.loads(Path(last['elements_file']).read_text()) if last.get('elements_file') else last; (B/(aid+'-elements.json')).write_text(json.dumps(full,ensure_ascii=False));pic=snap(aid);matches=")
  sys.argv=[str(S/name)]+sys.argv[3:];sys.path.insert(0,str(S));exec(compile(src,str(S/name),'exec'),{'__name__':'__main__','__file__':str(S/name)});sys.exit(0)
 if name=='refresh_september_invoices.py':
  # The legacy invoice worker may supplement the BM index with an exact-account GET outside scope. Do not let it send that request.
  from urllib.parse import urlparse
  import requests
  real=requests.Session.request;c=json.loads((H/'digital-trust-workbook-contract.json').read_text());allowed=set(c['account_ids'])
  def guarded(self,method,url,*args,**kwargs):
   u=urlparse(url);node=u.path.split('/')[-1]
   if u.hostname=='graph.facebook.com':
    assert method=='GET','meta_write_blocked';assert not node.startswith('act_') or node[4:] in allowed,'outside_scope_invoice_account_lookup_blocked'
   return real(self,method,url,*args,**kwargs)
  requests.Session.request=guarded
  # The BM index alone authorizes outside-account attribution (no individual lookup).
  src=(S/name).read_text()
  orig="\n  act=graph('act_'+aid,{'fields':'account_id,name,currency,business'});assert act['account_id']==aid and act['business']['id']==c['business_id']and act['currency']=='USD';outside_info.append({'account_id':aid,'name':act['name'],**by[aid]})"
  assert src.count(orig)==1 and c['recurring_scope']['mode']=='active_tab_only'
  src=src.replace(orig,"\n  outside_info.append({'account_id':aid,'source':'business_invoices_index',**by[aid]})")
  gate=" for x in september:\n  assert x['currency']"
  diagnostic=""" missing=[{'period':x.get('billing_period'),'invoice':x.get('invoice_id'),'status':x.get('payment_status'),'currency':x.get('currency'),'in_active_scope':any(aid in c['account_ids'] for aid in x.get('ad_account_ids',[])),'account_count':len(x.get('ad_account_ids',[])),'due_shape':list(x.get('amount_due') or {})} for x in invoices if x.get('billing_period','')<=period and not (x.get('amount_due') or {}).get('amount_in_hundredths') and (x.get('amount_due') or {}).get('amount_in_hundredths')!=0]
 if missing:
  diag=Path(os.environ['MGS_INVOICE_DIAGNOSTIC']); save(diag,{'at':datetime.now().astimezone().isoformat(),'selected_period':period,'pages':pages,'missing_due':missing,'sheet_writes':0})
"""
  assert src.count(gate)==1; src=src.replace(gate,diagnostic+gate)
  sys.argv=[str(S/name)]+sys.argv[3:];sys.path.insert(0,str(S));exec(compile(src,str(S/name),'exec'),{'__name__':'__main__','__file__':str(S/name)});sys.exit(0)
 if name=='refresh_workbook.py' and os.environ.get('MGS_FINANCE_NARROW_RETRY')=='1':
  # Meta can omit balance in a successful Graph batch child. Confirm only
  # affected exact accounts directly before starting Insights or writing.
  src=(S/name).read_text(); anchor=" accounts=batch(['act_'+t['id']+'?fields='+fields for t in targets]);plans=[];requests_meta=[]"
  replacement=anchor+'''
 missing=[]
 for target, data in zip(targets,accounts):
  if data.get('balance') not in (None, ''): continue
  aid=target['id']; verified=graph('act_'+aid,{'fields':fields})
  assert verified.get('account_id')==aid and (verified.get('business') or {}).get('id')==bm and verified.get('currency')=='USD','balance_direct_identity_mismatch:'+aid
  valid=bool(re.fullmatch(r'-?\\d+',str(verified.get('balance',''))))
  narrow=False
  if not valid:
   minimal=graph('act_'+aid,{'fields':'account_id,balance'})
   assert minimal.get('account_id')==aid,'balance_narrow_identity_mismatch:'+aid
   narrow=bool(re.fullmatch(r'-?\\d+',str(minimal.get('balance',''))))
   if narrow: verified['balance']=minimal['balance']
  missing.append({'account_id':aid,'name':verified.get('name'),'direct_balance_present':valid,'narrow_balance_present':narrow})
  if valid or narrow: data['balance']=verified['balance']
 if missing:
  diagnostic=Path(os.environ['MGS_FINANCE_ATTEMPT_DIAGNOSTIC']); save(diagnostic,{'at':datetime.now().astimezone().isoformat(),'missing_batch_balance':missing,'sheet_writes':0})
'''
  assert src.count(anchor)==1; src=src.replace(anchor,replacement)
  gating="  balance=Decimal(a['balance'])/100;average="
  assert src.count(gating)==1; src=src.replace(gating,"  balance=Decimal(a['balance'])/100 if a.get('balance') not in (None, '') else None;average=")
  formatting="'balance':str(balance),"
  assert src.count(formatting)==1; src=src.replace(formatting,"'balance':str(balance) if balance is not None else None,")
  publication="   for col,key in financial:\n    cells[col]['userEnteredValue']"
  assert src.count(publication)==1; src=src.replace(publication,"   for col,key in financial:\n    if p[key] is None:\n     assert key=='balance'; continue\n    cells[col]['userEnteredValue']")
  status="  status='updated_metrics_pending_card_history'if pending else'updated_validated'"
  assert src.count(status)==1; src=src.replace(status,"  missing_i=[p['id'] for p in planned if p['balance'] is None]\n  status='updated_partial_missing_meta_balance' if missing_i else ('updated_metrics_pending_card_history' if pending else 'updated_validated')")
  note="   if col==monthcol:header['userEnteredValue']="
  assert src.count(note)==1; src=src.replace(note,"   if col==balancecol and any(p['balance'] is None for p in planned):header['note']+=' Saldo histórico preservado somente nas contas sem balance retornado pela Meta; confira a data na nota de cada célula.'\n   if col==monthcol:header['userEnteredValue']=")
  sys.argv=[str(S/name)]+sys.argv[3:];sys.path.insert(0,str(S));exec(compile(src,str(S/name),'exec'),{'__name__':'__main__','__file__':str(S/name)});sys.exit(0)
 sys.argv=[str(S/name)]+sys.argv[3:];runpy.run_path(str(S/name),run_name='__main__')