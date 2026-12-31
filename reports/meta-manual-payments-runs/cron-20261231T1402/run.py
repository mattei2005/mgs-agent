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
def owner_guard(c):
 import sqlite3
 db=sqlite3.connect('file:/root/.hermes/shared/automation-continuity/queue.sqlite3?mode=ro',uri=True)
 try:
  owners=[]
  for key,source,state,cause,owner in db.execute('SELECT key,source,state,cause,owner FROM requests WHERE owner IS NOT NULL'):
   v=json.loads(source)
   if not (v.get('job_id')==c['cron_job_id'] or str(v.get('origin_thread_id') or v.get('thread_id'))==c['thread_id']):continue
   hit=db.execute("SELECT detail FROM events WHERE request_key=? AND kind='claimed' ORDER BY id DESC LIMIT 1",(key,)).fetchone()
   ev=json.loads(hit[0]) if hit else {}
   probe_only = state=='running' and cause=='waiting_human' and ev=={'owner':owner,'previous_state':'waiting_human'}
   api_phase=sys.argv[1]=='preflight' or (sys.argv[1]=='worker' and sys.argv[2] in {'regroup_funding.py','refresh_september_invoices.py','refresh_workbook.py','publish_pay_now.py','validate_workbook_readonly.py'})
   if not (probe_only and api_phase): owners.append((key,state,cause))
 finally: db.close()
 assert not owners, 'finance_recovery_owner_active:'+str(owners)
if sys.argv[1]=='preflight':
 c=json.loads((H/'digital-trust-workbook-contract.json').read_text());assert c['recurring_scope']['mode']=='active_tab_only' and not c['balance_views']['enabled'] and c['sheet_id']==794137639 and set(c['account_ids'])==set(c['recurring_scope']['account_ids']) and c['business_id']=='155263197283282' and not c['payments_authorized']; owner_guard(c); save('contract-before.json',c)
 j=job();assert j['last_dispatch']['scheduled_at']=='2026-12-31T14:02:00-05:00' and j['fire_claim']['by'] and os.environ.get('HERMES_CRON_SESSION')=='1' and os.environ.get('HERMES_CRON_AUTO_DELIVER_THREAD_ID')==c['thread_id'];pid=os.getpid(); ancestry=set()
 while pid>1:
  ancestry.add(pid); pid=int(Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1].split()[1])
 assert any(int(v.split(':')[1]) in ancestry for v in (j['fire_claim']['by'],j['fire_claim'].get('adopted_by')) if v); save('job-before.json',j)
 assert j['enabled'] and j['schedule']['expr']==c['cron_expression']=='2 8,14,21 * * *' and j['timezone']==c['schedule_timezone']=='America/New_York' and c['thread_id']=='1563926766286803004' and c['cron_job_id']==j['id'] and c['spreadsheet_id']=='1PrKBawAGgRxx1LPcjcf8U6QH4ZcJfJTn-niJ2SzCdyU' and j['origin']['user_id']=='344196393512075265' and j['origin']['thread_id']==c['thread_id'] and j['deliver']=='discord:1496267442899521627:'+c['thread_id']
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
 print(json.dumps({'status':'preflight_pass','accounts':len(c['account_ids']),'h_targets':len(c['pay_now_account_ids']),'all_tabs_baseline':True,'concurrent_recovery_writers':0}))
elif sys.argv[1] in ('surface','surface-final'):
 if sys.argv[1]=='surface-final':B=B/'pc1-final';B.mkdir(exist_ok=False)
 owner_guard(json.loads((H/'digital-trust-workbook-contract.json').read_text()))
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
elif sys.argv[1]=='guarded-h':
 sys.argv=[sys.argv[0]]+sys.argv[2:]; exec(compile((B/'guarded-h.py').read_text(),str(B/'guarded-h.py'),'exec'),globals())
elif sys.argv[1] in ('worker','activity','verify-activity'):
 name=sys.argv[2];j=job();bj=json.loads((B/'job-before.json').read_text());assert j['enabled'] and j['last_dispatch']==bj['last_dispatch'] and j['fire_claim']['by']==bj['fire_claim']['by'],'claim_changed'
 owner_guard(json.loads((H/'digital-trust-workbook-contract.json').read_text()))
 if sys.argv[1]=='verify-activity':
  runpy.run_path(str(B/'D/verify-activity.py'),run_name='__main__');sys.exit(0)
 if sys.argv[1]=='activity':
  allowed={v['account_id'] for v in json.loads((B/'refresh_workbook.log').read_text())['pending_ui']}; assert name in allowed
  sys.argv=[str(B/'activity-read.py'),'--account-id',name,'--run-dir',str(B/'D'),'--owned-tab-proof',str(B/'surface-elements.json')]; runpy.run_path(sys.argv[0],run_name='__main__');sys.exit(0)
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
   result=real_request(self,method,url,*args,**kwargs)
   if u.hostname=='graph.facebook.com' and method=='GET' and path=='me':
    from datetime import timezone
    body=result.json(); error=body.get('error') or {}
    retained={}
    for k in ('x-app-usage','x-business-use-case-usage','x-ad-account-usage'):
     try: raw=json.loads(result.headers.get(k,''))
     except (ValueError,TypeError): continue
     def clean(x):
      if isinstance(x,list):return [clean(y) for y in x]
      if not isinstance(x,dict): return None
      numerics={a:b for a,b in x.items() if a in ('call_count','total_cputime','total_time','estimated_time_to_regain_access','acc_id_util_pct','reset_time_duration') and type(b) in (int,float)}
      return numerics or [clean(y) for y in x.values() if type(y) in (list,dict)]
     retained[k]=clean(raw)
    raw_retry=result.headers.get('Retry-After','')
    diag={'checked_at':datetime.now(timezone.utc).isoformat(),'endpoint':'me','http':result.status_code,'code':error.get('code'),'subcode':error.get('error_subcode'),'is_transient':error.get('is_transient'),'retry_after_seconds':int(raw_retry) if raw_retry.isdecimal() else None,'usage':retained}
    save(f"graph-admission-{name}-{datetime.now().strftime('%H%M%S%f')}.json",diag)
   return result
  requests.Session.request=guard
 if name in {'read_pc1_accounts_list.py','read_pc1_accounts_uia.py','read_pc1_billing_history.py','read_pc1_history_uia.py'}:
  from tools.computer_use import tool
  # Preserve full capture; this worker hands pixels to explicit vision verification, not redundant aux pre-analysis.
  tool._should_route_through_aux_vision=lambda:False
  raw_handler=tool.handle_computer_use
  def capture_metadata(args,*a,**kw):
   d=raw_handler(args,*a,**kw)
   if isinstance(d,str):
    try:d=json.loads(d)
    except json.JSONDecodeError:pass
   if isinstance(d,dict) and d.get('_multimodal'):
    assert args.get('action')=='capture' and args.get('mode')=='vision'
    return d['meta']
   return d
  tool.handle_computer_use=capture_metadata
 if name=='refresh_september_invoices.py':
  c=current
  # The BM index alone authorizes outside-account attribution (no individual lookup).
  src=(S/name).read_text()
  orig="\n  act=graph('act_'+aid,{'fields':'account_id,name,currency,business'});assert act['account_id']==aid and act['business']['id']==c['business_id']and act['currency']=='USD';outside_info.append({'account_id':aid,'name':act['name'],**by[aid]})"
  assert src.count(orig)==1 and c['recurring_scope']['mode']=='active_tab_only'
  src=src.replace(orig,"\n  outside_info.append({'account_id':aid,'source':'business_invoices_index',**by[aid]})")
  gate=" for x in september:\n  assert x['currency']"
  diagnostic=""" missing=[{'period':x.get('billing_period'),'invoice':x.get('invoice_id'),'status':x.get('payment_status'),'currency':x.get('currency'),'in_active_scope':any(aid in c['account_ids'] for aid in x.get('ad_account_ids',[])),'account_count':len(x.get('ad_account_ids',[])),'due_shape':list(x.get('amount_due') or {})} for x in invoices if x.get('billing_period','')<=period and not (x.get('amount_due') or {}).get('amount_in_hundredths') and (x.get('amount_due') or {}).get('amount_in_hundredths')!=0]
 if missing:
  save(os.environ.get('MGS_INVOICE_DIAGNOSTIC','invoice-missing-due.json'),{'at':datetime.now().astimezone().isoformat(),'selected_period':period,'pages':pages,'missing_due':missing,'sheet_writes':0})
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
  diagnostic=os.environ['MGS_FINANCE_ATTEMPT_DIAGNOSTIC']; save(diagnostic,{'at':datetime.now().astimezone().isoformat(),'missing_batch_balance':missing,'sheet_writes':0})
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
 if name=='read_pc1_accounts_list.py' and os.getenv('MGS_RESUME_H_SEARCH_CHIP')=='1':
  src=(S/name).read_text()
  anchor=" for aid in a.account_ids:\n  t=lookup[aid];cap();gate();ss=search();assert len(ss)==1,'search_not_unique';"
  guarded=''' previous_query=None
 for aid in a.account_ids:
  t=lookup[aid];cap();gate();ss=search()
  chips=[e for e in es if e.get('role')=='Button' and e.get('label','').startswith('Clear Name contains ')]
  if chips:
   assert created and previous_query and len(chips)==1 and chips[0]['label']=='Clear Name contains '+previous_query,'unknown_filter_do_not_clear'
   act({'action':'click','element':chips[0]['index']})
   for _ in range(12):
    cap();gate();ss=search()
    remaining=[e for e in es if e.get('role')=='Button' and e.get('label','').startswith('Clear Name contains ')]
    if not remaining and len(ss)==1 and any(e.get('role')=='DataItem' and ' ID: ' in e.get('label','') for e in es):break
    time.sleep(0.5)
   else:raise RuntimeError('owned_filter_clear_not_verified')
  assert len(ss)==1,'search_not_unique'
  previous_query=t['name']
  '''
  assert src.count(anchor)==1; src=src.replace(anchor,guarded)
  if os.getenv('MGS_H_USE_UIA')=='1':
   old="act({'action':'click','coordinate':search_pixel_point(ss[0],last)});gate();act({'action':'key','keys':'ctrl+a'});act({'action':'type','text':t['name']});deadline="
   new="assert created,'owned_tab_unproven'; gate(); reply=call({'action':'set_value','element':ss[0]['index'],'value':t['name']}); assert reply.get('ok') is True and not reply.get('code') and not reply.get('error'),'uia_set_failed'; deadline="
   assert src.count(old)==1; src=src.replace(old,new)
   old_snap='pic=snap(aid);matches='
   new_snap="full=json.loads(Path(last['elements_file']).read_text()) if last.get('elements_file') else last; (B/(aid+'-elements.json')).write_text(json.dumps(full,ensure_ascii=False)); pic=snap(aid);matches="
   assert src.count(old_snap)==1; src=src.replace(old_snap,new_snap)
  env={'__name__':'__main__','__file__':str(S/name)}
  sys.argv=[str(S/name)]+sys.argv[3:];sys.path.insert(0,str(S));exec(compile(src,str(S/name),'exec'),env);sys.exit(0)
 sys.argv=[str(S/name)]+sys.argv[3:];runpy.run_path(str(S/name),run_name='__main__')