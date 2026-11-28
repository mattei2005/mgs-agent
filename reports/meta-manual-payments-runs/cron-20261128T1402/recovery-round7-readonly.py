"""Same-occurrence recovery evidence only; no business writes or UI calls."""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime

os.umask(0o077)
BASE = Path('/root/mgs-agent')
RUN = Path(__file__).parent
KEY = 'd4ac4624177b2427cc4cd460'
SCRIPTS = BASE / 'scripts'
checkout = Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0, str(checkout))
from pm.environments import activate_dependencies
with open(os.devnull, 'w') as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
    activate_dependencies(checkout)
sys.path.insert(0, str(SCRIPTS))
from mgs_automation_continuity import native_contract_hash
from mgs_finance_continuity import authored, read_workbook, RECOVERIES
from mgs_alert_transport import request, collection_url
import mgs_google_workspace_auth as google


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, value):
    with (RUN / name).open('x') as out:
        json.dump(value, out, ensure_ascii=False, indent=2)


def proc_ticks(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[19]
    except OSError:
        return None


prior = load(RUN / 'recovery-round6-receipt.json')
contract = load(BASE / 'data/meta-manual-payments/digital-trust-workbook-contract.json')
registry = load(BASE / 'data/authorized-users.json')
assert '344196393512075265' in registry['agents']['zeus']['authorized_user_discord_ids']
authority = []
for item in prior['authority']['original_commands_GET_verified']:
    channel, mid = item['thread_id'], item['message_id']
    message = request('GET', collection_url(channel) + '/' + mid)
    assert message['id'] == mid and message['channel_id'] == channel
    assert message['author']['id'] == '344196393512075265'
    authority.append({'message_id': mid, 'thread_id': channel,
                      'author_id': message['author']['id'],
                      'content': message['content'], 'GET_verified': True})
assert contract['recurring_scope']['mode'] == 'active_tab_only'
assert not contract['balance_views']['enabled'] and not contract['payments_authorized']
assert set(contract['account_ids']) == set(contract['recurring_scope']['account_ids'])
assert contract['sheet_id'] == 794137639

connection = sqlite3.connect('file:/root/.hermes/shared/automation-continuity/queue.sqlite3?mode=ro', uri=True)
connection.row_factory = sqlite3.Row
row = dict(connection.execute('SELECT * FROM requests WHERE key=?', (KEY,)).fetchone())
source = json.loads(row['source'])
assert source['scheduled_at'] == '2026-11-28T14:02:00-05:00'
assert row['source_key'] == prior['source_key']
job = next(j for j in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if j['id'] == source['job_id'])
assert job['enabled'] is True and job['state'] == 'scheduled' and job.get('fire_claim') is None
assert job['last_dispatch']['scheduled_at'] == source['scheduled_at']
assert native_contract_hash(job) == source['contract_hash'] == prior['authority']['native_contract_hash']
assert set(source['pending_account_ids_H']) <= set(contract['pay_now_account_ids'])
assert set(source['pending_account_ids_D']) <= set(contract['account_ids'])
assert row['state'] == 'running' and row['owner'].startswith('supervisor:')
supervisor_pid = int(row['owner'].split(':')[1])
assert proc_ticks(supervisor_pid) is not None
worker = load('/root/.hermes/shared/automation-continuity/runs/' + KEY + '/worker.json')
assert worker['state'] == 'running' and proc_ticks(worker['pid']) == str(worker['start_ticks'])
others = [r['key'] for r in connection.execute('SELECT key,source,owner FROM requests WHERE owner IS NOT NULL AND key != ?', (KEY,))
          if json.loads(r['source']).get('job_id') == source['job_id']]
assert not others
services = {r['key']: json.loads(r['value']) for r in connection.execute("SELECT key,value FROM service WHERE key IN ('heartbeat','enabled')")}
assert services['enabled'] is True and services['heartbeat']['pid'] == supervisor_pid
workers = []
for proc in Path('/proc').iterdir():
    if not proc.name.isdigit():
        continue
    try:
        args = (proc / 'cmdline').read_bytes().split(b'\x00')
        for arg in args[1:]:
            name = Path(arg.decode(errors='replace')).name
            if name in ('refresh_workbook.py', 'regroup_funding.py', 'refresh_september_invoices.py',
                        'read_pc1_accounts_list.py', 'read_pc1_billing_history.py', 'publish_pay_now.py'):
                workers.append({'pid': int(proc.name), 'script': name})
    except OSError:
        pass
assert not workers
lease_path = Path('/root/.hermes/shared/locks/pc1-computer-use.json')
lease = load(lease_path) if lease_path.exists() else None
assert lease is None, 'PC1 lease requires reconciliation; no force allowed'
with (BASE / 'data/meta-manual-payments/writer.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    fcntl.flock(lock, fcntl.LOCK_UN)

status = json.loads(subprocess.check_output(['tailscale', 'status', '--json'], timeout=15))
peers = [peer for peer in status.get('Peer', {}).values() if peer.get('HostName', '').lower() == 'pc1']
assert len(peers) == 1
transport = {'backend_state': status.get('BackendState'), 'self_online': status.get('Self', {}).get('Online'),
             'pc1': {k: peers[0].get(k) for k in ('Online', 'Active', 'LastSeen', 'LastHandshake')},
             'fresh_probe': 'tailscale status --json only', 'ping_calls': 0, 'SSH_calls': 0,
             'CUA_calls': 0, 'UI_inputs': 0, 'authentication': 'unverified_transport_unavailable'}
assert transport['pc1']['Online'] is False, 'Network recovery requires fresh desktop preflight, not this offline receipt'

live = read_workbook(contract)
token = google.service_account_access_token()
code, drive = google.api_json('GET', 'https://www.googleapis.com/drive/v3/files/' + contract['spreadsheet_id']
                             + '?supportsAllDrives=true&fields=id,capabilities,trashed', token, quota_project='mgs-core-prod')
assert code == 200 and drive['capabilities']['canEdit'] and not drive.get('trashed')
frozen = load(RUN / 'partial-full-workbook-readback.json')
before = {str(s['properties']['sheetId']): s for s in frozen['sheets']}
after = {str(s['properties']['sheetId']): s for s in live['sheets']}
assert set(before) == set(after)
parity = {key: authored(before[key]) == authored(after[key]) for key in before}
assert all(parity.values())
ids = []
for grid in after[str(contract['sheet_id'])].get('data', []):
    for record in grid.get('rowData', []):
        cells = record.get('values', [])
        match = re.search(r'^ID da conta: (\d+)\b', cells[0].get('note', '')) if cells else None
        if match:
            ids.append(match[1])
assert len(ids) == len(set(ids)) and set(ids) == set(contract['account_ids'])
paths = {'partial-financial-validation.json': RUN / 'partial-financial-validation.json',
         'partial-full-workbook-readback.json': RUN / 'partial-full-workbook-readback.json',
         'pc1-card-ledger.json': BASE / 'data/meta-manual-payments/pc1-card-ledger.json',
         'pc1-pay-now-ledger.json': BASE / 'data/meta-manual-payments/pc1-pay-now-ledger.json'}
hashes = {name: sha(path) for name, path in paths.items()}
assert hashes == prior['evidence_hashes'], 'Later financial effects must be reconciled before retry'
later_receipts = [p.name for p in RUN.iterdir() if p.name.endswith('receipt.json') and p.stat().st_mtime > (RUN / 'recovery-round6-receipt.json').stat().st_mtime]
assert not later_receipts
save('recovery-round7-workbook-readback.json', live)
result = {
    'operation_key': KEY, 'source_key': row['source_key'], 'mode': 'resume_safe',
    'scheduled_at': source['scheduled_at'], 'checked_at': datetime.now().astimezone().isoformat(),
    'status': 'pending_pc1_offline_anti_loop_diagnosed', 'business_refresh_complete': False,
    'authority': {'registry_authorized': True, 'original_commands_GET_verified': authority,
                  'native_contract_hash': source['contract_hash'], 'native_contract_exact': True},
    'ownership': {'supervisor': row['owner'], 'supervisor_pid_alive': True,
                  'worker_pid': worker['pid'], 'worker_start_ticks': worker['start_ticks'],
                  'worker_pid_fingerprint_verified': True, 'other_financial_owners': others,
                  'other_financial_workers': workers, 'queue_state': row['state'],
                  'attempts': row['attempts'], 'failures': row['failures'],
                  'native_fire_claim': None, 'writer_lock_free': True, 'pc1_lease_absent': True,
                  'accepted_business_delivery_id': row['delivery_id']},
    'transport': transport,
    'reconciliation': {'completed_layers_preserved': source['completed_layers'],
                       'canonical_SA_workbook_GET_200': True, 'canonical_SA_drive_GET_200_canEdit': True,
                       'authored_sheet_parity': parity, 'active_ID_set_exact': True,
                       'active_accounts': len(ids), 'ledgers_and_financial_receipts_unchanged': True,
                       'later_receipts': later_receipts, 'no_completed_layer_replayed': True},
    'pending_account_ids_H': source['pending_account_ids_H'],
    'pending_account_ids_D': source['pending_account_ids_D'],
    'pending_counts': {'H': len(source['pending_account_ids_H']), 'D': len(source['pending_account_ids_D'])},
    'pending_layers': source['pending_layers'] + ['canonical_business_delivery_and_GET'],
    'continuation': {'owner': 'existing_supervisor', 'queue_not_modified_by_worker': True,
                     'consumer_enabled': services['enabled'], 'heartbeat': services['heartbeat'],
                     'return_path_verified': 'mgs_automation_supervisor.py drive lines 318-321: Pendente -> retry_scheduled, 300s after return',
                     'retry_at': 'Assigned by supervisor after worker return; not yet assigned',
                     'transport_retry_gate': 'PC1 Online=true must be objectively demonstrated before SSH/CUA',
                     'canonical_delivery_adapter_registers_occurrence': KEY in RECOVERIES,
                     'next_step': 'Supervisor must escalate PC1 power/network availability. Once online, revalidate same Rodolfo Chrome/BM and native dialogues; resume only H/D. Before closing, bind this occurrence in the canonical delivery adapter and supervisor dispatch, validate final API/independent receipt and GET-verified delivery.'},
    'recommendation_question': 'O PC1 está ligado e conectado ao Tailscale?',
    'business_write_calls': 0, 'payments_executed': 0, 'billing_changes': 0, 'cron_changes': 0,
    'gateway_restarts': 0, 'messages_posted_by_worker': 0, 'infrastructure_modified': False,
    'report_infra_previous_occurrence_pending': True, 'evidence_hashes': hashes,
}
save('recovery-round7-receipt.json', result)
print(json.dumps({'receipt': str(RUN / 'recovery-round7-receipt.json'),
                  'status': result['status'], 'pc1': transport['pc1'], 'sheets_parity': parity,
                  'pending_counts': result['pending_counts'], 'supervisor': row['owner'],
                  'adapter_registered': KEY in RECOVERIES, 'business_writes': 0}, ensure_ascii=False))
