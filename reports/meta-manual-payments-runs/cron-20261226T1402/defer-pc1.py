import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

os.umask(0o077)
base = Path('/root/mgs-agent')
rdir = Path(__file__).resolve().parent
sys.path.insert(0, str(base / 'scripts'))
from mgs_automation_continuity import Queue, native_contract_hash
from mgs_automation_supervisor import build_prompt, original_active


def load(path):
    return json.loads(path.read_text())


def persist(path, payload):
    with path.open('x') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


fin = load(rdir / 'financial-validation-partial.json')
net = load(rdir / 'pc1-transport-retry.json')
contract = load(rdir / 'contract-before.json')
job = next(j for j in load(Path('/root/.hermes/profiles/zeus/cron/jobs.json'))['jobs'] if j['id'] == contract['cron_job_id'])
slot = '2026-12-26T14:02:00-05:00'
source_key = 'native:zeus:2ee720363d7d:20261226T1402'
assert fin['source_key'] == source_key and fin['scheduled_at'] == slot
assert job['last_dispatch']['scheduled_at'] == slot and job['fire_claim']['by'] == fin['claim_owner']
assert job['enabled'] and job['origin']['user_id'] == '344196393512075265'
assert native_contract_hash(job) == fin['contract_hash']
assert fin['status'] == 'validated_partial_pc1_unavailable' and fin['other_sheet_data_unchanged']
assert net['backend_running'] and net['local_online'] and net['peer_online'] is False and net['response_timeout'] and net['ping_timed_out'] and not net['ssh_discovery_ok']
assert set(fin['pending_H_account_ids']) == set(contract['pay_now_account_ids'])
assert all(p['account_id'] in contract['account_ids'] for p in fin['pending_ui'])
assert fin['payments_executed'] == fin['billing_changes'] == fin['cron_changes'] == 0
checkpoint = rdir / 'checkpoint-partial.json'
q = Queue()
now = time.time()
heartbeat_row = q.db.execute('SELECT value FROM service WHERE key=?', ('heartbeat',)).fetchone()
heartbeat = json.loads(heartbeat_row[0]); assert 0 <= now - heartbeat['at'] < 1200
failure_row = q.db.execute('SELECT value FROM service WHERE key=?', ('worker_failure_streak',)).fetchone()
assert not failure_row or int(json.loads(failure_row[0])) < 5
source = dict(kind='native', profile='zeus', job_id=job['id'], origin_thread_id=contract['thread_id'], thread_id=contract['thread_id'], contract_hash=fin['contract_hash'], scheduled_at=slot, time_sensitive=False, resource='pc1', stage='pc1_outstanding_balance_and_card_events', authority_message_id=contract['account_scope_authority_message'], checkpoint=str(checkpoint))
assert original_active(source), 'native claim is not recognized by the supervisor'
key = hashlib.sha256((source_key + ':' + str(now)).encode()).hexdigest()[:24]
delay = 600 + int(key[:4], 16) % 31
due = now + delay
as_time = lambda t: datetime.fromtimestamp(t).astimezone().isoformat()
persist(checkpoint, dict(objective='Atualização financeira Digital Trust 26/12 às 14h02 ET', state='waiting_resource_pc1_transport', source_key=source_key, scheduled_at=slot, thread_id=contract['thread_id'], executor='zeus', evidence=str(rdir/'financial-validation-partial.json'), transport_evidence=str(rdir/'pc1-transport-retry.json'), at=as_time(now), retry_not_before=as_time(due), pending_h_ids=fin['pending_H_account_ids'], pending_d_events=fin['pending_ui'], published_layers=['funding', 'invoices', 'C/G/I/J'], next_stage='Revalidar PC1 no mesmo Chrome e os donos/ordem da fila, reconcilie o recibo atual contra as lacunas de outras rodadas sem reaplicar camadas aceitas; continuar somente H/D faltantes, API final, leitura da planilha e entrega da própria ocorrência. Nunca reaplicar evidência anterior a uma já publicada mais nova.', original_surface_auth_status='not_observed_pc1_peer_offline', delivery='Aviso parcial é da saída nativa; sem POST manual nesta rodada.'))
probe = build_prompt(dict(key=key, source_key=source_key, source=json.dumps(source), observation='PC1 indisponível'), 'resume_safe', base=base)
assert str(checkpoint) in probe and slot in probe and 'modo obrigatório resume_safe' in probe
obs = 'Pendente: PC1 offline no Tailscale e sem resposta em dois testes; nenhum desafio de autenticação foi observado. A API e as invoices foram publicadas e lidas de volta, e as três abas não alvo foram preservadas. Na mesma ocorrência, falta verificar a superfície Chrome aprovada, coletar H/D conforme o checkpoint, reconciliar a API, validar a planilha e a entrega. Respeitar fila, cooldown e prova por ID; não repetir writes aceitos.'
q.db.execute('BEGIN IMMEDIATE')
try:
    assert not q.db.execute('SELECT key FROM requests WHERE source_key=?', (source_key,)).fetchone()
    q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation) VALUES(?,?,?,?,?,?,?,?,?)', (key, source_key, json.dumps(source, sort_keys=True), 'waiting_resource', 'pc1_transport_timeout', now, now, due, obs))
    q._event(key, 'enqueued', {'source_key':source_key,'cause':'pc1_transport_timeout','checkpoint':str(checkpoint)}, now)
    q._event(key, 'deferred', {'state':'waiting_resource','cause':'pc1_transport_timeout','due':due}, now)
    q.db.execute('COMMIT')
except BaseException:
    q.db.execute('ROLLBACK')
    raise
q.close()
q = Queue()
row = q.get(key)
assert row['source_key'] == source_key and json.loads(row['source']) == source and row['due'] == due
assert row['state'] == 'waiting_resource' and row['owner'] is None and row['attempts'] == row['failures'] == 0
assert [x[0] for x in q.db.execute('SELECT kind FROM events WHERE request_key=? ORDER BY id', (key,))] == ['enqueued','deferred']
result = dict(source_key=source_key, queue_key=key, state=row['state'], cause=row['cause'], due=as_time(row['due']), consumer_heartbeat_at=as_time(heartbeat['at']), consumer_native_checkpoint_path_resolved=True, queue_readback_verified=True, checkpoint=str(checkpoint), schedule_modified=False, discord_api_writes=0)
persist(rdir / 'continuity-readback.json', result)
print(json.dumps({k: result[k] for k in ('state','cause','due','consumer_heartbeat_at','queue_readback_verified')}))
