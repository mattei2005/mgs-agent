import fcntl, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

os.umask(0o077)
B=Path(__file__).resolve().parent
ROOT=Path('/root/mgs-agent'); DATA=ROOT/'data'; H=DATA/'meta-manual-payments'
sys.path.insert(0,str(ROOT/'scripts'))
from mgs_automation_continuity import Queue, native_contract_hash
from mgs_automation_supervisor import build_prompt

def load(p): return json.loads(Path(p).read_text())
def save(p, obj):
    if p.exists():
        assert load(p)==obj, ('already_exists',str(p))
    else:
        with p.open('x') as f:
            json.dump(obj,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
    assert load(p)==obj

r=load(B/'financial-validation.json'); c0=load(B/'contract-before.json'); j0=load(B/'job-before.json')
j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==c0['cron_job_id'])
assert j['enabled'] and j['fire_claim']['by']==j0['fire_claim']['by'] and j['last_dispatch']['scheduled_at']==r['scheduled_at']
assert native_contract_hash(j)==native_contract_hash(j0) and j['next_run_at']==r['next_run_at']
assert r['status']=='partial_validated_h_pending' and not r['business_refresh_complete'] and not r['authentication_gate_confirmed']
assert r['lease_free'] and r['other_sheet_data_unchanged'] and r['h_prior_cells_exact'] and r['payments_executed']==r['meta_writes']==r['billing_changes']==0
assert set(r['h_pending_ids'])==set(c0['pay_now_account_ids'])-set(r['fresh_h_ids']) and r['h_pending_ids'] and not r['pending_ui']
ck='meta-manual-payments-digital-trust'
slot=datetime.fromisoformat(r['scheduled_at']); slot_key=slot.strftime('%Y%m%dT%H%M')
key=f"native:zeus:{j['id']}:{slot_key}"
source={'kind':'native','profile':'zeus','job_id':j['id'],'thread_id':c0['thread_id'],'scheduled_at':r['scheduled_at'],'resource':'pc1','contract_hash':native_contract_hash(j),'checkpoint':r['evidence'],'completed_layers':['funding','invoices','API metrics final','D events reconciliation','H verified subset','frozen tabs readback'],'pending_d_account_ids':[],'pending_h_account_ids':r['h_pending_ids'],'preserve_h_account_ids':r['fresh_h_ids'],'owner_authority_message_id':c0['recurring_scope']['authority_message_id'],'next_stage':'Revalidar a superfície exata da Meta no mesmo Chrome Rodolfo/PC1 e recuperar somente H faltante com prova AX/pixels e horas próprias. Não repetir o clique Enter que falhou, reautenticar por suposição, reemitir o resumo parcial, ou reexecutar funding/invoices/API já publicados sem nova necessidade comprovada. Conservar o checkpoint e comparar live antes do delta. Não usar prompt/validador de outro slot.'}
q=Queue(); now=time.time()
beat_row=q.db.execute("SELECT value FROM service WHERE key='heartbeat'").fetchone(); beat=json.loads(beat_row[0]); assert 0<=now-beat['at']<720
streak=q.db.execute("SELECT value FROM service WHERE key='worker_failure_streak'").fetchone(); assert not streak or int(json.loads(streak[0]))<5
cron=subprocess.run(['crontab','-l'],capture_output=True,text=True,check=True).stdout
assert len([x for x in cron.splitlines() if re.match(r'^2-57/5 \* \* \* \* .*?/scripts/alerts-infra-failed-alert-resolver\.py\b',x)])==1
mock_row={'source':json.dumps(source),'observation':'H parcial; a Meta exibiu erro técnico; sem gate de autenticação.','key':'fixture_'+slot_key}
prompt=build_prompt(mock_row,'resume_safe'); assert r['evidence'] in prompt and source['contract_hash'] in prompt and all(a in prompt for a in r['h_pending_ids'])
save(B/'continuity-intent.json',{'source_key':key,'source':source,'first_validated_at':r['verified_at'],'native_claim':j['fire_claim']['by']})
existing=[x for x in q.open() if x['source_key']==key]; assert not existing, 'reconcile_existing_exact_queue_without_replay'
row=q.enqueue(key,source,'pc1_accounts_surface_retry',now=now); assert row['state']=='queued' and not row['owner'] and json.loads(row['source'])==source
q.defer(row['key'],'retry_scheduled','pc1_accounts_surface_retry',now=now,delay=600,observation='Pendente: erro técnico confirmado na lista Accounts da Meta e navegação não confirmada na aba própria. Consultar o checkpoint antes de retomar somente H faltante; não há desafio de login comprovado.')
row=q.get(row['key']); assert row['state']=='retry_scheduled' and not row['owner'] and row['due']==now+600 and json.loads(row['source'])==source
retry_at=datetime.fromtimestamp(row['due'],slot.tzinfo)
next_consumer=retry_at.replace(second=0,microsecond=0)
while next_consumer<retry_at or next_consumer.minute%5!=2: next_consumer+=timedelta(minutes=1)
assert next_consumer<datetime.fromisoformat(j['next_run_at'])
qr={'state':row['state'],'key':row['key'],'source_key':key,'retry_not_before':retry_at.isoformat(),'first_eligible_consumer_tick':next_consumer.isoformat(),'verified_dispatcher_heartbeat_at':datetime.fromtimestamp(beat['at'],slot.tzinfo).isoformat(),'resume_prompt_scope_checked':True,'h_pending_count':len(r['h_pending_ids']),'end_to_end_recovery_proven':False}
save(B/'continuity-readback.json',qr)
with (H/'writer.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    p=H/'digital-trust-workbook-contract.json'; c=load(p)
    assert all(c[k]==c0[k] for k in ('account_ids','archived_account_ids','pay_now_account_ids','recurring_scope','balance_views','sheet_id','spreadsheet_id','payments_authorized','period_policy'))
    save(B/'contract-pre-closure.json',c)
    c['previous_refresh_qualification']=c.get('latest_refresh_qualification')
    c['latest_refresh_qualification']=r|{'continuity':qr}; c['next_run_at']=r['next_run_at']
    t=p.with_suffix('.'+slot_key+'.next'); save(t,c); t.chmod(p.stat().st_mode&0o777); t.replace(p); assert load(p)==c
subprocess.run([sys.executable,str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',ck,'--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente: Digital Trust, mesmo workbook e job','--state',f"Rodada {r['scheduled_at']} parcial validada: {r['accounts']} contas com métricas e invoices atualizadas, {r['fresh_h_count']} H novo, {len(r['h_pending_ids'])} H históricos preservados. Chrome PC1/Accounts: erro técnico e navegação sem confirmação, sem gate de autenticação. Nenhuma pendência de evento D. Abas congeladas intactas; nenhum pagamento ou mudança de billing.",'--next-step',f"Consumidor de continuidade existente: retomar somente H faltante após {retry_at.isoformat()}, sob lease, provas da mesma aba e readback. Não repetir camadas publicadas. Próximo tick nativo inalterado {r['next_run_at']}.",'--source',r['evidence']],check=True,capture_output=True,text=True)
assert next(x for x in load(DATA/'agent-checkpoints.json')['checkpoints'] if x.get('id')==ck)['source']==r['evidence']
e={'at':datetime.now().astimezone().isoformat(),'agent':'zeus','event':'meta_manual_payments_scheduled_refresh_partial_verified','source_thread_id':c['thread_id'],'job_id':j['id'],'slot':r['scheduled_at'],'evidence':r['evidence'],'continuity_key':row['key'],'accounts':r['accounts'],'fresh_h_count':r['fresh_h_count'],'h_pending_count':len(r['h_pending_ids']),'archives_preserved':r['other_sheet_data_unchanged'],'payments_executed':0,'billing_changes':0,'cron_changed':False,'delivery':'native_cron_final_only'}
with (ROOT/'logs/events-audit.jsonl').open('a+') as f:
    fcntl.flock(f,fcntl.LOCK_EX); f.write(json.dumps(e,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno()); f.seek(0); assert any(e==json.loads(l) for l in f if l.strip() and 'meta_manual_payments_scheduled_refresh_partial_verified' in l)
save(B/'closure-state-readback.json',{'status':'partial_verified_continuity_pending','checkpoint':ck,'contract_verified':True,'audit_verified':True,'continuity':qr,'delivery':'native_cron_final_only'})
print(json.dumps({'status':'partial_verified_continuity_pending','first_eligible_consumer_tick':qr['first_eligible_consumer_tick'],'h_pending_count':qr['h_pending_count'],'contract_checkpoint_audit_verified':True},ensure_ascii=False))
