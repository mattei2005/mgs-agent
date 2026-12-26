"""Read-only verification of the exact reviewed-path auto-push recovery.

Never commit, push, reload the watcher, or deliver the diagnostic here.
"""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import time
from datetime import datetime

KEY = '056ec882525a87def44d9359'
ALERT = '1572369782659874817'
SOURCE_KEY = 'alert:' + ALERT
ROOT = Path('/root/.hermes/shared/automation-continuity/runs') / KEY
DB = Path('/root/.hermes/shared/automation-continuity/queue.sqlite3')
BASE = Path('/root/mgs-agent')
INDEX_KEY = '3e1e5a580dd9f2151ef142e8'
INDEX_ALERT = '1572894488660017277'
DECEMBER_08_INDEX_ALERT = '1580047874794983435'
DECEMBER_18_INDEX_ALERT = '1583573603423752263'
DECEMBER_18_EVENING_INDEX_ALERT = '1583660423142449185'
DECEMBER_19_EVENING_INDEX_ALERT = '1584056783582928967'
DECEMBER_21_MORNING_INDEX_ALERT = '1584536213774143643'
DECEMBER_22_MORNING_INDEX_ALERT = '1584951440999190529'
DECEMBER_22_LATE_MORNING_INDEX_ALERT = '1584966530859532299'
DECEMBER_22_AFTERNOON_INDEX_ALERT = '1585042031041052773'
DECEMBER_22_EVENING_INDEX_KEY = 'c6932c1a7946aafc08ae3981'
DECEMBER_22_EVENING_INDEX_ALERT = '1585140178207514787'
DECEMBER_23_INDEX_KEY = 'fe68fca08e9e1b36add0abc8'
DECEMBER_23_INDEX_ALERT = '1585170381893926957'
DECEMBER_23_0141_INDEX_KEY = '4ec30c557e3c3c58e8582241'
DECEMBER_23_0141_INDEX_ALERT = '1585185479299698692'
DECEMBER_23_0326_INDEX_KEY = 'bb5ca9e7ed9704cde4212df2'
DECEMBER_23_0326_INDEX_ALERT = '1585211898595508255'
DECEMBER_23_0511_INDEX_KEY = 'c7339933493cb32f0689e6f4'
DECEMBER_23_0511_INDEX_ALERT = '1585238330222579739'
DECEMBER_23_0941_INDEX_KEY = '0d03578cac1f242a6a46aa90'
DECEMBER_23_0941_INDEX_ALERT = '1585306275384791043'
DECEMBER_23_1041_INDEX_KEY = '6fa5ed9375b8e2e143134e57'
DECEMBER_23_1041_INDEX_ALERT = '1585321377529860158'
DECEMBER_23_1141_INDEX_KEY = '457d8b591d644123e2cdb0c4'
DECEMBER_23_1141_INDEX_ALERT = '1585336470766485636'
DECEMBER_23_1641_INDEX_KEY = 'f058b5cda5eca29d9549aa5f'
DECEMBER_23_1641_INDEX_ALERT = '1585411972789440613'
DECEMBER_23_1941_INDEX_KEY = '45d64cda3645fc1e85fcbdf4'
DECEMBER_23_1941_INDEX_ALERT = '1585457272111501534'
DECEMBER_24_0041_INDEX_KEY = 'b6bed9bc6b6da20f3123d4b3'
DECEMBER_24_0041_INDEX_ALERT = '1585532766471200841'
DECEMBER_24_0226_INDEX_KEY = '8df0f3a07083911ffdbddc92'
DECEMBER_24_0226_INDEX_ALERT = '1585559191219605515'
DECEMBER_24_0356_INDEX_KEY = '92edc95241947f844c337dad'
DECEMBER_24_0356_INDEX_ALERT = '1585581850116497459'
DECEMBER_24_0441_INDEX_KEY = 'deb779c501862c19ec5b731f'
DECEMBER_24_0441_INDEX_ALERT = '1585593171113414727'
DECEMBER_25_0041_INDEX_KEY = '04d7c0fceed8aaec98d9a823'
DECEMBER_25_0041_INDEX_ALERT = '1585895150708858981'
DECEMBER_25_1241_INDEX_KEY = '08381f6066a932aad212b45d'
DECEMBER_25_1241_INDEX_ALERT = '1586076347074089063'
DECEMBER_25_1441_INDEX_KEY = '863c543354ffbea720809b8c'
DECEMBER_25_1441_INDEX_ALERT = '1586106542372167695'
DECEMBER_25_1541_INDEX_KEY = '96532e7939c069b3be848550'
DECEMBER_25_1541_INDEX_ALERT = '1586121647390466189'
DECEMBER_25_1541_MONITOR_SLOT = '2026-12-25T16:11:00-05:00'
DECEMBER_25_2041_INDEX_KEY = 'dd4ac5496e55dd13f5b42f41'
DECEMBER_25_2041_INDEX_ALERT = '1586197144606605334'
DECEMBER_25_2141_INDEX_KEY = '8d43882e94bd4f625fece0e2'
DECEMBER_25_2141_INDEX_ALERT = '1586212243333456055'
SCHEDULED_INDEX_NOTICES = {
    DECEMBER_25_1541_INDEX_ALERT: (DECEMBER_25_1541_MONITOR_SLOT, '2'),
    DECEMBER_25_2041_INDEX_ALERT: ('2026-12-25T20:56:00-05:00', '1'),
    DECEMBER_25_2141_INDEX_ALERT: ('2026-12-25T21:56:00-05:00', '1'),
}
REQUIRE_SCHEDULED_INDEX_NOTICE = {DECEMBER_25_2041_INDEX_ALERT, DECEMBER_25_2141_INDEX_ALERT}
INDEX_RECOVERIES = {
    INDEX_KEY: INDEX_ALERT,
    '5372f4df6089c7f3c6810be5': '1573981654010036305',
    '86efe843bbb6734a0efbc5b4': '1574619607724072962',
    'ae6dff3c0d514b3f8976d1a2': '1575450070235619379',
    '035b519109b680bfbc526681': DECEMBER_08_INDEX_ALERT,
    'e7b7e1e2bd5db78dfd727dd6': DECEMBER_18_INDEX_ALERT,
    '4e691155f9cebe06191d0dd8': DECEMBER_18_EVENING_INDEX_ALERT,
    '8cacc0ffc66c19007ab9cc58': DECEMBER_19_EVENING_INDEX_ALERT,
    'b7f51adcb71a47f22d8f0bc8': DECEMBER_21_MORNING_INDEX_ALERT,
    '9de9a869dcc0651303ac0aca': DECEMBER_22_MORNING_INDEX_ALERT,
    'b4f2a779b346a1ecc0d4a231': DECEMBER_22_LATE_MORNING_INDEX_ALERT,
    '0d4fb32dafc55b84f557be1a': DECEMBER_22_AFTERNOON_INDEX_ALERT,
    DECEMBER_22_EVENING_INDEX_KEY: DECEMBER_22_EVENING_INDEX_ALERT,
    DECEMBER_23_INDEX_KEY: DECEMBER_23_INDEX_ALERT,
    DECEMBER_23_0141_INDEX_KEY: DECEMBER_23_0141_INDEX_ALERT,
    DECEMBER_23_0326_INDEX_KEY: DECEMBER_23_0326_INDEX_ALERT,
    DECEMBER_23_0511_INDEX_KEY: DECEMBER_23_0511_INDEX_ALERT,
    DECEMBER_23_0941_INDEX_KEY: DECEMBER_23_0941_INDEX_ALERT,
    DECEMBER_23_1041_INDEX_KEY: DECEMBER_23_1041_INDEX_ALERT,
    DECEMBER_23_1141_INDEX_KEY: DECEMBER_23_1141_INDEX_ALERT,
    DECEMBER_23_1641_INDEX_KEY: DECEMBER_23_1641_INDEX_ALERT,
    DECEMBER_23_1941_INDEX_KEY: DECEMBER_23_1941_INDEX_ALERT,
    DECEMBER_24_0041_INDEX_KEY: DECEMBER_24_0041_INDEX_ALERT,
    DECEMBER_24_0226_INDEX_KEY: DECEMBER_24_0226_INDEX_ALERT,
    DECEMBER_24_0356_INDEX_KEY: DECEMBER_24_0356_INDEX_ALERT,
    DECEMBER_24_0441_INDEX_KEY: DECEMBER_24_0441_INDEX_ALERT,
    DECEMBER_25_0041_INDEX_KEY: DECEMBER_25_0041_INDEX_ALERT,
    DECEMBER_25_1241_INDEX_KEY: DECEMBER_25_1241_INDEX_ALERT,
    DECEMBER_25_1441_INDEX_KEY: DECEMBER_25_1441_INDEX_ALERT,
    DECEMBER_25_1541_INDEX_KEY: DECEMBER_25_1541_INDEX_ALERT,
    DECEMBER_25_2041_INDEX_KEY: DECEMBER_25_2041_INDEX_ALERT,
    DECEMBER_25_2141_INDEX_KEY: DECEMBER_25_2141_INDEX_ALERT,
}
INDEX_FAILURE_BOUNDS = {
    DECEMBER_08_INDEX_ALERT: (
        '[2026-12-08 21:25:50] Flush do auto-commit: ',
        '[2026-12-08 21:26:03] ERRO no commit (talvez nada novo)',
    ),
    DECEMBER_18_INDEX_ALERT: (
        '[2026-12-18 14:54:45] Flush do auto-commit: ',
        '[2026-12-18 14:54:47] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_18_EVENING_INDEX_ALERT: (
        '[2026-12-18 20:40:51] Flush do auto-commit: ',
        '[2026-12-18 20:40:52] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_19_EVENING_INDEX_ALERT: (
        '[2026-12-19 22:41:30] Flush do auto-commit: ',
        '[2026-12-19 22:41:32] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_21_MORNING_INDEX_ALERT: (
        '[2026-12-21 06:38:44] Flush do auto-commit: ',
        '[2026-12-21 06:38:45] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_22_MORNING_INDEX_ALERT: (
        '[2026-12-22 10:05:51] Flush do auto-commit: ',
        '[2026-12-22 10:05:53] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_22_LATE_MORNING_INDEX_ALERT: (
        '[2026-12-22 11:09:48] Flush do auto-commit: ',
        '[2026-12-22 11:09:50] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_22_AFTERNOON_INDEX_ALERT: (
        '[2026-12-22 16:09:58] Flush do auto-commit: ',
        '[2026-12-22 16:10:00] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_22_EVENING_INDEX_ALERT: (
        '[2026-12-22 22:35:41] Flush do auto-commit: ',
        '[2026-12-22 22:35:43] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_INDEX_ALERT: (
        '[2026-12-23 00:36:19] Flush do auto-commit: ',
        '[2026-12-23 00:36:20] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_0141_INDEX_ALERT: (
        '[2026-12-23 01:36:36] Flush do auto-commit: ',
        '[2026-12-23 01:36:42] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_0326_INDEX_ALERT: (
        '[2026-12-23 03:21:52] Flush do auto-commit: ',
        '[2026-12-23 03:21:54] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_0511_INDEX_ALERT: (
        '[2026-12-23 05:08:52] Flush do auto-commit: ',
        '[2026-12-23 05:08:54] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_0941_INDEX_ALERT: (
        '[2026-12-23 09:35:09] Flush do auto-commit: ',
        '[2026-12-23 09:35:17] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_1041_INDEX_ALERT: (
        '[2026-12-23 10:39:13] Flush do auto-commit: ',
        '[2026-12-23 10:39:16] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_1141_INDEX_ALERT: (
        '[2026-12-23 11:39:38] Flush do auto-commit: ',
        '[2026-12-23 11:39:40] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_1641_INDEX_ALERT: (
        '[2026-12-23 16:37:47] Flush do auto-commit: ',
        '[2026-12-23 16:37:49] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_23_1941_INDEX_ALERT: (
        '[2026-12-23 19:40:51] Flush do auto-commit: ',
        '[2026-12-23 19:40:53] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_24_0041_INDEX_ALERT: (
        '[2026-12-24 00:35:03] Flush do auto-commit: ',
        '[2026-12-24 00:35:05] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_24_0226_INDEX_ALERT: (
        '[2026-12-24 02:21:51] Flush do auto-commit: ',
        '[2026-12-24 02:21:53] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_24_0356_INDEX_ALERT: (
        '[2026-12-24 03:52:43] Flush do auto-commit: ',
        '[2026-12-24 03:52:45] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_24_0441_INDEX_ALERT: (
        '[2026-12-24 04:39:02] Flush do auto-commit: ',
        '[2026-12-24 04:39:06] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_25_0041_INDEX_ALERT: (
        '[2026-12-25 00:40:41] Flush do auto-commit: ',
        '[2026-12-25 00:40:42] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_25_1241_INDEX_ALERT: (
        '[2026-12-25 12:36:18] Flush do auto-commit: ',
        '[2026-12-25 12:36:20] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_25_1441_INDEX_ALERT: (
        '[2026-12-25 14:40:01] Flush do auto-commit: ',
        '[2026-12-25 14:40:07] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_25_1541_INDEX_ALERT: (
        '[2026-12-25 15:36:52] Flush do auto-commit: ',
        '[2026-12-25 15:36:56] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_25_2041_INDEX_ALERT: (
        '[2026-12-25 20:39:33] Flush do auto-commit: ',
        '[2026-12-25 20:39:35] ERRO no commit: staging falhou; lote preservado para retry',
    ),
    DECEMBER_25_2141_INDEX_ALERT: (
        '[2026-12-25 21:39:52] Flush do auto-commit: ',
        '[2026-12-25 21:39:53] ERRO no commit: staging falhou; lote preservado para retry',
    ),
}


def live_check(base, receipt):
    from mgs_alert_transport import request, collection_url
    def git(*args):
        return subprocess.check_output(['git', '-C', str(base), *args], timeout=25)
    if subprocess.check_output(['systemctl', 'is-active', 'mgs-autocommit.service'], timeout=10).strip() != b'active':
        raise ValueError('Watcher inactive')
    remote = git('ls-remote', 'origin', 'refs/heads/main').decode().split()[0]
    if git('rev-parse', 'HEAD').decode().strip() != remote:
        raise ValueError('Remote not synchronized')
    for name, expected in receipt['validated_artifact_hashes'].items():
        if hashlib.sha256((base / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Local artifact drift')
        if hashlib.sha256(git('show', remote + ':' + name)).hexdigest() != expected:
            raise ValueError('Remote artifact drift')
    message = request('GET', collection_url('1498132022634483894') + '/' + receipt['report_infra_message_id'])
    if message.get('content') != '' or str(message.get('id')) != receipt['report_infra_message_id'] or message.get('mentions'):
        raise ValueError('Infrastructure delivery mismatch')
    if not message.get('embeds') or KEY not in json.dumps(message['embeds']):
        raise ValueError('Infrastructure receipt scope mismatch')
    return {'remote_main': remote, 'exact_remote_hashes': True, 'report_infra_get_verified': message['id']}


def observation(base=BASE, root=ROOT, queue_path=DB, reader=None, now=None):
    path = root / 'recovery-evidence.json'
    if not path.exists():
        return None
    if queue_path is not None:
        try:
            with sqlite3.connect(f'file:{queue_path}?mode=ro', uri=True) as db:
                row = db.execute('SELECT source_key,state FROM requests WHERE key=?', (KEY,)).fetchone()
            if not row or row[0] != SOURCE_KEY or row[1] in ('completed_validated', 'cancelled_owner'):
                return None
        except sqlite3.Error:
            return None
    now = time.time() if now is None else now
    result = {'status': 'UNKNOWN', 'verified': False, 'target': SOURCE_KEY,
              'receipt': str(path), 'at': now,
              'source': {'kind': 'alert', 'profile': 'zeus', 'alert_id': ALERT,
                         'alert_channel': '1498132022634483894'}}
    try:
        receipt = json.loads(path.read_text())
        if receipt.get('operation_key') != KEY or receipt.get('alert_id') != ALERT:
            raise ValueError('Wrong occurrence')
        if receipt.get('authority_message_id') != '1569193434189668453':
            raise ValueError('Wrong authority')
        if receipt.get('status') != 'recovered_waiting_supervisor_validation':
            raise ValueError('Recovery not certified')
        if len(receipt.get('validated_artifact_hashes', {})) < 5:
            raise ValueError('Incomplete artifact receipt')
        state_path = base / 'data/auto-push-monitor.json'
        before = state_path.read_bytes()
        state = json.loads(before)
        stamp = datetime.fromisoformat(state['last_check'].replace('Z', '+00:00')).timestamp()
        if stamp < receipt['recovery_not_before'] or stamp > now + 30 or now - stamp > 1800:
            raise ValueError('Fresh recovered monitor missing')
        if state['consecutive_failures'] != 0 or state.get('last_failure_details'):
            raise ValueError('Auto-push monitor unhealthy')
        evidence = (reader or live_check)(base, receipt)
        if state_path.read_bytes() != before:
            raise ValueError('Concurrent monitor mutation')
        result.update(status='OK', verified=True, evidence=evidence)
    except Exception as exc:
        result['receipt'] += '; unverified:' + type(exc).__name__
    return result


def index_lock_failure_matches(log, alert_id):
    lock_error = "Unable to create '/root/mgs-agent/.git/index.lock': File exists."
    if alert_id not in INDEX_FAILURE_BOUNDS:
        return lock_error in log
    start, end = INDEX_FAILURE_BOUNDS[alert_id]
    before, ended, _ = log.partition(end)
    _, started, incident = before.rpartition(start)
    return bool(started and ended and 'Flush do auto-commit:' not in incident and lock_error in incident)


def scheduled_index_notice(request, collection, slot, source_at, failures):
    """Discover an existing native notice in the frozen slot; do not publish."""
    after = (int(slot * 1000) - 1420070400000) << 22
    recent = request('GET', f'{collection}?after={after}&limit=100')
    candidates = []
    for msg in recent:
        embeds = msg.get('embeds') or []
        identity = str(msg.get('id'))
        if (not re.fullmatch(r'\d{17,20}', identity)
                or str(msg.get('channel_id')) != '1498132022634483894'
                or str(msg.get('author', {}).get('id')) != '1496296175014252634'
                or msg.get('content') != '' or msg.get('mentions') or len(embeds) != 1
                or embeds[0].get('title') != 'Auto-push restabelecido'
                or embeds[0].get('color') != 3066993):
            continue
        stamp = datetime.fromisoformat(msg['timestamp']).timestamp()
        fields = {f['name']: f['value'] for f in embeds[0].get('fields', [])}
        commit = fields.get('Último commit OK', '').strip('`')
        if (slot <= stamp < slot + 240 and fields.get('Falhas anteriores') == failures
                and re.fullmatch(r'[a-f0-9]{10}', commit)
                and source_at < datetime.fromisoformat(fields['Horário']).timestamp() <= stamp):
            candidates.append((identity, commit, fields['Horário']))
    if len(candidates) != 1:
        raise ValueError('Exact scheduled index-lock notice missing or ambiguous')
    return candidates[0]


def index_lock_live_check(base, receipt):
    """Only read the native retry and existing delivery; never remove a lock."""
    from mgs_alert_transport import request, collection_url
    commit = receipt['native_retry_commit']
    notice_commit = receipt.get('recovery_notice_commit', commit)
    if not all(re.fullmatch(r'[a-f0-9]{40}', item) for item in (commit, notice_commit)):
        raise ValueError('Invalid retry identity')
    if (base / '.git/index.lock').exists():
        raise ValueError('Git index still occupied')
    if subprocess.check_output(['systemctl', 'is-active', 'mgs-autocommit.service'], timeout=10).strip() != b'active':
        raise ValueError('Native watcher inactive')
    log = (base / 'logs/auto-commit-watcher.log').read_text()
    if not index_lock_failure_matches(log, receipt['alert_id']):
        raise ValueError('Original failure evidence missing')
    if f'[main {commit[:10]}]' not in log:
        raise ValueError('Native retry commit missing')
    push = (base / 'logs/auto-push.log').read_text()
    collection = collection_url('1498132022634483894')
    source = request('GET', collection + '/' + receipt['alert_id'])
    if str(source.get('id')) != receipt['alert_id']:
        raise ValueError('Source alert identity mismatch')
    if str(source.get('author', {}).get('id')) != '1496296175014252634' or source.get('content') != '' or len(source.get('embeds', [])) != 1:
        raise ValueError('Untrusted source alert')
    embed = source['embeds'][0]
    if embed.get('title') != 'Auto-push falhando' or embed.get('color') != 15158332:
        raise ValueError('Source scope changed')
    source_fields = {f['name']: f['value'] for f in embed.get('fields', [])}
    if 'auto-commit falhou [commit/push não iniciou; consultar auto-commit-watcher.log]' not in source_fields.get('Último erro', ''):
        raise ValueError('Source failure changed')
    source_at = datetime.fromisoformat(source['timestamp'].replace('Z', '+00:00')).timestamp()
    if receipt['recovery_not_before'] < source_at:
        raise ValueError('Receipt predates source')
    scheduled_proof = None
    scheduled = SCHEDULED_INDEX_NOTICES.get(receipt['alert_id'])
    if scheduled and (receipt['alert_id'] in REQUIRE_SCHEDULED_INDEX_NOTICE or not receipt.get('recovery_notice_id')):
        slot, failures = datetime.fromisoformat(scheduled[0]).timestamp(), scheduled[1]
        if source_fields.get('Falhas consecutivas') != failures or not source_at < slot:
            raise ValueError('Scheduled incident mismatch')
        notice_id, commit_prefix, push_stamp = scheduled_index_notice(request, collection, slot, source_at, failures)
        if receipt.get('recovery_notice_id', notice_id) != notice_id:
            raise ValueError('Conflicting scheduled notice identity')
        scheduled_proof = slot, push_stamp, failures
        notice_commit = subprocess.check_output(['git', '--no-optional-locks', '-C', str(base), 'rev-parse', '--verify', commit_prefix + '^{commit}'], timeout=10).decode().strip()
        if not re.fullmatch(r'[a-f0-9]{40}', notice_commit) or not notice_commit.startswith(commit_prefix):
            raise ValueError('Invalid scheduled notice commit')
    else:
        notice_id = receipt['recovery_notice_id']
    remote = subprocess.check_output(['git', '--no-optional-locks', '-C', str(base), 'ls-remote', 'origin', 'refs/heads/main'], timeout=25).decode().split()[0]
    pairs = [(commit, remote)] if notice_commit == commit else [(commit, notice_commit), (notice_commit, remote)]
    for ancestor, descendant in pairs:
        subprocess.run(['git', '--no-optional-locks', '-C', str(base), 'merge-base', '--is-ancestor', ancestor, descendant], check=True, capture_output=True, timeout=10)
    notice = request('GET', collection + '/' + notice_id)
    if str(notice.get('id')) != notice_id:
        raise ValueError('Recovery notice identity mismatch')
    embeds = notice.get('embeds', [])
    if str(notice.get('author', {}).get('id')) != '1496296175014252634' or notice.get('content') != '' or len(embeds) != 1:
        raise ValueError('Untrusted recovery notice')
    if embeds[0].get('title') != 'Auto-push restabelecido' or embeds[0].get('color') != 3066993:
        raise ValueError('Recovery delivery mismatch')
    notice_at = datetime.fromisoformat(notice['timestamp'].replace('Z', '+00:00')).timestamp()
    if notice_at < source_at:
        raise ValueError('Recovery notice predates incident')
    fields = {f['name']: f['value'] for f in embeds[0].get('fields', [])}
    if fields.get('Último commit OK', '').strip('`') != notice_commit[:10]:
        raise ValueError('Recovery notice commit mismatch')
    if scheduled_proof:
        slot, push_stamp, failures = scheduled_proof
        if (str(notice.get('channel_id')) != '1498132022634483894' or notice.get('mentions')
                or not slot <= notice_at < slot + 240 or fields.get('Falhas anteriores') != failures
                or fields.get('Horário') != push_stamp
                or f'[{push_stamp}] auto-push OK commit={notice_commit[:10]} branch=main' not in push.splitlines()):
            raise ValueError('Exact scheduled notice readback mismatch')
    for item in {commit, notice_commit}:
        push_times = re.findall(r'^\[([^]]+)\] auto-push OK commit=' + item[:10] + r' branch=main$', push, re.M)
        if not any(source_at <= datetime.fromisoformat(stamp).timestamp() <= notice_at for stamp in push_times):
            raise ValueError('Native push outside incident delivery window')
    return {'remote_main': remote, 'native_retry_commit': commit, 'recovery_notice_commit': notice_commit,
            'recovery_notice_get_verified': notice['id']}


def index_lock_observation(base=BASE, root=None, queue_path=DB, reader=None, now=None,
                           key=INDEX_KEY, alert=INDEX_ALERT):
    """Scoped receipt for the one transient index-lock occurrence."""
    if INDEX_RECOVERIES.get(key) != alert:
        return None
    root = Path(root) if root is not None else ROOT.parent / key
    path = root / 'recovery-evidence.json'
    if not path.exists():
        return None
    if queue_path is not None:
        from contextlib import closing
        try:
            with closing(sqlite3.connect(f'file:{queue_path}?mode=ro', uri=True)) as db:
                row = db.execute('SELECT source_key,state FROM requests WHERE key=?', (key,)).fetchone()
        except sqlite3.Error:
            return None
        if not row or row[0] != 'alert:' + alert or row[1] in ('completed_validated', 'cancelled_owner'):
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
        state_path = base / 'data/auto-push-monitor.json'
        before = state_path.read_bytes()
        state = json.loads(before)
        stamp = datetime.fromisoformat(state['last_check'].replace('Z', '+00:00')).timestamp()
        if stamp < receipt['recovery_not_before'] or stamp > now + 30 or now - stamp > 1800:
            raise ValueError('Fresh monitor missing')
        if state['consecutive_failures'] != 0 or state.get('last_failure_details'):
            raise ValueError('Monitor remains unhealthy')
        scheduled = SCHEDULED_INDEX_NOTICES.get(alert)
        if scheduled and (alert in REQUIRE_SCHEDULED_INDEX_NOTICE or not receipt.get('recovery_notice_id')):
            if stamp < datetime.fromisoformat(scheduled[0]).timestamp():
                raise ValueError('Scheduled recovery monitor has not completed')
        result['evidence'] = (reader or index_lock_live_check)(base, receipt)
        if state_path.read_bytes() != before:
            raise ValueError('Concurrent monitor mutation')
        result.update(status='OK', verified=True)
    except Exception as exc:
        result['receipt'] += '; unverified:' + type(exc).__name__
    return result
