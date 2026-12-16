"""The watchdog recovery uses one native occurrence and existing Discord receipts."""
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sqlite3
import sys

import pytest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'scripts'))
import mgs_automation_supervisor as supervisor
from mgs_automation_continuity import Queue, native_contract_hash
import mgs_hermes_watchdog_continuity as target


def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


@pytest.fixture
def occurrence(tmp_path, monkeypatch):
    due = 1796332869
    cron = tmp_path / 'zeus/cron'
    cron.mkdir(parents=True)
    original = due - 21600
    recovered = original + 800
    job = {'id': target.JOB, 'origin': {'thread_id': target.THREAD}, 'enabled': True, 'state': 'scheduled',
           'schedule': {'kind': 'interval', 'minutes': 360}, 'script': 'hermes-mgs-patch-watchdog.sh',
           'deliver': 'local', 'last_status': 'ok', 'last_run_at': iso(due + 100),
           'last_dispatch': {'scheduled_at': iso(due)}, 'next_run_at': iso(due)}
    contract = native_contract_hash(job)
    monkeypatch.setattr(target, 'CONTRACT', contract)
    (cron / 'jobs.json').write_text(json.dumps({'jobs': [job]}))
    with sqlite3.connect(cron / 'executions.db') as db:
        db.execute('CREATE TABLE executions (id TEXT, job_id TEXT, source TEXT, status TEXT, scheduled_instant TEXT, started_at TEXT, finished_at TEXT, delivery_outcome TEXT, handoff_pending INTEGER)')
        db.executemany('INSERT INTO executions VALUES (?,?,?,?,?,?,?,?,?)', [
            (target.FAILED_EXECUTION, target.JOB, 'builtin', 'failed', iso(original - 124), iso(original - 121), iso(original), 'suppressed', 0),
            ('next-real-id', target.JOB, 'builtin', 'completed', iso(due), iso(due + 10), iso(due + 101), 'suppressed', 0),
        ])
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data/hermes-mgs-patch-watchdog-state.json').write_text(json.dumps({
        'status': 'ok', 'last_failure_rc': 0, 'last_check': iso(due + 99)}))
    (tmp_path / target.NATIVE).mkdir()
    (tmp_path / target.NATIVE / 'watchdog-recovery-checkpoint.json').write_text(json.dumps({
        'operation_id': target.NATIVE, 'source_key': target.NATIVE_SOURCE, 'contract_hash': contract,
        'thread_id': target.THREAD, 'failed_native_execution_id': target.FAILED_EXECUTION,
        'failure_alert_GET_verified': target.ALERT, 'recovery_notice_get_verified': target.RECOVERY,
        'report_infra_get_verified': target.INFRA, 'authority_author_id': '344196393512075265',
        'authority_message_ids_GET_verified': ['1511525168885797084', '1511525527985328139', '1569193434189668453'],
        'state': 'wrapper_recovered_native_verification_pending', 'failed_at': iso(original),
        'next_native_run_at': iso(due), 'retry_at': iso(due),
        'wrapper_retry': {'rc': 0, 'tests_passed': 742, 'tests_failed': 0, 'last_check': iso(recovered)},
    }))

    def notice(mid, title, color, at, fields):
        return {'id': mid, 'channel_id': target.CHANNEL, 'author': {'id': target.BOT, 'bot': True}, 'content': '',
                'timestamp': iso(at), 'embeds': [{'title': title, 'color': color,
                    'fields': [{'name': name, 'value': value} for name, value in fields.items()]}]}
    notices = {
        target.ALERT: notice(target.ALERT, 'Hermes patch watchdog falhou', None, original,
            {'Status': 'Falha na validação dos patches MGS do Hermes', 'Exit code': '`1`'}),
        target.RECOVERY: notice(target.RECOVERY, 'Hermes patch watchdog recuperado', 3066993, recovered,
            {'Status': 'Validação dos patches MGS voltou a passar', 'Log completo': '`/root/mgs-agent/logs/hermes-mgs-patch-watchdog.log`'}),
        target.INFRA: notice(target.INFRA, 'REPORT-INFRA — criada', 3447003, recovered + 90,
            {'Evidência': f'{target.NATIVE}; {target.RECOVERY}'}),
    }
    return due, job, notices, cron


def no_call(*args, **kwargs):
    pytest.fail('unexpected replay, POST or receipt GET')


@pytest.mark.parametrize('dec16', [False, True])
def test_exact_successor_uses_one_existing_notice_without_replay(occurrence, tmp_path, monkeypatch, dec16):
    due, _, notices, cron = occurrence
    native, alert, scope, failed = ((target.DEC16_NATIVE, target.DEC16_ALERT, target.DEC16_SCOPE, target.DEC16_FAILED) if dec16 else
                                    (target.DEC10_NATIVE, target.DEC10_ALERT, target.DEC10_SCOPE, target.DEC10_FAILED))
    alert_key, = (key for key in scope if key != native)
    monkeypatch.setattr(target, 'DEC16_DUE' if dec16 else 'DEC10_DUE', iso(due))
    checkpoint = json.loads((tmp_path / target.NATIVE / 'watchdog-recovery-checkpoint.json').read_text())
    checkpoint.update(operation_id=native, job_id=target.JOB,
                      failed_native_execution_id=failed, failure_alert_GET_verified=alert,
                      monitor_alert_GET_verified=target.DEC10_MONITOR_ALERT, failed_scheduled_at=iso(due-21600-124))
    checkpoint['wrapper_retry'].update(started=iso(due-21000), finished=iso(due-20799), notice_get_verified=target.RECOVERY)
    (tmp_path / native).mkdir()
    (tmp_path / native / 'watchdog-recovery-checkpoint.json').write_text(json.dumps(checkpoint))
    with sqlite3.connect(cron / 'executions.db') as db:
        db.execute('UPDATE executions SET id=? WHERE id=?', (failed, target.FAILED_EXECUTION))
    report = notices[target.INFRA]['embeds'][0]
    report['title'] = 'REPORT-INFRA — modificada'
    report['fields'][0]['value'] = native
    q = Queue(tmp_path / 'dec10-queue.sqlite3')
    sources = {
        native: {'kind': 'native', 'profile': 'zeus', 'job_id': target.JOB,
                 'contract_hash': target.CONTRACT, 'thread_id': target.THREAD},
        alert_key: {'kind': 'alert', 'alert_channel': target.CHANNEL, 'alert_id': alert},
    }
    if not dec16:
        sources[native].update(alert_channel=target.CHANNEL, alert_id=target.DEC10_MONITOR_ALERT)
    for key, source in sources.items():
        row = q.enqueue(scope[key], source, 'test', now=due-2000)
        assert row is not None
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (key, row['key']))
    q.db.commit()
    kwargs = dict(active=lambda _: False, base=tmp_path, profiles=tmp_path, run_root=tmp_path, dec16=dec16)
    observations = {}
    supervisor.reconcile_watchdog_dec10(q, observations, no_call, now=due-1, **kwargs)
    assert not observations and all(r['state']=='verifying' and r['due']==due for r in q.open())
    assert not supervisor.completion_scope_matches(sources[native], {'target':target.NATIVE_SOURCE}, operation=native)
    supervisor.reconcile_watchdog_dec10(q, observations, lambda _: {}, now=due+110, **kwargs)
    assert not observations
    supervisor.reconcile_watchdog_dec10(q, observations, notices.__getitem__, now=due+110, **kwargs)
    assert len(observations)==2
    assert supervisor.drive(q, observations, no_call, lambda: False, lambda _: False,
                            lambda row,text: supervisor.notify_result(q,row,text,no_call) if row['key']==alert_key else None,
                            now=due+110)==0
    assert not q.open()
    q.close()


def test_no_probe_before_slot_and_exact_success(occurrence, tmp_path):
    due, _, notices, _ = occurrence
    assert target.observe(tmp_path, tmp_path, tmp_path, due - 1, no_call) == (due, None)
    _, receipt = target.observe(tmp_path, tmp_path, tmp_path, due + 110, notices.__getitem__)
    assert receipt['verified_execution_id'] == 'next-real-id'
    assert receipt['recovery_notice_get_verified'] == target.RECOVERY
    assert receipt['report_infra_get_verified'] == target.INFRA


@pytest.mark.parametrize('changes', [{'last_status':'error'}, {'state':'paused'}, {'enabled':False},
                                    {'fire_claim':{'id':'active'}}, {'schedule':{'kind':'interval','minutes':1}},
                                    {'last_dispatch':{'scheduled_at':iso(1796339999)}}, {'last_delivery_unverified':True}])
def test_no_replay_or_close_on_scope_drift_or_new_activity(occurrence, tmp_path, changes):
    due, job, _, cron = occurrence
    (cron / 'jobs.json').write_text(json.dumps({'jobs': [{**job, **changes}]}))
    assert target.observe(tmp_path, tmp_path, tmp_path, due + 110, no_call) == (due, None)


def test_scheduler_green_alone_and_bad_delivery_are_insufficient(occurrence, tmp_path):
    due, _, notices, cron = occurrence
    for changed in ({'id':'different'}, {'author':{'id':'other', 'bot':True}}, {'content':'not empty'}):
        wrong = copy.deepcopy(notices)
        wrong[target.RECOVERY].update(changed)
        assert target.observe(tmp_path, tmp_path, tmp_path, due + 110, wrong.__getitem__) == (due, None)
    assert target.observe(tmp_path, tmp_path, tmp_path, due + 110, lambda _: {}) == (due, None)
    with sqlite3.connect(cron / 'executions.db') as db:
        db.execute('UPDATE executions SET scheduled_instant=? WHERE id=?', (iso(due+1), 'next-real-id'))
    assert target.observe(tmp_path, tmp_path, tmp_path, due + 110, no_call) == (due, None)


def seed(q, now):
    for key, source_key in target.SCOPE.items():
        source = ({'kind':'native', 'profile':'zeus', 'job_id':target.JOB, 'contract_hash':target.CONTRACT,
                   'thread_id':target.THREAD} if key == target.NATIVE else
                  {'kind':'alert', 'profile':'zeus', 'alert_channel':target.CHANNEL, 'alert_id':target.ALERT})
        row = q.enqueue(source_key, source, 'fixture', now=now)
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (key, row['key']))


def test_scope_holds_both_and_does_not_touch_a_current_owner(occurrence, tmp_path):
    due, _, _, _ = occurrence
    q = Queue(tmp_path / 'queue.sqlite3')
    seed(q, due - 8000)
    arguments = dict(now=due-5000, base=tmp_path, profiles=tmp_path, run_root=tmp_path)
    q.claim('supervisor:fixture', now=due-7900)
    supervisor.reconcile_watchdog(q, {}, no_call, active=lambda _: False, **arguments)
    assert q.get(target.NATIVE)['owner'] == 'supervisor:fixture'
    assert q.get(target.ALERT_REQUEST)['state'] == 'queued'
    q.defer(target.NATIVE, 'blocked_decision', 'human gate', now=due-7000)
    supervisor.reconcile_watchdog(q, {}, no_call, active=lambda _: False, **arguments)
    assert q.get(target.NATIVE)['state'] == 'blocked_decision'
    assert q.get(target.ALERT_REQUEST)['state'] == 'queued'
    q.defer(target.NATIVE, 'retry_scheduled', 'fixture', now=due-6000, delay=8000)
    supervisor.reconcile_watchdog(q, {}, no_call, active=lambda _: False, **arguments)
    assert q.get(target.NATIVE)['due'] == due + 2000  # existing longer cooldown
    assert q.get(target.ALERT_REQUEST)['due'] == due
    assert q.get(target.ALERT_REQUEST)['state'] == 'verifying'
    q.close()


@pytest.mark.parametrize('gate', ['explicit_decision', 'wrong_message', 'wrong_time', 'active_native', 'paused', 'different_slot'])
def test_false_historical_hold_requires_exact_readback_and_preserves_other_gates(occurrence, tmp_path, gate):
    due, job, notices, cron = occurrence
    q = Queue(tmp_path / 'queue.sqlite3')
    seed(q, due - 8000)
    alert = copy.deepcopy(notices[target.ALERT])
    reason = 'explicit_decision' if gate == 'explicit_decision' else 'historical_scope_review'
    q.defer(target.ALERT_REQUEST, 'blocked_decision', reason, now=due-7900, delay=86400)
    if gate == 'wrong_message':
        alert['author']['id'] = 'other'
    if gate == 'wrong_time':
        alert['timestamp'] = iso(due - 21610)
    if gate == 'paused':
        (cron / 'jobs.json').write_text(json.dumps({'jobs': [{**job, 'state': 'paused'}]}))
    if gate == 'different_slot':
        (cron / 'jobs.json').write_text(json.dumps({'jobs': [{**job, 'next_run_at': iso(due+1)}]}))
    supervisor.reconcile_watchdog(q, {}, no_call, now=due-5000, base=tmp_path, profiles=tmp_path,
        run_root=tmp_path, failure_message=alert, active=lambda source: gate=='active_native' and 'job_id' in source)
    assert q.get(target.ALERT_REQUEST)['cause'] == reason
    assert q.get(target.ALERT_REQUEST)['state'] == 'blocked_decision'
    assert q.get(target.NATIVE)['state'] == 'queued'
    q.close()


@pytest.mark.parametrize('held', [False, True])
def test_existing_supervisor_entrypoint_verifies_same_alert_without_a_second_post(occurrence, tmp_path, monkeypatch, held):
    due, _, messages, _ = occurrence
    path = tmp_path / 'queue.sqlite3'
    q = Queue(path)
    seed(q, due-8000)
    if held:
        q.defer(target.ALERT_REQUEST, 'blocked_decision', 'historical_scope_review', now=due-7900, delay=86400)
    q.close()
    obs = {'status':'OK', 'verified':True, 'target':target.NATIVE_SOURCE, 'at':due,
           'source':{'contract_hash':target.CONTRACT}, 'receipt':'coarse scheduler green'}
    assert not supervisor.completion_scope_matches(obs['source'], obs, operation=target.NATIVE)
    spec = importlib.util.spec_from_file_location('watchdog_resolver_fixture', BASE / 'scripts/alerts-infra-failed-alert-resolver.py')
    assert spec and spec.loader
    resolver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(resolver)
    messages[target.ALERT]['content'] = 'Hermes patch watchdog falhou'
    legacy = {'last_seen_id':target.ALERT, 'processed':{target.ALERT:{
        'status':'continuity_owned', 'continuity_key':target.ALERT_REQUEST}}}
    monkeypatch.setattr(supervisor, 'collect', lambda: ({target.NATIVE_SOURCE:obs}, []))
    monkeypatch.setattr(supervisor, 'Queue', lambda: Queue(path))
    monkeypatch.setattr(supervisor, 'original_active', lambda _: False)
    monkeypatch.setattr(supervisor, 'run_worker', no_call)
    now = due - 5000
    monkeypatch.setattr(supervisor.time, 'time', lambda: now)
    reconcile = supervisor.reconcile_watchdog
    monkeypatch.setattr(supervisor, 'reconcile_watchdog', lambda *a, **kw: reconcile(*a, **kw,
        base=tmp_path, profiles=tmp_path, run_root=tmp_path))
    monkeypatch.setattr(resolver, 'load_token', lambda: 'fixture')
    monkeypatch.setattr(resolver, 'load_state', lambda: legacy)
    monkeypatch.setattr(resolver, 'save_state', lambda _: None)
    monkeypatch.setattr(resolver, 'fetch_messages', lambda *a, **kw: [])
    monkeypatch.setattr(resolver, 'discord_api', lambda token, method, path: (200, messages[path.rsplit('/',1)[-1]]))
    monkeypatch.setattr(sys, 'argv', ['fixture'])
    import mgs_alert_transport as transport
    sent = []
    monkeypatch.setattr(transport, 'post_verified', lambda *args, **kw: sent.append(kw['channel']) or 'native-delivery-fixture')
    assert supervisor.main(resolver) == 0
    assert sent == []
    with sqlite3.connect(path) as check:
        assert check.execute('SELECT DISTINCT state,due FROM requests').fetchall() == [('verifying', due)]
    now = due + 110
    assert supervisor.main(resolver) == 0
    assert sent == [target.THREAD]
    assert legacy['processed'][target.ALERT]['status'] == 'done'
    with sqlite3.connect(path) as check:
        verified = check.execute('SELECT state,evidence FROM requests').fetchall()
    assert len(verified) == 2
    for state, evidence in verified:
        assert state == 'completed_validated'
        assert json.loads(evidence)['receipt']['verified_execution_id'] == 'next-real-id'
