import fcntl, hashlib, json, os, subprocess, sys, time
from datetime import datetime
from pathlib import Path

os.umask(0o077)
b = Path(__file__).resolve().parent
root = Path('/root/mgs-agent')
data = root/'data'
h = data/'meta-manual-payments'
cp = h/'digital-trust-workbook-contract.json'
ip = data/'infra-inventory.json'
sys.path.insert(0, str(root/'scripts'))
from mgs_automation_continuity import Queue, native_contract_hash


def load(p):
    return json.loads(Path(p).read_text())


def save(p, v):
    with p.open('x') as f:
        json.dump(v, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    assert load(p) == v


def atomic(p, v):
    t = p.with_suffix('.20261219T0802.next')
    save(t, v)
    t.chmod(p.stat().st_mode & 0o777)
    t.replace(p)
    assert load(p) == v


r = load(b/'partial-financial-validation.json')
assert r['status'] == 'blocked_meta_passkey' and not r['business_refresh_complete']
assert all(r[k] for k in ('auth_verified_in_ax','auth_verified_in_pixels','lease_free','other_sheet_data_unchanged','all_h_and_d_preserved'))
assert not (r['fresh_h_count'] or r['payments_executed'] or r['billing_changes'] or r['meta_writes'])
j0 = load(b/'job-before.json')
j = next(j for j in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if j['id'] == j0['id'])
assert j['fire_claim']['by'] == j0['fire_claim']['by'] and j['origin']['user_id'] == '344196393512075265'
assert j['last_dispatch']['scheduled_at'] == r['scheduled_at'] and native_contract_hash(j) == native_contract_hash(j0) and j['next_run_at'] == r['next_run_at']
c0 = load(b/'contract-before.json')
thread = c0['thread_id']
assert j['origin']['thread_id'] == thread
source_key = 'native:zeus:'+j['id']+':'+b.name.removeprefix('cron-')
inv_key = 'meta-manual-payments-'+b.name
p_d = [v['account_id'] for v in r['pending_ui']]
p_h = r['pending_h_account_ids']
assert set(p_h) == set(c0['pay_now_account_ids']) and set(p_d) <= set(c0['account_ids'])
now = time.time()
q = Queue()
service = dict(q.db.execute("SELECT key,value FROM service WHERE key IN ('enabled','heartbeat','worker_failure_streak')"))
assert json.loads(service['enabled']) and now-json.loads(service['heartbeat'])['at'] < 900 and json.loads(service['worker_failure_streak']) < 5
cron = subprocess.run(['crontab','-l'], capture_output=True, text=True, check=True).stdout.splitlines()
consumer = [x for x in cron if not x.lstrip().startswith('#') and 'alerts-infra-failed-alert-resolver.py' in x]
assert len(consumer) == 1 and consumer[0].split()[:5] == ['2-57/5','*','*','*','*']
assert not any(x['owner'] and j['id'] in x['source'] for x in q.open())
key = hashlib.sha256((source_key+':'+str(now)).encode()).hexdigest()[:24]
reason = 'facebook_passkey_reauthentication_required'
steps = ('Após autenticação no mesmo Chrome Rodolfo/PC1, provar acesso real e fresco à lista Accounts da BM correta; '
         'a aba antiga carregada neste preflight não impediu o desafio em navegação nova. Não declarar AUTH_READY por página já aberta sem evidência de acesso fresco. '
         'A frase pública do cron é exclusiva da entrega nativa. Para o supervisor, enquanto faltar prova, usar uma primeira frase literal reconhecida pelo classificador: Bloqueado: autenticação humana exigida pela Meta no Chrome do PC1. Não trocar isso por bloqueio decisório genérico nem reenviar o aviso. '
         'Reconciliar receipts e retomar somente H e D ativos faltantes, depois API final e readback. '
         'Não reaplicar fases confirmadas, não usar histórico como fresco e não certificar outro slot.')
from mgs_automation_continuity import disposition
assert disposition('Bloqueado: autenticação humana exigida pela Meta no Chrome do PC1.') == 'waiting_human'
source = {'kind':'native','profile':'zeus','job_id':j['id'],'contract_hash':native_contract_hash(j),'origin_thread_id':thread,'resource':'pc1','scheduled_at':r['scheduled_at'],'checkpoint':r['evidence'],'completed_layers':['funding','invoices','api_metrics','frozen_tabs_readback'],'pending_h_account_ids':p_h,'pending_d_account_ids':p_d,'responsible_agent':'zeus','next_stage':steps,'admin_audit_receipt':str(b/'report-infra-readback.json'),'delivery_policy':'first human-gate notice via original native cron final only; use job.origin to resolve source, do not duplicate notice'}
obs = 'Bloqueado: autenticação humana Meta/passkey comprovada no Chrome Rodolfo PC1 em AX e pixels no alvo desta ocorrência. '+steps
q.db.execute('BEGIN IMMEDIATE')
try:
    assert q.db.execute('SELECT 1 FROM requests WHERE source_key=?',(source_key,)).fetchone() is None
    assert not q.db.execute("SELECT 1 FROM requests WHERE owner IS NOT NULL AND (source_key LIKE ? OR source LIKE ?)",('%'+j['id']+'%','%'+thread+'%')).fetchone(), 'owner_appeared'
    current = next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==j['id'])
    assert current['fire_claim']['by']==j['fire_claim']['by'] and current['last_dispatch']==j['last_dispatch'] and native_contract_hash(current)==native_contract_hash(j)
    q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation) VALUES(?,?,?,?,?,?,?,?,?)',(key,source_key,json.dumps(source,ensure_ascii=False,sort_keys=True),'waiting_human',reason,now,now,now+300,obs))
    q._event(key,'enqueued',{'source_key':source_key,'cause':reason},now)
    q._event(key,'deferred',{'state':'waiting_human','cause':reason,'due':now+300},now)
    q.db.execute('COMMIT')
except BaseException:
    q.db.execute('ROLLBACK')
    raise
row = q.get(key)
assert row['state'] == 'waiting_human' and row['due'] > now and not row['owner'] and not row['delivery_id'] and json.loads(row['source']) == source
save(b/'continuity-readback.json',{'key':key,'source_key':source_key,'status':row['state'],'cause':reason,'due':row['due'],'evidence':r['evidence'],'resolver_cadence_verified':True,'heartbeat':json.loads(service['heartbeat']),'probe_only_until_auth_ready':True,'original_cron_claim':j['fire_claim']['by']})
q.close()

with (h/'writer.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    c = load(cp)
    assert all(c[k] == c0[k] for k in ('account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views','business_id','spreadsheet_id','sheet_id','period_policy','payments_authorized','pending_new_account_fields'))
    save(b/'contract-pre-closure.json', c)
    c['previous_refresh_qualification'] = c.get('latest_refresh_qualification')
    c['latest_refresh_qualification'] = {**r,'continuity_key':key}
    c['general_refresh_blocker'] = {'status':'waiting_human','reason':reason,'evidence':r['auth_evidence'],'pending_h_account_ids':p_h,'pending_d_account_ids':p_d,'same_job_id':j['id'],'continuity_key':key,'completed_layers':source['completed_layers'],'next_step':steps}
    c['pending_card_history'] = {'status':'blocked_meta_passkey','account_ids':p_d,'pending_ui':r['pending_ui'],'evidence':r['evidence'],'prior_evidence':c.get('pending_card_history',{}).get('evidence')}
    c['next_run_at'] = r['next_run_at']
    atomic(cp,c)
with (data/'.meta-manual-inventory.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX)
    inventory = load(ip)
    save(b/'inventory-before-closure.json', inventory)
    assert not any(isinstance(x,dict) and x.get('id') == inv_key for x in inventory['runtime_artifacts'])
    inventory['runtime_artifacts'].append({'id':inv_key,'agent':'zeus','type':'scheduled_financial_refresh','status':r['status'],'scheduled_at':r['scheduled_at'],'updated_at':r['verified_at'],'evidence':r['evidence'],'continuity_key':key,'verification':{'fresh_metrics':r['fresh_metrics_count'],'fresh_h':0,'pending_h':len(p_h),'pending_d':len(p_d),'other_sheet_data_unchanged':True,'lease_free':True,'payments':0,'billing_changes':0},'report_infra_status':r['report_infra_status']})
    atomic(ip,inventory)
ck = 'meta-manual-payments-digital-trust'
state = f"Rodada {r['scheduled_at']}: funding, invoices da competência {r['invoice_period']} e métricas API verificadas para {r['accounts']} contas ativas. H/D preservados; {len(p_h)} H e {len(p_d)} eventos D pendentes por passkey Meta comprovada no Chrome Rodolfo do PC1. Todas as abas fora do alvo preservadas. Lease livre; nenhum pagamento ou alteração de billing."
subprocess.run([sys.executable,str(root/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',ck,'--agent','zeus','--thread-id',thread,'--objective','Atualização financeira recorrente Digital Trust, mesmo workbook e job','--state',state,'--next-step',steps,'--source',r['evidence']], check=True,capture_output=True,text=True)
assert next(x for x in load(data/'agent-checkpoints.json')['checkpoints'] if x.get('id')==ck)['source'] == r['evidence']
event = {'at':datetime.now().astimezone().isoformat(),'event':'meta_manual_payments_scheduled_refresh_auth_blocked','agent':'zeus','job_id':j['id'],'source_thread_id':thread,'scheduled_at':r['scheduled_at'],'evidence':r['evidence'],'inventory_id':inv_key,'continuity_key':key,'fresh_metrics':r['fresh_metrics_count'],'fresh_h':0,'pending_h':len(p_h),'pending_d':len(p_d),'other_sheet_data_unchanged':True,'lease_free':True,'payments':0,'billing_changes':0,'meta_writes':0,'cron_changes':0,'report_infra_status':r['report_infra_status']}
with (root/'logs/events-audit.jsonl').open('a+') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    f.write(json.dumps(event,ensure_ascii=False)+'\n')
    f.flush()
    os.fsync(f.fileno())
    f.seek(0)
    last = None
    for line in f:
        if line.strip(): last = line
    assert json.loads(last) == event
save(b/'report-infra-pending.json',{'status':'pending_canonical_embed_readback','destination':'1498132022634483894','helper':str(root/'scripts/send-report-infra-embed.sh'),'evidence':r['evidence'],'reason':state,'no_manual_message_sent':True})
save(b/'closure-state-readback.json',{'status':'partial_contract_inventory_checkpoint_audit_readback_pass','evidence':r['evidence'],'continuity_key':key,'business_refresh_complete':False,'request_remains_open':True,'fresh_metrics':r['fresh_metrics_count'],'fresh_h':0,'pending_h':len(p_h),'pending_d':len(p_d),'other_sheets_exact':True,'report_infra_status':r['report_infra_status'],'cron_changes':0})
print(json.dumps(load(b/'closure-state-readback.json')))
