import fcntl,json,os,sys,tempfile,subprocess
from pathlib import Path
from datetime import datetime
os.umask(0o077)
b=Path(__file__).resolve().parent;r=Path('/root/mgs-agent'); data=r/'data'; h=data/'meta-manual-payments'
read=lambda p:json.loads(Path(p).read_text())
rez=read(b/'financial-validation.json'); slot=rez['scheduled_at']; j=next(x for x in read('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']=='2ee720363d7d'); assert j['last_dispatch']['scheduled_at']==slot and j['fire_claim']['by']==rez['claim_owner']; assert not rez['pending_ui'] and rez['other_sheet_data_unchanged'] and rez['business_refresh_complete']
p=h/'digital-trust-workbook-contract.json'; ip=data/'infra-inventory.json'; audit=r/'logs/events-audit.jsonl'; source=str(b/'financial-validation.json'); uid='meta-manual-payments-'+rez['source_key'].rsplit(':',1)[1]; now=datetime.now().astimezone().isoformat()
def atom(path,obj,original):
 fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
 try:
  with os.fdopen(fd,'w') as f: json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  assert path.read_bytes()==original,'concurrent_operational_state_write'
  os.chmod(tmp,path.stat().st_mode&0o777);os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def snapshot(name,raw):
 with (b/name).open('xb') as f:f.write(raw)
def event(kind,**kw):
 line=dict(at=now,event=kind,agent='zeus',job_id=j['id'],source_thread_id=j['origin']['thread_id'],slot=slot,evidence=source,inventory_id=uid,**kw)
 with audit.open('a') as f:f.write(json.dumps(line,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
 with audit.open('rb') as f:
  f.seek(max(0,audit.stat().st_size-32768));assert any(json.dumps(line,ensure_ascii=False).encode() in x for x in f)
mode=sys.argv[1]; route=read(b/'pc1-close-readback.json'); assert route['lease_free'] and route['same_capture_window']
with (h/'writer.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); base=p.read_bytes(); inv=ip.read_bytes(); c=json.loads(base); i=json.loads(inv); items=i['runtime_artifacts']; initial=read(b/'contract-before.json');
 for k in ['account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views','spreadsheet_id','sheet_id','payments_authorized','month_since','month_until','business_id']:
  assert c[k]==initial[k]
 if mode=='record':
  assert c['latest_refresh_qualification']['scheduled_at']<slot and not any(x.get('id')==uid for x in items)
  snapshot('contract-pre-closure.json',base);snapshot('inventory-pre-closure.json',inv)
  fields=['status','scheduled_at','verified_at','accounts','groups','fresh_metrics_count','fresh_h_count','pending_ui','average_periods','month_periods','invoice_period','invoices_pending','invoice_due_usd','business_refresh_complete','other_sheet_data_unchanged','archived_accounts_preserved','next_run_at','payments_executed','billing_changes','cron_changes']
  qual={k:rez[k] for k in fields}|dict(evidence=source,historical_blank_d_count=len(rez['historical_blank_d']),fresh_d_proofs=rez['fresh_d_count'],new_event_pending_count=0,report_infra_status='pending',browser_visible_tab_count_preserved=True,lease_free=True)
  prior=c['pending_card_history']; d=read(b/'D/events-reconciled.json'); c['pending_card_history']=dict(status='no_current_event_pending',account_ids=[],pending_ui=[],resolved_account_ids=sorted(d),evidence=source,verified_at=rez['verified_at'],historical_blank_count=len(rez['historical_blank_d']),history_gaps_are_not_zero=True,prior_evidence=prior.get('evidence')); c['latest_refresh_qualification']=qual
  c['next_run_at']=j['next_run_at']; c['general_refresh_blocker']=None
  skill_receipt=b/'skill-mirror-sha256.txt'; subprocess.run(['sha256sum','-c',str(skill_receipt)],capture_output=True,check=True)
  procedure=dict(skill='meta-manual-payments-planning',references=['accounts-list-search.md'],changes='Approved owned-tab Search UIA ValuePattern recovery after empty synthetic input; exact missing IDs and full AX/pixels verified',mirror_readback=str(skill_receipt),live_collector_changed=False)
  items.append(dict(id=uid,agent='zeus',type='scheduled_financial_refresh',status=rez['status'],scheduled_at=slot,evidence=source,updated_at=now,report_infra_status='pending',pc1_binding_changed=False,pc1_surface_readback=str(b/'pc1-close-readback.json'),procedure_update=procedure,verification=qual.copy()));
  atom(p,c,base);atom(ip,i,inv)
  cp=data/'agent-checkpoints.json';snapshot('checkpoints-pre-closure.json',cp.read_bytes()); marker='meta-manual-payments-digital-trust'; out=subprocess.run([sys.executable,str(r/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',marker,'--agent','zeus','--thread-id',j['origin']['thread_id'],'--objective','Atualização financeira recorrente: Digital Trust, mesmo workbook e job','--state',f'Rodada {slot} validada: {rez["accounts"]} contas ativas, {rez["fresh_h_count"]} saldos H e {rez["d_events_reconciled"]} eventos D reconciliados; nenhuma pendência nova, abas congeladas intactas; nenhum pagamento ou mudança de billing.','--next-step',f'Próximo tick no mesmo job: {j["next_run_at"]}. Preservar escopo ativo e vazios históricos em D.','--source',source],text=True,capture_output=True,check=True); assert next(x for x in read(cp)['checkpoints'] if x['id']==marker)['source']==source
  event('meta_manual_payments_scheduled_refresh_validated',verification=qual,pc1_binding_changed=False)
 elif mode=='reconcile-record':
  marker='meta-manual-payments-digital-trust'; cp=data/'agent-checkpoints.json'; qual=c['latest_refresh_qualification']; target=next(x for x in items if x.get('id')==uid)
  assert next(x for x in read(cp)['checkpoints'] if x['id']==marker)['source']==qual['evidence']==target['evidence']==source
  assert target['verification']==qual and qual['report_infra_status']=='pending'
  with audit.open('rb') as f:
   f.seek(max(0,audit.stat().st_size-524288)); prior=any(uid.encode() in l and b'meta_manual_payments_scheduled_refresh_validated' in l for l in f)
  if not prior:event('meta_manual_payments_scheduled_refresh_validated',verification=qual,pc1_binding_changed=False)
 elif mode=='ack':
  msg=read(b/'report-infra-readback.json');assert msg['status']=='posted_readback_verified'; target=next(x for x in items if x.get('id')==uid); qual=c['latest_refresh_qualification'];assert qual['evidence']==source and target['evidence']==source
  fields=dict(report_infra_status=msg['status'],report_infra_message_id=msg['message_id']);qual.update(fields);target.update(fields);target['verification'].update(fields);atom(p,c,base);atom(ip,i,inv);event('meta_manual_payments_report_infra_verified',message_id=msg['message_id'])
 else:raise ValueError(mode)
 assert read(p)['latest_refresh_qualification']['evidence']==source and next(x for x in read(ip)['runtime_artifacts'] if x.get('id')==uid)['verification']==read(p)['latest_refresh_qualification']
 print(json.dumps({'status':'verified','mode':mode,'report_infra':read(p)['latest_refresh_qualification']['report_infra_status']}))
