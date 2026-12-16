"""Read-only native acceptance for exact patch watchdog incidents."""
from contextlib import closing
from datetime import datetime
import json
from pathlib import Path
import sqlite3

from mgs_automation_continuity import native_contract_hash

NATIVE = '5d898feac997a24240f0637f'
ALERT_REQUEST = 'fa509893670f31c23e5dc82f'
ALERT = '1578068583022329859'
RECOVERY = '1578071862011891713'
INFRA = '1578072284948725811'
CHANNEL = '1498132022634483894'
BOT = '1496296175014252634'
JOB = '44671121f3cc'
THREAD = '1511521657922261082'
FAILED_EXECUTION = '3c89d458fce0462fa65ddf2a4e92e74a'
CONTRACT = '8c4a6f179cdfb61663e3bd4fca9bff3f1f724c5b2a03e30514827f06d84c65fd'
NATIVE_SOURCE = f'native:zeus:{JOB}'
ALERT_SOURCE = f'alert:{ALERT}'
KIND = 'hermes_watchdog_exact_native_recovery'
SCOPE = {NATIVE: NATIVE_SOURCE, ALERT_REQUEST: ALERT_SOURCE}

DEC10_NATIVE = '2142eb1a6c9d74ad9314796d'
DEC10_ALERT_REQUEST = '549701bcc40e29444789c1c5'
DEC10_ALERT = '1580731969795260467'
DEC10_MONITOR_ALERT = '1580732122312740927'
DEC10_FAILED = 'fbcba05d228143eb9eca8bc27e965104'
DEC10_DUE = '2026-12-11T00:44:30.377318-05:00'
DEC10_SCOPE = {DEC10_NATIVE: NATIVE_SOURCE, DEC10_ALERT_REQUEST: f'alert:{DEC10_ALERT}'}
DEC10_KIND = 'hermes_watchdog_dec10_native_recovery'
DEC16_NATIVE = 'f502ad362e0589040cb27bd2'
DEC16_ALERT = '1582659567777488896'
DEC16_SCOPE = {DEC16_NATIVE: NATIVE_SOURCE, '9391e8b3dac87287a2c0fa15': f'alert:{DEC16_ALERT}'}
DEC16_FAILED = 'b1d4b0a518a34ec585985383c92a406c'
DEC16_DUE = '2026-12-16T08:24:05.549915-05:00'
DEC16_KIND = 'hermes_watchdog_dec16_native_recovery'


def stamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError('naive incident instant')
    return dt.timestamp()


def read_json(path):
    return json.loads(path.read_text())


def checkpoint_due(run_root):
    c = read_json(run_root / NATIVE / 'watchdog-recovery-checkpoint.json')
    expected = {'operation_id': NATIVE, 'source_key': NATIVE_SOURCE, 'contract_hash': CONTRACT,
                'thread_id': THREAD, 'failed_native_execution_id': FAILED_EXECUTION,
                'failure_alert_GET_verified': ALERT, 'recovery_notice_get_verified': RECOVERY,
                'report_infra_get_verified': INFRA, 'authority_author_id': '344196393512075265',
                'state': 'wrapper_recovered_native_verification_pending'}
    if any(c.get(k) != v for k, v in expected.items()):
        raise ValueError('watchdog incident checkpoint mismatch')
    if set(c['authority_message_ids_GET_verified']) != {'1511525168885797084', '1511525527985328139', '1569193434189668453'}:
        raise ValueError('watchdog incident authority mismatch')
    retry = c['wrapper_retry']
    failed, recovered, due = map(stamp, (c['failed_at'], retry['last_check'], c['next_native_run_at']))
    if (stamp(c['retry_at']) != due or due != failed + 21600 or not failed < recovered < due
            or retry['rc'] != 0 or retry['tests_passed'] != 742 or retry['tests_failed'] != 0):
        raise ValueError('watchdog incident receipt mismatch')
    return failed, recovered, due


def trusted_embed(message, mid, title, color):
    if (message.get('id') != mid or message.get('channel_id') != CHANNEL or message.get('webhook_id')
            or (message.get('author') or {}).get('id') != BOT or (message.get('author') or {}).get('bot') is not True
            or message.get('content') != '' or message.get('mentions') or message.get('mention_roles')
            or message.get('mention_everyone')):
        return None
    embeds = message.get('embeds') or []
    if len(embeds) != 1 or embeds[0].get('title') != title or embeds[0].get('color') != color:
        return None
    return {f['name']: f['value'] for f in embeds[0]['fields']}


def matches_failure_alert(message, failed):
    """Bind the fresh GET to the frozen failure, not to generic alert metadata."""
    title = 'Hermes patch watchdog falhou'
    embeds = message.get('embeds') or []
    if (message.get('id') != ALERT or message.get('channel_id') != CHANNEL or message.get('webhook_id')
            or (message.get('author') or {}).get('id') != BOT or (message.get('author') or {}).get('bot') is not True
            or len(embeds) != 1 or embeds[0].get('title') != title):
        return False
    fields = {f['name']: f['value'] for f in embeds[0]['fields']}
    return (fields.get('Status') == 'Falha na validação dos patches MGS do Hermes'
            and fields.get('Exit code') == '`1`' and abs(stamp(message['timestamp']) - failed) <= 2)


def read_job(profiles):
    matches = [j for j in read_json(profiles / 'zeus/cron/jobs.json')['jobs'] if j.get('id') == JOB]
    return matches[0] if len(matches) == 1 else {}


def matches_job(job):
    return (native_contract_hash(job) == CONTRACT and job.get('enabled') is True
            and job.get('state') == 'scheduled' and not job.get('fire_claim'))


def observe(base, profiles, run_root, now, get_message):
    """Return (planned instant, exact receipt or None); no producer/scheduler writes."""
    failed, recovered, due = checkpoint_due(run_root)
    if now < due:
        return due, None
    cron = profiles / 'zeus' / 'cron'
    state_path = base / 'data/hermes-mgs-patch-watchdog-state.json'

    j = read_job(profiles)
    if (not matches_job(j) or j.get('last_status') != 'ok' or j.get('last_delivery_error')
            or j.get('last_delivery_unverified') or stamp(j['last_dispatch']['scheduled_at']) != due):
        return due, None
    with closing(sqlite3.connect(f'file:{cron / "executions.db"}?mode=ro', uri=True, timeout=3)) as db:
        db.row_factory = sqlite3.Row
        original = db.execute('SELECT * FROM executions WHERE id=? AND job_id=?', (FAILED_EXECUTION, JOB)).fetchone()
        rows = db.execute('SELECT * FROM executions WHERE job_id=? ORDER BY rowid DESC LIMIT 1', (JOB,)).fetchall()
    if (not original or original['status'] != 'failed' or original['source'] != 'builtin'
            or abs(stamp(original['finished_at']) - failed) > 2 or len(rows) != 1):
        return due, None
    r = rows[0]
    if (r['source'] != 'builtin' or r['status'] != 'completed' or r['handoff_pending']
            or r['delivery_outcome'] != 'suppressed' or stamp(r['scheduled_instant']) != due):
        return due, None
    start, finish, last = map(stamp, (r['started_at'], r['finished_at'], j['last_run_at']))
    state = read_json(state_path)
    check = stamp(state['last_check'])
    if (not due <= start <= last <= finish <= now or not start - 1 <= check <= finish
            or state.get('status') != 'ok' or state.get('last_failure_rc') != 0):
        return due, None

    recovery = get_message(RECOVERY)
    fields = trusted_embed(recovery, RECOVERY, 'Hermes patch watchdog recuperado', 3066993)
    if (fields != {'Status': 'Validação dos patches MGS voltou a passar',
                   'Log completo': '`/root/mgs-agent/logs/hermes-mgs-patch-watchdog.log`'}
            or abs(stamp(recovery['timestamp']) - recovered) > 2):
        return due, None
    report = get_message(INFRA)
    fields = trusted_embed(report, INFRA, 'REPORT-INFRA — criada', 3447003)
    if (not fields or NATIVE not in fields.get('Evidência', '') or RECOVERY not in fields.get('Evidência', '')
            or not recovered <= stamp(report['timestamp']) < due or read_job(profiles) != j or read_json(state_path) != state):
        return due, None
    return due, {'kind': KIND, 'native_operation': NATIVE, 'alert_id': ALERT, 'job_id': JOB,
                 'original_execution_id': FAILED_EXECUTION, 'verified_execution_id': r['id'],
                 'scheduled_at': r['scheduled_instant'], 'watchdog_last_check': state['last_check'],
                 'verified_at': finish, 'recovery_notice_get_verified': RECOVERY,
                 'report_infra_get_verified': INFRA}


def observe_dec10(base, profiles, run_root, now, get_message, *, dec16=False):
    """Accept only the exact successor slot plus this occurrence's existing notices."""
    native, alert, original, due_at, kind = (
        (DEC16_NATIVE, DEC16_ALERT, DEC16_FAILED, DEC16_DUE, DEC16_KIND) if dec16 else
        (DEC10_NATIVE, DEC10_ALERT, DEC10_FAILED, DEC10_DUE, DEC10_KIND))
    due = stamp(due_at)
    checkpoint = read_json(run_root / native / 'watchdog-recovery-checkpoint.json')
    expected = {'operation_id': native, 'source_key': NATIVE_SOURCE, 'job_id': JOB,
                'contract_hash': CONTRACT, 'thread_id': THREAD, 'failed_native_execution_id': original,
                'failure_alert_GET_verified': alert,
                'next_native_run_at': due_at, 'authority_author_id': '344196393512075265',
                'state': 'wrapper_recovered_native_verification_pending'}
    if not dec16:
        expected['monitor_alert_GET_verified'] = DEC10_MONITOR_ALERT
    if any(checkpoint.get(k) != v for k, v in expected.items()):
        raise ValueError('Dec 10 watchdog checkpoint mismatch')
    if set(checkpoint['authority_message_ids_GET_verified']) != {'1511525168885797084', '1511525527985328139', '1569193434189668453'}:
        raise ValueError('Dec 10 watchdog authority mismatch')
    retry = checkpoint['wrapper_retry']
    failed, start, recovered, end = map(stamp, (checkpoint['failed_at'], retry['started'], retry['last_check'], retry['finished']))
    if (not failed < start <= recovered <= end < due or retry['rc'] != 0 or retry['tests_passed'] != 742
            or retry['tests_failed'] != 0):
        raise ValueError('Dec 10 wrapper receipt mismatch')
    j = read_job(profiles)
    if not matches_job(j):
        raise ValueError('Dec 10 native job unavailable')
    if now < due:
        if stamp(j['next_run_at']) != due:
            raise ValueError('Dec 10 native slot changed')
        return due, None
    if (j.get('last_status') != 'ok' or j.get('last_delivery_error') or j.get('last_delivery_unverified')
            or stamp(j['last_dispatch']['scheduled_at']) != due):
        return due, None
    cron = profiles / 'zeus' / 'cron'
    with closing(sqlite3.connect(f'file:{cron / "executions.db"}?mode=ro', uri=True, timeout=3)) as db:
        db.row_factory = sqlite3.Row
        first = db.execute('SELECT * FROM executions WHERE job_id=? AND id=?', (JOB, original)).fetchone()
        last = db.execute('SELECT * FROM executions WHERE job_id=? ORDER BY rowid DESC LIMIT 1', (JOB,)).fetchone()
    if (not first or first['source'] != 'builtin' or first['status'] != 'failed'
            or stamp(first['finished_at']) != failed or first['scheduled_instant'] != checkpoint['failed_scheduled_at']
            or not last or last['source'] != 'builtin' or last['status'] != 'completed' or last['handoff_pending']
            or last['delivery_outcome'] != 'suppressed' or stamp(last['scheduled_instant']) != due):
        return due, None
    state_path = base / 'data/hermes-mgs-patch-watchdog-state.json'
    state = read_json(state_path)
    started, finished, last_run, checked = map(stamp, (last['started_at'], last['finished_at'], j['last_run_at'], state['last_check']))
    if (not due <= started <= last_run <= finished <= now or not started - 1 <= checked <= finished
            or state.get('status') != 'ok' or state.get('last_failure_rc') != 0):
        return due, None
    rid, iid = retry['notice_get_verified'], checkpoint['report_infra_get_verified']
    notice, report = get_message(rid), get_message(iid)
    fields = trusted_embed(notice, rid, 'Hermes patch watchdog recuperado', 3066993)
    infra = trusted_embed(report, iid, 'REPORT-INFRA — modificada', 3447003)
    if (fields != {'Status': 'Validação dos patches MGS voltou a passar',
                   'Log completo': '`/root/mgs-agent/logs/hermes-mgs-patch-watchdog.log`'}
            or not abs(stamp(notice['timestamp']) - recovered) <= 15 or not infra
            or native not in infra.get('Evidência', '') or not start <= stamp(report['timestamp']) < due
            or read_job(profiles) != j or read_json(state_path) != state):
        return due, None
    return due, {'kind': kind, 'native_operation': native, 'alert_id': alert,
                 'original_execution_id': original, 'verified_execution_id': last['id'],
                 'scheduled_at': last['scheduled_instant'], 'verified_at': finished,
                 'recovery_notice_get_verified': rid, 'report_infra_get_verified': iid}
