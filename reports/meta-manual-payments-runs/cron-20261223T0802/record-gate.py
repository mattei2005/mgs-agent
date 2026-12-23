import fcntl
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

os.umask(0o077)
b = Path(__file__).resolve().parent
root = Path('/root/mgs-agent')
data = root / 'data'
state = data / 'meta-manual-payments'
cp = state / 'digital-trust-workbook-contract.json'
sys.path.insert(0, str(root / 'scripts'))
from mgs_automation_continuity import Queue, native_contract_hash


def load(p):
    return json.loads(Path(p).read_text())


def save(p, obj):
    with p.open('x') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    assert load(p) == obj


def live_job(ident):
    return next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id'] == ident)


r = load(b / 'partial-financial-validation.json')
c0 = load(b / 'contract-before.json')
j0 = load(b / 'job-before.json')
j = live_job(j0['id'])
assert j['fire_claim']['by'] == j0['fire_claim']['by'] == r['fire_claim_by']
assert j['last_dispatch']['scheduled_at'] == r['scheduled_at']
assert native_contract_hash(j) == native_contract_hash(j0)
assert j['origin']['user_id'] == '344196393512075265' and j['origin']['thread_id'] == c0['thread_id']
assert r['business_refresh_complete'] is False and r['other_sheet_data_unchanged'] and r['all_h_and_d_preserved']
assert not (r['payments_executed'] or r['billing_changes'] or r['meta_writes'] or r['fresh_h_count'])
assert r['scheduled_at'] == j0['last_dispatch']['scheduled_at'] and r['invoice_period'] == load(state/'september-invoice-ledger.json')['invoice_period']
review = load(b/'visual-gate-review.json')
assert review['loaded_page_challenge'] and review['domain']=='business.facebook.com' and review['path']=='/security/twofactor/reauth/' and not review['native_dialog']
assert review['heading']=="Confirm it's you with your passkey" and not review['accounts_list_visible']
worker = load(b/'h-batch01.log')
assert worker['status']=='blocked' and worker['reason']=='facebook_passkey_reauthentication_required' and worker['completed']==0
hdir=Path(r['h_run_dir']); assert Path(worker['run_dir'])==hdir and Path(worker['screenshot'])==hdir/'blocked.png'
assert re.search(r"If you don.t have a passkey for Facebook|Confirm it.s you with your passkey", (hdir/'blocked.txt').read_text(), re.I)
binding=load(hdir/'pc1-surface.json'); assert binding==load(state/'pc1-browser-surface.json')
surface=load(b/'surface-retry.log'); final=load(b/'post-gate-surface'/'surface.log')
assert (surface['pid'],surface['window_id'])==(binding['pid'],binding['window_id'])==(final['pid'],final['window_id'])
assert surface['profile_rodolfo'] and final['profile_rodolfo'] and not final['native_gate']
assert not surface['accounts'] and not final['accounts'] and review['pre_and_post_active_domain']=='getadblock.com' and review['meta_suite_inactive_before_and_after'] is True
assert sum(w['approved_handle'] for w in final['windows'])==1 and not any(w['native_credential'] or w['save_dialog'] for w in final['windows'])
def tabs(p):
    return [x['label'].split(' - Memory usage')[0] for x in load(p)['elements'] if x.get('role')=='TabItem' and (x.get('bounds') or [0,999])[1]<50]
before=tabs(b/'surface-elements.json'); after=tabs(b/'post-gate-surface'/'surface-elements.json')
assert before and before==after
capture=hdir/'blocked.png'; assert capture.stat().st_size > 0 and capture.stat().st_mtime > datetime.fromisoformat(r['scheduled_at']).timestamp()
lease = json.loads(subprocess.run([sys.executable, str(root / 'scripts/mgs-pc1-computer-use-lock.py'), 'status'], capture_output=True, text=True, check=True).stdout)
assert lease['ok'] and not lease['locked'] and datetime.fromisoformat(r['next_run_at']) > datetime.now().astimezone()
visual={'loaded_page_challenge':True,'domain_and_path':review['domain']+review['path'],'method':'Facebook passkey','ax_profile_rodolfo':True,'screenshot':str(capture),'ax_text':str(hdir/'blocked.txt'),'local_capture_time':datetime.fromtimestamp(capture.stat().st_mtime).astimezone().isoformat(),'browser_tabs_preserved':True,'browser_tabs_count':len(before),'lease_free_at_readback':True,'existing_accounts_page_visible_after_own_tab_cleanup':False,'fresh_accounts_route_required_reauth':True}
save(b/'auth-visual.json', visual)

h = list(r['pending_h_account_ids'])
d = [x['account_id'] for x in r['pending_ui']]
assert set(h) == set(c0['pay_now_account_ids']) and set(d) <= set(c0['account_ids'])
source_key = 'native:zeus:' + j['id'] + ':' + b.name.removeprefix('cron-')
reason = 'facebook_passkey_reauthentication_required'
steps = ('Após autenticação no mesmo Chrome de Rodolfo no PC1, confirmar acesso fresco à lista Accounts da BM do contrato, '
         'em probe_only sem escrever/navegar; a aba própria com desafio foi fechada, a aba original de novidades do AdBlock continuou ativa e a aba Meta ficou inativa, portanto essa superfície não prova liberação nem um desafio atual no probe. Exigir leitura fresca do alvo, após autenticação confirmada, antes de AUTH_READY. Retomar somente os H pendentes e os eventos D ainda abertos segundo o checkpoint e a reconciliação atual, '
         'reconciliar evidências já publicadas por ID e fazer API final/readback. Não reaplicar funding, invoices ou a publicação inicial; '
         'não reabrir contas arquivadas, não certificar outro slot e não duplicar o aviso do cron. '
         'Para o consumidor em probe_only: se o desafio persistir, começar o retorno interno com a frase exata Bloqueado: autenticação humana exigida pela Meta no Chrome do PC1. Se o probe for inconclusivo, retornar internamente Pendente: probe inconclusivo, manter o gate de autenticação humana anterior, sem alegar desafio novo. Não repetir navegação, não alterar abas preexistentes e não repostar aviso do cron original.')
observation = 'Bloqueado: autenticação humana exigida pela Meta no Chrome do PC1. ' + steps
completed = ['funding', 'invoices', 'api_metrics', 'frozen_tabs_readback']
receipt_path = b / 'gate-financial-validation.json'
source = {'kind': 'native', 'profile': 'zeus', 'job_id': j['id'], 'contract_hash': native_contract_hash(j), 'origin_thread_id': c0['thread_id'], 'resource': 'pc1', 'scheduled_at': r['scheduled_at'], 'checkpoint': str(receipt_path), 'completed_layers': completed, 'pending_h_account_ids': h, 'pending_d_account_ids': d, 'responsible_agent': 'zeus', 'next_stage': steps, 'delivery_policy': 'first human gate notice by the original native cron final only; do not repost'}
now = time.time()
q = Queue()
sv = {k: json.loads(v) for k, v in q.db.execute("SELECT key,value FROM service WHERE key IN ('enabled','heartbeat','worker_failure_streak')")}
assert sv['enabled'] and now - sv['heartbeat']['at'] < 900 and sv['worker_failure_streak'] < 5
cron = subprocess.run(['crontab', '-l'], capture_output=True, text=True, check=True).stdout.splitlines()
consumers = [x for x in cron if not x.lstrip().startswith('#') and 'alerts-infra-failed-alert-resolver.py' in x]
assert len(consumers) == 1 and consumers[0].split()[:5] == ['2-57/5', '*', '*', '*', '*']
r.update(status='blocked_meta_passkey', evidence=str(receipt_path), auth_evidence=visual['screenshot'], auth_verified_in_pixels=True, auth_verified_in_ax=True, lease_free=True)
save(receipt_path, r)
q.db.execute('BEGIN IMMEDIATE')
try:
    previous = q.db.execute('SELECT * FROM requests WHERE source_key=?', (source_key,)).fetchall()
    assert not previous, 'exact occurrence already registered; reconcile without overwriting'
    current = live_job(j['id'])
    assert current['fire_claim']['by'] == j['fire_claim']['by'] and current['last_dispatch'] == j['last_dispatch'] and native_contract_hash(current) == native_contract_hash(j)
    import hashlib
    key = hashlib.sha256((source_key + ':' + str(now)).encode()).hexdigest()[:24]
    q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation) VALUES(?,?,?,?,?,?,?,?,?)', (key, source_key, json.dumps(source, ensure_ascii=False, sort_keys=True), 'waiting_human', reason, now, now, now + 300, observation))
    q._event(key, 'enqueued', {'source_key': source_key, 'cause': reason}, now)
    q._event(key, 'deferred', {'state': 'waiting_human', 'cause': reason, 'due': now+300}, now)
    q.db.execute('COMMIT')
except BaseException:
    q.db.execute('ROLLBACK')
    raise
row = q.get(key)
assert row['state'] == 'waiting_human' and not row['owner'] and row['due'] > now and json.loads(row['source']) == source and row['failures'] == 0
save(b / 'continuity-readback.json', {'key': key, 'source_key': source_key, 'state': row['state'], 'due': row['due'], 'checkpoint': source['checkpoint'], 'consumer_heartbeat': sv['heartbeat'], 'consumer_cadence_verified': True, 'probe_only_until_auth_ready': True})
q.close()

with (state / 'writer.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    c = load(cp)
    assert all(c[k] == c0[k] for k in ('account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views', 'business_id', 'spreadsheet_id', 'sheet_id', 'period_policy', 'payments_authorized', 'pending_new_account_fields'))
    assert c['invoice_current_period'] == r['invoice_period']
    save(b / 'contract-pre-closure.json', c)
    c['previous_refresh_qualification'] = c.get('latest_refresh_qualification')
    c['latest_refresh_qualification'] = {**r, 'continuity_key': key}
    c['general_refresh_blocker'] = {'status': 'waiting_human', 'reason': reason, 'evidence': visual['screenshot'], 'pending_h_account_ids': h, 'pending_d_account_ids': d, 'same_job_id': j['id'], 'continuity_key': key, 'completed_layers': completed, 'next_step': steps}
    c['pending_card_history'] = {'status': 'blocked_meta_passkey' if d else 'no_current_events_pending_history_gaps_preserved', 'account_ids': d, 'pending_ui': r['pending_ui'], 'historical_blank_count': len(r['historical_blank_d']), 'history_gaps_are_not_zero': True, 'evidence': str(receipt_path), 'prior_evidence': c.get('pending_card_history', {}).get('evidence')}
    c['next_run_at'] = r['next_run_at']
    tmp = cp.with_suffix('.'+b.name.removeprefix('cron-')+'.next')
    save(tmp, c)
    tmp.chmod(cp.stat().st_mode & 0o777)
    tmp.replace(cp)
    assert load(cp) == c

ck = 'meta-manual-payments-digital-trust'
state_msg = f"Rodada {r['scheduled_at']}: invoices e métricas API validadas para {r['accounts']} contas ativas; {len(h)} saldos H e {len(d)} eventos D pendentes por passkey Meta comprovada em AX e pixels no Chrome de Rodolfo no PC1. Abas não alvo preservadas. Nenhum pagamento ou alteração de billing."
subprocess.run([sys.executable, str(root / 'scripts/mgs-knowledge-control.py'), 'checkpoint-upsert', '--id', ck, '--agent', 'zeus', '--thread-id', c0['thread_id'], '--objective', 'Atualização financeira recorrente Digital Trust, mesmo workbook e job', '--state', state_msg, '--next-step', steps, '--source', str(receipt_path)], check=True, capture_output=True, text=True)
assert next(x for x in load(data / 'agent-checkpoints.json')['checkpoints'] if x.get('id') == ck)['source'] == str(receipt_path)
event = {'at': datetime.now().astimezone().isoformat(), 'event': 'meta_manual_payments_scheduled_refresh_auth_blocked', 'agent': 'zeus', 'job_id': j['id'], 'source_thread_id': c0['thread_id'], 'scheduled_at': r['scheduled_at'], 'evidence': str(receipt_path), 'continuity_key': key, 'fresh_metrics': r['fresh_metrics_count'], 'fresh_h': 0, 'pending_h': len(h), 'pending_d': len(d), 'other_sheet_data_unchanged': True, 'lease_free': True, 'payments': 0, 'billing_changes': 0, 'meta_writes': 0, 'cron_changes': 0}
with (root / 'logs/events-audit.jsonl').open('a+') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    f.seek(0, os.SEEK_END)
    pos = f.tell()
    f.write(json.dumps(event, ensure_ascii=False) + '\n')
    f.flush()
    os.fsync(f.fileno())
    f.seek(pos)
    assert json.loads(f.readline()) == event
result = {'status': 'partial_contract_checkpoint_audit_queue_readback_pass', 'evidence': str(receipt_path), 'continuity_key': key, 'business_refresh_complete': False, 'request_remains_open': True, 'fresh_metrics': r['fresh_metrics_count'], 'fresh_h': 0, 'pending_h': len(h), 'pending_d': len(d), 'other_sheets_exact': True, 'cron_changes': 0, 'delivery': 'cron_auto_final_only', 'structural_infra_changes': 0}
save(b / 'closure-state-readback.json', result)
print(json.dumps(result, ensure_ascii=False))
