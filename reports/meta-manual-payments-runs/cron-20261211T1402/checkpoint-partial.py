import fcntl,json,os,subprocess,sys,time
from datetime import datetime
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent; ROOT=Path('/root/mgs-agent'); sys.path.insert(0,str(ROOT/'scripts'))
from mgs_automation_continuity import Queue,native_contract_hash
from mgs_alert_transport import request,collection_url

def load(p):return json.loads(Path(p).read_text())
def save(p,d):
    with p.open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2)

def job_now():return next(row for row in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if row['id']==j0['id'])

j0=load(B/'job-before.json'); j=job_now(); r=load(B/'partial-validation.json'); c=load(B/'contract-before.json'); evidence=str(B/'partial-validation.json')
assert r['status']=='blocked_native_scheduler_paused_partial_readback_verified' and j['state']=='paused' and not j['enabled'] and not j['fire_claim'] and j['last_dispatch']==j0['last_dispatch']
assert native_contract_hash(j0)==native_contract_hash(j)==r['native_contract_hash']
assert c['thread_id']==j['origin']['thread_id']=='1563926766286803004'
mid='1581025401231122463'; msg=request('GET',collection_url(c['thread_id'])+'/'+mid)
assert msg['id']==mid and msg['channel_id']==c['thread_id']
slot=datetime.fromisoformat(r['scheduled_at']); key='native:zeus:'+j['id']+':'+slot.strftime('%Y%m%dT%H%M')
q=Queue(); source={'kind':'native','profile':'zeus','job_id':j['id'],'thread_id':c['thread_id'],'contract_hash':r['native_contract_hash'],'scheduled_at':r['scheduled_at'],'resource':'pc1','responsible_agent':'zeus','checkpoint':evidence,'scheduler_failure_notice_id':mid}
with Path('/var/lock/alerts_infra_failed_alert_resolver.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert job_now()==j
    matches=[x for x in q.open() if x['source_key']==key]; assert len(matches)<=1
    if not matches:
        x=q.enqueue(key,source,'native_gateway_disconnected_with_partial_writes')
        q.defer(x['key'],'needs_diagnosis','native_admission_paused_no_replay',delay=900,observation=r['next_step'])
    else:
        x=matches[0]; assert json.loads(x['source'])==source and x['state']=='needs_diagnosis' and not x['owner']
    x=q.get(x['key']); assert x['state']=='needs_diagnosis' and not x['owner'] and json.loads(x['source'])==source
    heartbeat=json.loads(q.db.execute("select value from service where key='heartbeat'").fetchone()[0]); assert 0<=time.time()-heartbeat['at']<900
ck='meta-manual-payments-digital-trust'
state=f"Rodada {r['scheduled_at']} parcial e reconciliada: {r['accounts']} contas, I {r['fresh_i_count']}/{r['accounts']}; {len(r['confirmed_h_not_published'])} provas H prontas sem publicação e {len(r['h_missing_collection'])} leituras H faltantes. Desconexão do gateway levou à pausa protetiva e perda do claim. Notificação automática de falha verificada; não é entrega financeira."
cmd=[sys.executable,str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',ck,'--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente Digital Trust, mesmo workbook e job','--state',state,'--next-step',r['next_step'],'--source',evidence]
subprocess.run(cmd,check=True,capture_output=True,text=True)
cp=next(row for row in load(ROOT/'data/agent-checkpoints.json')['checkpoints'] if row.get('id')==ck); assert cp['source']==evidence and cp['next_step']==r['next_step']
entry={'at':datetime.now().astimezone().isoformat(),'event':'meta_manual_payments_native_pause_partial_readback','agent':'zeus','job_id':j['id'],'thread_id':c['thread_id'],'scheduled_at':r['scheduled_at'],'evidence':evidence,'queue_key':x['key'],'queue_state':x['state'],'native_failure_notice_id':mid,'automatic_retry_available':False,'business_refresh_complete':False}
audit=ROOT/'logs/events-audit.jsonl'
with audit.open('a+') as f:
    fcntl.flock(f,fcntl.LOCK_EX); f.seek(0); seen=any(e.get('event')==entry['event'] and e.get('evidence')==evidence for line in f if line.strip() and isinstance((e:=json.loads(line)),dict));
    if not seen:
        f.write(json.dumps(entry,ensure_ascii=False)+'\n'); f.flush(); os.fsync(f.fileno()); f.seek(0); assert any(line.strip() and json.loads(line)==entry for line in f)
receipt={'queue_persisted':True,'queue_state':x['state'],'queue_consumer_fresh':True,'automatic_retry_available':False,'checkpoint_readback':True,'audit_readback':True,'native_crash_notice_get_verified':True,'job_still_paused':job_now()['state']=='paused','operational_delivery':'native_final_only','production_runtime_changed_by_reconciliation':False}
assert receipt['job_still_paused']; save(B/'partial-checkpoint-readback.json',receipt); assert load(B/'partial-checkpoint-readback.json')==receipt
print(json.dumps(receipt))
