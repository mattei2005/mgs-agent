"""Read-only exact-occurrence evidence; never replay or close a queue row."""
import hashlib
import json
import re
import sqlite3
import subprocess
import time
from contextlib import closing
from datetime import datetime
from pathlib import Path

KEY = 'fb3abfb178aacd92d9633715'
ALERT = '1573426742474051796'
BASE = Path('/root/mgs-agent')
DB = Path('/root/.hermes/shared/automation-continuity/queue.sqlite3')
ROOT = Path('/root/.hermes/shared/automation-continuity/runs') / KEY
ROLLBACK = 'reports/automation-recovery-b072e2d339b0565639ed5d4a/rollback/mgs_private_control_store.py'
ARTIFACTS = {'.gitignore', 'tests/test_auto_commit_sensitive_paths.py',
             'tests/test_auto_commit_empty_index.py', 'scripts/mgs_autopush_rollback_continuity.py',
             'scripts/mgs_automation_supervisor.py', 'tests/test_autopush_rollback_continuity.py'}
EGGBEV_KEY = '0eb3dc473b1fa2029f9cc6a5'
EGGBEV_ALERT = '1581029349501435937'
EGGBEV_MONITOR_SLOT = '2026-12-11T14:41:00-05:00'
EGGBEV_ROLLBACK = ('data/ares/meta-ads/audit/eggbev-direct-three-1581019341489569915/'
                   'zeus-engine-integration/rollback/scripts/ares_campaign_v3/credential_routing.py')
RECOVERIES = {
    KEY: (ALERT, ROLLBACK, '0022cbd3973d0cab0b86cfde7e5ed3c877f7a3f62dd4637706c2dcdf647d2567'),
    EGGBEV_KEY: (EGGBEV_ALERT, EGGBEV_ROLLBACK,
                 'b94c06ac0f7077b0e706bfcd4346956eaaf5763a28c512ccb421478fda04b51e'),
}


def eggbev_notice_id(request, collection, source_at):
    # Look only in the already scheduled monitor slot; exact GET follows.
    slot = datetime.fromisoformat(EGGBEV_MONITOR_SLOT).timestamp()
    after = (int(slot * 1000) - 1420070400000) << 22
    recent = request('GET', f'{collection}?after={after}&limit=100')
    candidates = []
    for msg in recent:
        embeds = msg.get('embeds') or []
        if (str(msg.get('author', {}).get('id')) != '1496296175014252634'
                or msg.get('content') != '' or msg.get('mentions') or len(embeds) != 1
                or embeds[0].get('title') != 'Auto-push restabelecido'
                or embeds[0].get('color') != 3066993):
            continue
        fields = {f['name']: f['value'] for f in embeds[0].get('fields', [])}
        stamp = datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00')).timestamp()
        push_at = datetime.fromisoformat(fields['Horário']).timestamp()
        if fields.get('Falhas anteriores') == '1' and slot <= stamp < slot + 240 and source_at < push_at <= stamp:
            candidates.append(str(msg['id']))
    if len(candidates) != 1:
        raise ValueError('Exact scheduled recovery notice missing or ambiguous')
    return candidates[0]


def live_check(base, receipt, *, key=KEY):
    from mgs_alert_transport import request, collection_url
    alert, rollback, expected_rollback_hash = RECOVERIES[key]
    commit = receipt['native_retry_commit']
    if not re.fullmatch(r'[a-f0-9]{40}', commit):
        raise ValueError('Invalid native retry identity')
    def git(*args):
        return subprocess.check_output(['git', '-C', str(base), *args], timeout=25)
    if subprocess.check_output(['systemctl', 'is-active', 'mgs-autocommit.service'], timeout=10).strip() != b'active':
        raise ValueError('Native watcher inactive')
    if (base / '.git/index.lock').exists():
        raise ValueError('Git index occupied')
    if hashlib.sha256((base / rollback).read_bytes()).hexdigest() != expected_rollback_hash:
        raise ValueError('Rollback bytes changed')
    git('check-ignore', '-q', '--', rollback)
    remote = git('ls-remote', 'origin', 'refs/heads/main').decode().split()[0]
    subprocess.run(['git', '-C', str(base), 'merge-base', '--is-ancestor', commit, remote], check=True, capture_output=True, timeout=10)
    if key == EGGBEV_KEY:
        rule = ('/' + rollback).encode()
        if (git('ls-files', '--', rollback) or git('ls-tree', '--name-only', remote, '--', rollback)
                or rule not in git('show', commit + ':.gitignore').splitlines()
                or rule in git('show', commit + '^:.gitignore').splitlines()):
            raise ValueError('Rollback exclusion not introduced by exact retry')
    for path, digest in receipt['validated_artifact_hashes'].items():
        if hashlib.sha256((base / path).read_bytes()).hexdigest() != digest or hashlib.sha256(git('show', remote + ':' + path)).hexdigest() != digest:
            raise ValueError('Reviewed artifact drift')
    log = (base / 'logs/auto-commit-watcher.log').read_text()
    push = (base / 'logs/auto-push.log').read_text()
    if f'[main {commit[:10]}]' not in log or f'auto-push OK commit={commit[:10]} branch=main' not in push:
        raise ValueError('Native commit/push missing')
    source = request('GET', collection_url('1498132022634483894') + '/' + alert)
    if (str(source.get('id')) != alert or str(source.get('channel_id')) != '1498132022634483894'
            or str(source.get('author', {}).get('id')) != '1496296175014252634'
            or source.get('content') != '' or len(source.get('embeds', [])) != 1):
        raise ValueError('Untrusted original alert')
    embed = source['embeds'][0]
    fields = {f['name']: f['value'] for f in embed.get('fields', [])}
    if embed.get('title') != 'Auto-push falhando' or 'auto-commit bloqueado por guardrail sensível' not in fields.get('Último erro', ''):
        raise ValueError('Original scope changed')
    source_at = datetime.fromisoformat(source['timestamp'].replace('Z', '+00:00')).timestamp()
    if receipt['recovery_not_before'] < source_at:
        raise ValueError('Receipt predates incident')
    stamps = re.findall(r'^\[([^]]+)\] auto-push OK commit=' + commit[:10] + r' branch=main$', push, re.M)
    if not any(datetime.fromisoformat(s).timestamp() >= source_at for s in stamps):
        raise ValueError('Native retry predates incident')
    collection = collection_url('1498132022634483894')
    recovery_id = (eggbev_notice_id(request, collection, source_at) if key == EGGBEV_KEY
                   else receipt['recovery_notice_id'])
    deliveries = ((recovery_id, 'Auto-push restabelecido'),
                  (receipt['report_infra_message_id'], 'REPORT-INFRA — modificada'))
    for message_id, title in deliveries:
        msg = request('GET', collection + '/' + message_id)
        if msg.get('content') != '' or msg.get('mentions') or str(msg.get('author', {}).get('id')) != '1496296175014252634' or len(msg.get('embeds', [])) != 1 or msg['embeds'][0].get('title') != title:
            raise ValueError('Delivery mismatch')
        if str(msg.get('id')) != message_id or str(msg.get('channel_id')) != '1498132022634483894':
            raise ValueError('Delivery identity mismatch')
        if datetime.fromisoformat(msg['timestamp'].replace('Z', '+00:00')).timestamp() < source_at:
            raise ValueError('Delivery predates incident')
        if title == 'REPORT-INFRA — modificada' and key not in json.dumps(msg['embeds']):
            raise ValueError('Infrastructure receipt scope mismatch')
        if title == 'Auto-push restabelecido':
            fields = {f['name']: f['value'] for f in msg['embeds'][0].get('fields', [])}
            seen_commit = fields.get('Último commit OK', '').strip('`')
            if key != EGGBEV_KEY and seen_commit != receipt['recovery_notice_commit']:
                raise ValueError('Recovery notice commit mismatch')
            if key == EGGBEV_KEY:
                if not re.fullmatch(r'[a-f0-9]{10,40}', seen_commit):
                    raise ValueError('Invalid recovery notice commit')
                seen_full = git('rev-parse', seen_commit + '^{commit}').decode().strip()
                if (f"[{fields['Horário']}] auto-push OK commit={seen_full[:10]} branch=main"
                        not in push.splitlines()):
                    raise ValueError('Notice has no matching native push')
                for older, newer in ((commit, seen_full), (seen_full, remote)):
                    subprocess.run(['git', '-C', str(base), 'merge-base', '--is-ancestor', older, newer],
                                   check=True, capture_output=True, timeout=10)
    return {'remote_main': remote, 'native_retry_commit': commit,
            'recovery_notice_get_verified': recovery_id,
            'report_infra_get_verified': receipt['report_infra_message_id']}


def observation(base=BASE, root=None, queue_path=DB, reader=None, now=None, *, key=KEY):
    if key not in RECOVERIES:
        return None
    alert = RECOVERIES[key][0]
    path = (Path(root) if root is not None else ROOT.parent / key) / 'recovery-evidence.json'
    if not path.exists():
        return None
    if queue_path is not None:
        try:
            with closing(sqlite3.connect(f'file:{queue_path}?mode=ro', uri=True)) as db:
                row = db.execute('SELECT source_key,state FROM requests WHERE key=?', (key,)).fetchone()
            if not row or row[0] != 'alert:' + alert or row[1] in ('completed_validated', 'cancelled_owner', 'blocked_decision', 'waiting_human'):
                return None
        except sqlite3.Error:
            return None
    now = time.time() if now is None else now
    result = {'status': 'UNKNOWN', 'verified': False, 'target': 'alert:' + alert,
              'receipt': str(path), 'at': now,
              'source': {'kind': 'alert', 'profile': 'zeus', 'alert_id': alert,
                         'alert_channel': '1498132022634483894'}}
    try:
        receipt = json.loads(path.read_text())
        if (receipt.get('operation_key'), receipt.get('alert_id'), receipt.get('authority_message_id'), receipt.get('status')) != (key, alert, '1569193434189668453', 'recovered_waiting_supervisor_validation'):
            raise ValueError('Uncertified occurrence')
        if set(receipt.get('validated_artifact_hashes', {})) != ARTIFACTS:
            raise ValueError('Incomplete reviewed artifact set')
        state_path = base / 'data/auto-push-monitor.json'
        before = state_path.read_bytes()
        state = json.loads(before)
        stamp = datetime.fromisoformat(state['last_check'].replace('Z', '+00:00')).timestamp()
        if stamp < receipt['recovery_not_before'] or stamp > now + 30 or now - stamp > 1800 or state['consecutive_failures'] != 0 or state.get('last_failure_details'):
            raise ValueError('Fresh healthy monitor missing')
        result['evidence'] = reader(base, receipt) if reader else live_check(base, receipt, key=key)
        if state_path.read_bytes() != before:
            raise ValueError('Concurrent monitor mutation')
        result.update(status='OK', verified=True)
    except Exception as exc:
        result['receipt'] += '; unverified:' + type(exc).__name__
    return result
