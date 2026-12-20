import fcntl,json,os,subprocess,sys,time
from datetime import datetime
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent
root=Path('/root/mgs-agent'); state=root/'data/meta-manual-payments'; contract=state/'digital-trust-workbook-contract.json'
sys.path.insert(0,str(root/'scripts'))
from mgs_automation_continuity import Queue,native_contract_hash

def load(path): return json.loads(Path(path).read_text())
def save(path,obj):
    with path.open('x') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
    assert load(path)==obj

r=load(B/'partial-financial-validation.json'); n=load(B/'continuity-readback.json'); j0=load(B/'job-before.json'); c0=load(B/'contract-before.json')
j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==j0['id'])
assert j['fire_claim']['by']==j0['fire_claim']['by']==r['fire_claim_by'] and j['last_dispatch']==j0['last_dispatch']
assert native_contract_hash(j)==native_contract_hash(j0) and datetime.fromisoformat(j['next_run_at'])>datetime.now().astimezone()
assert not r['business_refresh_complete'] and r['other_sheet_data_unchanged'] and r['all_h_and_d_preserved'] and not r['fresh_h_count']
q=Queue(); row=q.get(n['key']); src=json.loads(row['source']); assert row['source_key']==n['source_key'] and src['checkpoint']==str(B/'partial-financial-validation.json')
assert row['state'] in ('waiting_resource','waiting_human') and not row['owner']
assert src['contract_hash']==native_contract_hash(j) and src['scheduled_at']==r['scheduled_at']
reason=row['cause']; h=src['pending_h_account_ids']; d=src['pending_d_account_ids']; prefix='pending_pc1' if row['state']=='waiting_resource' else 'blocked_meta_passkey'
if row['state']=='waiting_human':
    visual=load(B/'auth-visual.json'); assert visual.get('loaded_page_challenge') and (B/'surface.png').is_file()
    artifact=str(B/'auth-visual.json'); detail='reautenticação Meta confirmada em AX e pixels na superfície aprovada'
else:
    artifact=src['blocker_evidence']; detail='admissão do PC1 bloqueada pela fila compartilhada; autenticação atual não classificada'
receipt=dict(r,status=prefix,continuity_key=n['key'],pc1_blocker=reason,pc1_evidence=artifact,continuity_due=datetime.fromtimestamp(row['due']).astimezone().isoformat())
with (state/'writer.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    c=load(contract)
    for k in ('account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views','business_id','spreadsheet_id','sheet_id','period_policy','payments_authorized','pending_new_account_fields'):
        assert c[k]==c0[k], k
    assert c['invoice_current_period']==r['invoice_period'] and c['sheet_id']==794137639
    save(B/'contract-pre-closure.json',c)
    c['previous_refresh_qualification']=c.get('latest_refresh_qualification')
    c['latest_refresh_qualification']=receipt
    c['general_refresh_blocker']={'status':row['state'],'reason':reason,'evidence':artifact,'pending_h_account_ids':h,'pending_d_account_ids':d,'same_job_id':j['id'],'continuity_key':n['key'],'completed_layers':src['completed_layers'],'next_step':src['next_stage']}
    c['pending_card_history']={'status':prefix,'account_ids':d,'pending_ui':r['pending_ui'],'evidence':r['evidence'],'prior_evidence':c.get('pending_card_history',{}).get('evidence')}
    c['next_run_at']=j['next_run_at']
    tmp=contract.with_suffix('.20261219T2102.next'); save(tmp,c); tmp.chmod(contract.stat().st_mode & 0o777); tmp.replace(contract); assert load(contract)==c
ck='meta-manual-payments-digital-trust'
state_msg=f"Rodada {r['scheduled_at']}: funding, invoices e métricas API validados para {r['accounts']} contas ativas, abas congeladas preservadas. {len(h)} saldos H e {len(d)} contas D pendentes: {detail}. Nenhum pagamento ou alteração de billing."
subprocess.run([sys.executable,str(root/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',ck,'--agent','zeus','--thread-id',c0['thread_id'],'--objective','Atualização financeira recorrente Digital Trust, mesmo workbook e job','--state',state_msg,'--next-step',src['next_stage'],'--source',r['evidence']],capture_output=True,check=True,text=True)
assert next(x for x in load(root/'data/agent-checkpoints.json')['checkpoints'] if x.get('id')==ck)['source']==r['evidence']
ev={'at':datetime.now().astimezone().isoformat(),'event':'meta_manual_payments_scheduled_refresh_partial','agent':'zeus','job_id':j['id'],'source_thread_id':c0['thread_id'],'scheduled_at':r['scheduled_at'],'evidence':r['evidence'],'continuity_key':n['key'],'pc1_cause':reason,'fresh_metrics':r['fresh_metrics_count'],'fresh_h':0,'pending_h':len(h),'pending_d':len(d),'other_sheet_data_unchanged':True,'payments':0,'billing_changes':0,'meta_writes':0,'cron_changes':0}
with (root/'logs/events-audit.jsonl').open('a+') as f:
    fcntl.flock(f,fcntl.LOCK_EX); f.seek(0,os.SEEK_END); p=f.tell(); f.write(json.dumps(ev,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno()); f.seek(p); assert json.loads(f.readline())==ev
save(B/'closure-state-readback.json',receipt)
print(json.dumps({'state':prefix,'contract_checkpoint_audit_readback':True,'queue':row['state'],'metrics':r['fresh_metrics_count'],'H_pending':len(h),'D_pending':len(d),'cron_changes':0}))
