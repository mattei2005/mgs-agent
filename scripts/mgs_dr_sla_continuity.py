"""Read-only recovery proof for frozen current DR SLA alerts.

This is not evidence for the missed 04:15 snapshot. No backup, notice or
scheduler operation is executed here.
"""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
import re
from zoneinfo import ZoneInfo

from mgs_automation_continuity import native_contract_hash
from mgs_dr_recovery_continuity import ACK_PARENT, drive_reader

KEY = '6da6b24dcacafb0b7946a945'
ALERT = '1578169016839573655'
SOURCE = 'alert:' + ALERT
CHANNEL = '1498132022634483894'
BOT = '1496296175014252634'
KIND = 'dr_current_sla_recovered'
ISSUE = 'backup completo atrasado'
ALERT_AT = '2026-12-03T22:00:14.577000+00:00'
NEXT_SLOT = '2026-12-04T04:15:00-05:00'
COMBINED_KEY = 'b0c09ef5a2700d3e2322990a'
COMBINED_ALERT = '1584691993966149686'
COMBINED_SOURCE = 'alert:' + COMBINED_ALERT
COMBINED_AT = '2026-12-21T22:00:13.515000+00:00'
COMBINED_ISSUES = 'backup completo atrasado; restore test vencido; restore test mais recente falhou'
COMBINED_LAST_TEST = 'FAIL · 2026-12-20T11:10:22.278323+00:00'
RESTORE_ONLY_KEY = 'ad108b60aa602da66e555416'
RESTORE_ONLY_ALERT = '1585235583616417933'
RESTORE_ONLY_AT = '2026-12-23T10:00:15.387000+00:00'
RESTORE_ONLY_ISSUES = 'restore test vencido; restore test mais recente falhou'
DEC27_KEY = 'd7a26e009ad5d3ae8013d682'
DEC27_ALERT = '1586866325739929702'
DEC27_AT = '2026-12-27T22:00:14.607000+00:00'
DEC27_LAST_TEST = 'FAIL · 2026-12-27T10:45:12.780306+00:00'
ALERT_CONTRACTS = {
    KEY: (ALERT, ALERT_AT, ISSUE, None),
    COMBINED_KEY: (COMBINED_ALERT, COMBINED_AT, COMBINED_ISSUES, COMBINED_LAST_TEST),
    RESTORE_ONLY_KEY: (RESTORE_ONLY_ALERT, RESTORE_ONLY_AT, RESTORE_ONLY_ISSUES, COMBINED_LAST_TEST),
    DEC27_KEY: (DEC27_ALERT, DEC27_AT, COMBINED_ISSUES, DEC27_LAST_TEST),
}
ALERT_TO_KEY = {contract[0]: key for key, contract in ALERT_CONTRACTS.items()}
FULL = 'f0222c3bfcf0'
SLA = '453bfdd275b0'
RESTORE = '940e9827b1ac'
RESTORE_CONTRACT = '39007c90f079fc6bcc52bf0add93d50d42de8d69a0c5b4b1fba460805b8fce35'
CONTRACTS = {
    FULL: 'c6127586210aaa2a260e37101c838afc2177211756b2f35b7b9ace9c074a3498',
    SLA: '63aafd2897ad58ec425d6a7e078bb5f1b75056525d4b6377cc846b065ea810cc',
}


def stamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError('timestamp timezone required')
    return parsed


def identity(row, message):
    if not row or row['key'] not in ALERT_CONTRACTS:
        return False
    alert, alert_at, issues, last_test = ALERT_CONTRACTS[row['key']]
    if row['source_key'] != 'alert:' + alert:
        return False
    source = json.loads(row['source'])
    embeds = message.get('embeds') or []
    return (source.get('alert_id') == alert and source.get('alert_channel') == CHANNEL
            and source.get('kind') == 'alert' and source.get('profile') == 'zeus'
            and message.get('id') == alert and message.get('channel_id') == CHANNEL
            and message.get('author', {}).get('id') == BOT
            and message.get('timestamp') == alert_at and len(embeds) == 1
            and embeds[0].get('title') == 'Backups MGS — verificação com falha'
            and embeds[0].get('color') == 15158332
            and [f['value'] for f in embeds[0].get('fields', []) if f.get('name') == 'Estado'] == [issues]
            and (last_test is None or [f['value'] for f in embeds[0].get('fields', [])
                                      if f.get('name') == 'Último teste'] == [last_test]))


def jobs_at(profile, combined=False):
    contracts = CONTRACTS | ({RESTORE: RESTORE_CONTRACT} if combined else {})
    jobs = json.loads((profile/'cron/jobs.json').read_text())['jobs']
    matches = [j for j in jobs if j.get('id') in contracts]
    if len(matches) != len(contracts) or {j['id'] for j in matches} != set(contracts):
        raise ValueError('native jobs not unique')
    for j in matches:
        if (j.get('enabled') is not True or j.get('state') != 'scheduled' or j.get('fire_claim')
                or j.get('no_agent') is not True or native_contract_hash(j) != contracts[j['id']]):
            raise ValueError('native job disabled, active or changed')
    return {j['id']: j for j in matches}


def loader(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError('canonical module unavailable')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def native_output(profile, job, finished):
    output = profile/'cron/output'/job/(finished.astimezone(ZoneInfo('America/New_York')).strftime('%Y-%m-%d_%H-%M-%S')+'.md')
    header, sep, stdout = output.read_text().partition('\n---\n')
    if not sep or f'**Job ID:** {job}' not in header or '**Mode:** no_agent (script)' not in header:
        raise ValueError('native output not bound to job')
    return json.loads(stdout)


def native_wait(job, now, *, max_days, grace_minutes):
    slot = stamp(job['next_run_at']).timestamp()
    if now < slot <= now + max_days * 86400:
        return slot + grace_minutes * 60
    return None


def restore_proof(state, job, profile, after):
    receipt = state['last_restore_test']
    attempt = state['last_restore_attempt']
    keys = ('remote_file_id', 'status', 'tested_at_utc')
    tested = stamp(receipt['tested_at_utc'])
    finished = stamp(job['last_run_at'])
    name = re.fullmatch(r'mgs-dr-(?:daily|weekly|monthly)-([0-9]{8}T[0-9]{6}Z)\.zip\.gpg', receipt['remote_name'])
    captured = (datetime.strptime(name[1], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc) if name else None)
    if (job['last_status'] != 'ok' or not after < stamp(job['last_dispatch']['scheduled_at']) <= tested <= finished
            or not captured or not after < captured < tested
            or any(receipt[k] != attempt[k] for k in keys)
            or (receipt['status'], receipt['bundle_mode'], receipt['knowledge_validation']) != ('PASS', 'full', 'PASS')
            or receipt.get('isolated_only') is not True or receipt.get('finance_postgresql_archive_list') != 'PASS'
            or native_output(profile, RESTORE, finished) != receipt):
        raise ValueError('no matching new isolated native restore')
    return receipt, finished


def read_gate(row, message, *, base, profile, get_notice, active, now,
              make_drive=drive_reader, load=loader):
    """Return (verified observation, wait-until) for the exact frozen alert."""
    try:
        if not identity(row, message) or row['owner'] or row['state'] == 'running':
            return None, None
        if row['state'] in ('blocked_decision', 'waiting_human', 'completed_validated', 'cancelled_owner'):
            return None, None
        key = row['key']
        alert, alert_at, _, last_test = ALERT_CONTRACTS[key]
        needs_restore = last_test is not None
        tracked_jobs = (*CONTRACTS, RESTORE) if needs_restore else CONTRACTS
        if any(active({'kind': 'native', 'profile': 'zeus', 'job_id': j}) for j in tracked_jobs):
            return None, None
        jobs = jobs_at(profile, needs_restore)
        full_job, sla_job = jobs[FULL], jobs[SLA]
        failed_at = stamp(alert_at)
        native_slot = stamp(full_job['last_dispatch']['scheduled_at'])
        may_wait = (not row['needs_reconciliation'] and row['state'] in ('queued', 'retry_scheduled', 'verifying'))
        if key == RESTORE_ONLY_KEY:
            # The full cycle was already healthy when this alert fired. Watch
            # the unchanged weekly slot instead of dispatching a fresh backup.
            restore_job = jobs[RESTORE]
            if (stamp(restore_job['last_dispatch']['scheduled_at']) <= failed_at
                    or restore_job['last_status'] != 'ok'):
                return None, native_wait(restore_job, now, max_days=7, grace_minutes=90) if may_wait else None
        if needs_restore and (native_slot <= failed_at or full_job['last_status'] != 'ok'):
            return None, native_wait(full_job, now, max_days=1, grace_minutes=80) if may_wait else None
        if native_slot <= failed_at:
            if (full_job['next_run_at'] == NEXT_SLOT and may_wait
                    and now < stamp(NEXT_SLOT).timestamp()):
                # Allow the configured full runner and next SLA tick to finish.
                return None, (stamp(NEXT_SLOT) + timedelta(minutes=80)).timestamp()
            return None, None
        if full_job['last_status'] != 'ok' or sla_job['last_status'] != 'ok':
            return None, None
        full_finished = stamp(full_job['last_run_at'])
        check_finished = stamp(sla_job['last_run_at'])
        if not native_slot < full_finished < check_finished or check_finished.timestamp() > now:
            return None, None
        if needs_restore:
            restore_job = jobs[RESTORE]
            if (stamp(restore_job['last_dispatch']['scheduled_at']) <= failed_at
                    or restore_job['last_status'] != 'ok'):
                return None, native_wait(restore_job, now, max_days=7, grace_minutes=90) if may_wait else None
        monitor = load(base/'scripts/mgs-offsite-backup.py', 'dr_sla_canonical_monitor')
        config = monitor.load_config()
        state = monitor.state_load(config)
        restore = None
        notice_after = full_finished
        if needs_restore:
            restore, notice_after = restore_proof(state, jobs[RESTORE], profile, failed_at)
            if not notice_after < check_finished:
                return None, None
        sla_path = base/'data/mgs-dr-sla-alert-state.json'
        sla_state = json.loads(sla_path.read_text())
        checked_at = stamp(sla_state['last_check_at'])
        mid = sla_state['last_message_id']
        if (sla_state.get('active') is not False or sla_state.get('issues') != []
                or sla_state.get('pending_delivery') or sla_state.get('pending_transition')
                or not re.fullmatch(r'[0-9]{17,20}', mid) or mid == alert
                or not full_finished < checked_at <= check_finished):
            return None, None
        if monitor.monitor() != (True, []):
            return None, None
        result = state['last_success']['full']
        finished = stamp(result['created_at_utc'])
        if not native_slot <= finished <= full_finished:
            return None, None
        fid, ack = result['remote_file_id'], result['archive_native_ack']
        size, sha, md5 = result['remote_size_bytes'], result['encrypted_sha256'], result['encrypted_md5']
        if (result.get('status') != 'PASS' or result.get('mode') != 'full'
                or result.get('tier') not in ('daily', 'weekly', 'monthly')
                or result.get('archive_sha256_stream_verified') is not True
                or result.get('retention_trashed_count') != 0 or result.get('retention_applied') is not False
                or type(size) is not int or size <= 0):
            return None, None
        emitted = native_output(profile, FULL, full_finished)
        if any(emitted.get(k) != result[k] for k in ('status', 'mode', 'tier', 'remote_file_id', 'remote_name', 'remote_size_bytes', 'duration_seconds', 'retention_trashed_count', 'retention_applied')):
            return None, None
        expected_event = {'event': 'backup_success', 'mode': 'full', 'tier': result['tier'],
                          'remote_file_id': fid, 'size_bytes': size, 'sha256': sha}
        events = []
        with (base/'logs/mgs-offsite-backup.jsonl').open() as log:
            for line in log:
                if fid in line:
                    event = json.loads(line)
                    if event.get('remote_file_id') == fid and event.get('event') == 'backup_success':
                        events.append(event)
        if (len(events) != 1 or any(events[0].get(k) != v for k, v in expected_event.items())
                or not finished <= stamp(events[0]['ts_utc']) <= full_finished):
            return None, None
        notice = get_notice(mid)
        adapter = load(base/'scripts/mgs-dr-sla-alert.py', 'dr_sla_canonical_delivery')
        embed = adapter.payload(True, [], state)['embeds'][0]
        embeds = notice.get('embeds') or []
        if (notice.get('id') != mid or notice.get('channel_id') != CHANNEL
                or notice.get('author', {}).get('id') != BOT or notice.get('content') != ''
                or notice.get('mentions') != [] or notice.get('mention_roles') != [] or notice.get('mention_everyone') is not False
                or len(embeds) != 1 or any(embeds[0].get(k) != embed[k] for k in ('title', 'color', 'fields'))
                or not notice_after < stamp(notice['timestamp']) <= checked_at):
            return None, None
        reader = make_drive()
        archive, ack_meta, ack_body = reader(fid), reader(ack['file_id']), reader(ack['file_id'], True)
        expected_archive = {'id': fid, 'name': result['remote_name'], 'parents': [result['tier_folder_id']],
                            'size': str(size), 'md5Checksum': md5, 'sha256Checksum': sha, 'trashed': False}
        expected_ack = {'schema': 'mgs.backup.direct.archive.ack.v1', 'status': 'verified', 'tier': result['tier'],
                        'file_id': fid, 'parent_id': result['tier_folder_id'], 'archive_root_id': result['archive_root_id'],
                        'size': str(size), 'md5': md5, 'sha256': sha, 'canonical_sa_upload': True,
                        'independent_sa_stream_verified': True, 'archive_trash_enabled': False}
        if (any(archive.get(k) != v for k, v in expected_archive.items())
                or ack_meta.get('id') != ack['file_id'] or ack_meta.get('trashed') is not False
                or ack_meta.get('parents') != [ACK_PARENT] or ack_meta.get('sha256Checksum') != ack['sha256']
                or ack_meta.get('properties', {}).get('mgsArchiveType') != 'backup_direct_ack'
                or any(ack_body.get(k) != v for k, v in expected_ack.items())):
            return None, None
        if restore:
            restored_id = restore['remote_file_id']
            restored = archive if restored_id == fid else reader(restored_id)
            if (any(restored.get(k) != v for k, v in {'id': restored_id, 'name': restore['remote_name'],
                    'trashed': False, 'size': str(restore['remote_size_bytes']), 'sha256Checksum': restore['download_sha256']}.items())):
                return None, None
        final_state = monitor.state_load(config)
        if (jobs_at(profile, needs_restore) != jobs or json.loads(sla_path.read_text()) != sla_state
                or final_state['last_success']['full'] != result or monitor.monitor() != (True, [])
                or (restore and any(final_state.get(k) != state.get(k) for k in ('last_restore_test', 'last_restore_attempt')))
                or any(active({'kind': 'native', 'profile': 'zeus', 'job_id': j}) for j in tracked_jobs)):
            return None, None
        receipt = {'kind': KIND, 'operation': key, 'alert_id': alert,
                   'native_full_slot': native_slot.isoformat(), 'archive_id': fid, 'ack_id': ack['file_id'],
                   'archive_and_ack_get_verified': True, 'recovery_notice_get_verified': mid,
                   'historical_snapshot_recovered': False}
        if restore:
            receipt.update(restore_archive_id=restore['remote_file_id'], restore_tested_at=restore['tested_at_utc'],
                           native_isolated_restore_and_archive_get_verified=True)
        return {'status': 'OK', 'verified': True, 'target': row['source_key'], 'at': check_finished.timestamp(), 'receipt': receipt}, None
    except (AttributeError, KeyError, OSError, RuntimeError, TypeError, ValueError):
        return None, None  # Unknown remains pending; no default green or replay.


def qualifies(observation, *, combined=False, operation=None):
    key = operation or (COMBINED_KEY if combined else KEY)
    if key not in ALERT_CONTRACTS:
        return False
    alert, _, _, last_test = ALERT_CONTRACTS[key]
    receipt = observation.get('receipt')
    return (observation.get('target') == 'alert:' + alert and isinstance(receipt, dict)
            and receipt.get('kind') == KIND and receipt.get('operation') == key
            and receipt.get('alert_id') == alert and bool(receipt.get('archive_id')) and bool(receipt.get('ack_id'))
            and receipt.get('archive_and_ack_get_verified') is True
            and bool(receipt.get('recovery_notice_get_verified'))
            and receipt.get('historical_snapshot_recovered') is False
            and (last_test is None or (bool(receipt.get('restore_archive_id')) and bool(receipt.get('restore_tested_at'))
                                      and receipt.get('native_isolated_restore_and_archive_get_verified') is True)))
