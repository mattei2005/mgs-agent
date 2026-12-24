import hashlib, json, os, subprocess, sys, time
from datetime import datetime
from pathlib import Path

os.umask(0o077)
b = Path(__file__).resolve().parent
root = Path('/root/mgs-agent')
sys.path.insert(0,str(root/'scripts'))
from mgs_automation_continuity import Queue, native_contract_hash


def load(p):
    return json.loads(Path(p).read_text())


def save(p, v):
    path=b/p
    with path.open('x') as f:
        json.dump(v,f,ensure_ascii=False,indent=2)
        f.flush(); os.fsync(f.fileno())
    assert load(path)==v


def live(j0):
    j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==j0['id'])
    assert j['enabled'] and native_contract_hash(j)==native_contract_hash(j0)
    assert j['fire_claim']['by']==j0['fire_claim']['by'] and j['last_dispatch']==j0['last_dispatch']
    return j


j0=load(b/'job-before.json'); j=live(j0)
c0=load(b/'contract-before.json'); c=load(root/'data/meta-manual-payments/digital-trust-workbook-contract.json')
assert all(c[k]==c0[k] for k in ('account_ids','archived_account_ids','pay_now_account_ids','sheet_id','recurring_scope','balance_views','month_since','month_until','payments_authorized'))
assert c['thread_id']==j['origin']['thread_id'] and j['origin']['user_id']=='344196393512075265'
slot=j['last_dispatch']['scheduled_at']; source_key='native:zeus:'+j['id']+':'+datetime.fromisoformat(slot).strftime('%Y%m%dT%H%M')
assert source_key.endswith(b.name.removeprefix('cron-'))
reads=load(b/'blocked-preservation.json'); s=load(b/'validate_workbook_readonly.log')
assert reads['scheduled_at']==slot and s['status']=='snapshot_readback_pass' and s['accounts']==len(c['account_ids'])
logs=[b/'regroup_funding.log',b/'regroup_funding-retry.log']
if (b/'regroup_funding-cooldown.log').is_file(): logs.append(b/'regroup_funding-cooldown.log')
assert all(load(p)=={'status':'blocked','reason':'meta_read_failed_code_4'} for p in logs)
diagnostics=sorted((load(p) for p in b.glob('graph-admission-regroup_funding.py-*.json')),key=lambda d:d['checked_at'])
assert len(diagnostics)==len(logs)-1 and all(d['endpoint']=='me' and d['code']==4 for d in diagnostics)
assert not any((b/p).exists() for p in ('invoices','refresh_workbook.log','refresh_workbook-retry.log','publish_pay_now.log','publish_pay_now-retry.log'))
latest=diagnostics[-1]; now=time.time()
lease=json.loads(subprocess.check_output([sys.executable,str(root/'scripts/mgs-pc1-computer-use-lock.py'),'status'],text=True)); assert lease['ok']
assert any(l.split()[:5]==['2-57/5','*','*','*','*'] and 'alerts-infra-failed-alert-resolver.py' in l for l in subprocess.check_output(['crontab','-l'],text=True).splitlines() if not l.lstrip().startswith('#'))
q=Queue()
service={k:json.loads(v) for k,v in q.db.execute("SELECT key,value FROM service WHERE key IN ('enabled','heartbeat','worker_failure_streak')")}
assert service['enabled'] is True and 0 <= now-service['heartbeat']['at'] < 900 and service.get('worker_failure_streak',0)<5
cooldown=max(900,max((d.get('retry_after_seconds') or 0) for d in diagnostics))
due=max(now+300,datetime.fromisoformat(latest['checked_at']).timestamp()+cooldown)
receipt_path=b/'rate-limit-financial-validation.json'
next_stage=('Retomar a mesma ocorrência após cooldown pelo supervisor existente, sem outro cron nem troca de credencial. '
 'Confirmar claim original encerrado, contrato original intacto, nenhum escritor anterior e a aba live contra a baseline; se houver rodada mais nova, não sobrescrever nem atribuir seus horários a este slot. '
 'O GET Meta /me falhou antes do funding e de toda escrita Sheets. Fazer uma única verificação de admissão GET /me pela identidade original após cooldown, preservando código, Retry-After e X-App-Usage sanitizados; se ainda limitado, preservar a etapa e aplicar backoff maior, sem lotes Graph. '
 'Após admissão, executar as etapas faltantes do mesmo contrato em sequência, com recibos e readback, só IDs ativos. Antes de H/D exigir a lease e a janela do mesmo Chrome. Não reclassificar isso como autenticação sem desafio visual. D atual ainda não foi coletado: derivar pendências do pending_ui da coleta nova, não do slot anterior. '
 'Não usar scripts de recovery de 23/12 fixados em outros slots. Sem pagamento, billing, credencial, views, nova agenda, replay cego ou aviso duplicado da primeira falha.')
source={'kind':'native','profile':'zeus','job_id':j['id'],'contract_hash':native_contract_hash(j),'origin_thread_id':c['thread_id'],'scheduled_at':slot,
 'responsible_agent':'zeus','checkpoint':str(receipt_path),'stage':'funding_meta_admission','completed_layers':['google_preflight','pc1_surface_readonly','workbook_preservation_readback'],
 'business_writes_confirmed':0,'next_stage':next_stage,'delivery_policy':'original scheduled final only for current blockage; recovery requires canonical receipt and no duplicate'}
observation='Pendente: limite de chamadas da aplicação Meta no GET /me (HTTP 403, Graph código 4 transitório); último x-app-usage: '+str(latest['usage'].get('x-app-usage',{}).get('call_count'))+'. '+next_stage
receipt={'status':'deferred_meta_application_rate_limit','business_refresh_complete':False,'execution_mode':'scheduled','scheduled_at':slot,
 'fire_claim_by':j['fire_claim']['by'],'contract_hash':source['contract_hash'],'blocked_before_funding_and_sheet_writes':True,'verified_at':datetime.now().astimezone().isoformat(),
 'admission_diagnostics':diagnostics,'attempts':len(logs),'preservation':reads,'structural_snapshot_only':s['status'],'fresh_metrics_count':0,'fresh_h_count':0,
 'pending_h_account_ids':c0['pay_now_account_ids'],'pending_ui':None,'note_d':'pending_ui not collected; historical D preserved',
 'pc1_existing_surface_visible_without_auth_challenge':True,'pc1_lease_held_by_this_run':False,'payments_executed':0,'billing_changes':0,'meta_writes':0,'sheets_writes':0,'cron_changes':0,'delivery':'native_cron_final_only'}
key=hashlib.sha256((source_key+':'+str(now)).encode()).hexdigest()[:24]
receipt.update(continuity_key=key,retry_not_before=datetime.fromtimestamp(due).astimezone().isoformat())
q.db.execute('BEGIN IMMEDIATE')
try:
    assert not q.db.execute('SELECT 1 FROM requests WHERE source_key=?',(source_key,)).fetchone()
    live(j0)
    q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation) VALUES(?,?,?,?,?,?,?,?,?)',(key,source_key,json.dumps(source,ensure_ascii=False,sort_keys=True),'retry_scheduled','meta_application_rate_limit',now,now,due,observation))
    q._event(key,'enqueued',{'source_key':source_key,'cause':'meta_application_rate_limit'},now)
    q._event(key,'deferred',{'state':'retry_scheduled','cause':'meta_application_rate_limit','due':due},now)
    save(receipt_path.name,receipt)
    q.db.execute('COMMIT')
except BaseException:
    q.db.execute('ROLLBACK');raise
row=q.get(key)
assert row['state']=='retry_scheduled' and row['owner'] is None and row['due']==due and json.loads(row['source'])==source
assert [x[0] for x in q.db.execute('SELECT kind FROM events WHERE request_key=? ORDER BY id',(key,))]==['enqueued','deferred']
save('continuity-readback.json',{'key':key,'source_key':source_key,'state':row['state'],'due':due,'consumer_heartbeat':service['heartbeat'],'consumer_cadence_verified':True,'checkpoint':str(receipt_path)})
q.close()
ck='meta-manual-payments-digital-trust-20261224T0802'
subprocess.run([sys.executable,str(root/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',ck,'--agent','zeus','--thread-id',c['thread_id'],
 '--objective','Atualização financeira recorrente Digital Trust — ocorrência 24/12 às 08h02 ET','--state','Parada antes do funding por limite de chamadas da aplicação Meta; planilha preservada e retomada em fila.',
 '--next-step',next_stage,'--source',str(receipt_path)],check=True,capture_output=True,text=True)
assert next(x for x in load(root/'data/agent-checkpoints.json')['checkpoints'] if x.get('id')==ck)['source']==str(receipt_path)
import fcntl
record={'at':datetime.now().astimezone().isoformat(),'event':'meta_manual_payments_scheduled_refresh_rate_limit_deferred','agent':'zeus','job_id':j['id'],'source_thread_id':c['thread_id'],
 'scheduled_at':slot,'receipt':str(receipt_path),'continuity_key':key,'other_sheets_exact':reads['other_sheets_exact'],'fresh_metrics':0,'fresh_h':0,'payments':0,'billing_changes':0,'meta_writes':0,'sheets_writes':0,'cron_changes':0}
with (root/'logs/events-audit.jsonl').open('a+') as f:
    fcntl.flock(f,fcntl.LOCK_EX);f.seek(0,os.SEEK_END); pos=f.tell(); f.write(json.dumps(record,ensure_ascii=False)+'\n'); f.flush();os.fsync(f.fileno());f.seek(pos);assert json.loads(f.readline())==record
print(json.dumps({'status':row['state'],'key':key,'readback':True,'retry_not_before':receipt['retry_not_before'],'consumer_cadence_verified':True,'latest_usage':latest['usage'],'sheets_unchanged':reads['active_exact'] and reads['other_sheets_exact']},ensure_ascii=False))
