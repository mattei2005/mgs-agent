from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts import mgs_automation_supervisor as supervisor

dr = supervisor.dr_recovery
Queue = supervisor.Queue


class DRContentionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.profile = self.base / 'zeus'
        self.output = self.profile / 'cron/output' / dr.JOB
        self.output.mkdir(parents=True)
        self.failure = self.output / dr.CONTENTION_FAILURE_OUTPUT
        self.failure.write_text('preserved fixture failure')
        old = patch.object(dr, 'CONTENTION_FAILURE_SHA', hashlib.sha256(self.failure.read_bytes()).hexdigest())
        old.start()
        self.addCleanup(old.stop)
        for module in (dr, supervisor):
            contract = patch.object(module, 'native_contract_hash', return_value=dr.CONTRACT)
            contract.start()
            self.addCleanup(contract.stop)
        self.source = {'kind': 'native', 'profile': 'zeus', 'job_id': dr.JOB,
                       'thread_id': dr.THREAD, 'contract_hash': dr.CONTRACT}
        self.job = {'id': dr.JOB, 'enabled': True, 'no_agent': True, 'state': 'scheduled', 'last_status': 'ok',
                    'last_run_at': '2026-12-18T05:33:12-05:00', 'last_dispatch': {
                        'scheduled_at': dr.CONTENTION_NEXT, 'dispatched_at': '2026-12-18T05:23:06-05:00'}}
        self.jobs = self.profile / 'cron/jobs.json'
        self.jobs.write_text(json.dumps({'jobs': [self.job]}))
        self.result = {'status': 'PASS', 'mode': 'quick', 'tier': 'hourly', 'retention_applied': False,
                       'retention_trashed_count': 0, 'remote_file_id': 'archive', 'remote_name': 'fixture.gpg',
                       'remote_size_bytes': 321, 'duration_seconds': 603, 'created_at_utc': '2026-12-18T10:33:09+00:00',
                       'archive_sha256_stream_verified': True, 'tier_folder_id': dr.PARENT,
                       'archive_root_id': 'root', 'encrypted_sha256': 'sha', 'encrypted_md5': 'md5',
                       'archive_native_ack': {'file_id': 'ack', 'sha256': 'acksha'}}
        state = self.base / 'data/mgs-offsite-backup-state.json'
        state.parent.mkdir()
        state.write_text(json.dumps({'last_success': {'quick': self.result}}))
        (self.output / '2026-12-18_05-33-12.md').write_text(
            f'**Job ID:** {dr.JOB}\n**Mode:** no_agent (script)\n---\n' + json.dumps(self.result))
        self.ack = {'schema': 'mgs.backup.direct.archive.ack.v1', 'status': 'verified', 'tier': 'hourly',
                    'file_id': 'archive', 'parent_id': dr.PARENT, 'archive_root_id': 'root', 'size': '321',
                    'md5': 'md5', 'sha256': 'sha', 'canonical_sa_upload': True,
                    'independent_sa_stream_verified': True, 'archive_trash_enabled': False}

    def get(self, file_id, media=False):
        if file_id == 'ack':
            return self.ack if media else {'id': 'ack', 'parents': [dr.ACK_PARENT], 'trashed': False,
                                           'sha256Checksum': 'acksha', 'properties': {'mgsArchiveType': 'backup_direct_ack'}}
        self.assertEqual(file_id, 'archive')
        return {'id': 'archive', 'name': 'fixture.gpg', 'size': '321', 'parents': [dr.PARENT], 'trashed': False,
                'md5Checksum': 'md5', 'sha256Checksum': 'sha'}

    def queue(self):
        q = Queue(self.base / 'test.sqlite3')
        self.addCleanup(q.close)
        at = datetime.fromisoformat(dr.CONTENTION_SLOT).timestamp()
        row = q.enqueue(dr.CONTENTION_SOURCE, self.source, 'fixture', now=at)
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (dr.CONTENTION_KEY, row['key']))
        return q

    def row(self, q, key=dr.CONTENTION_KEY):
        row = q.get(key)
        assert row is not None
        return row

    def test_only_native_validated_archive_closes_current_protection(self):
        q = self.queue()
        now = datetime.fromisoformat('2026-12-18T05:37:00-05:00').timestamp()
        generic = {dr.CONTENTION_SOURCE: {'status': 'OK', 'verified': True, 'at': now, 'source': self.source,
                                        'target': dr.CONTENTION_SOURCE, 'receipt': 'scheduler green'}}
        runner = Mock(side_effect=AssertionError('do not replay producer'))
        notice = Mock()
        supervisor.drive(q, generic, runner, lambda: False, lambda _: False, notice, now=now, max_jobs=0)
        self.assertEqual(self.row(q)['state'], 'queued')
        supervisor.reconcile_dr_contention(q, generic, base=self.base, profiles=self.base, now=now,
                                           active=lambda _: False, readback=lambda job, profile, **kw:
                                           dr.contention_success(job, profile, reader=self.get, **kw))
        supervisor.drive(q, generic, runner, lambda: False, lambda _: False, notice, now=now, max_jobs=1)
        row = self.row(q)
        self.assertEqual(row['state'], 'completed_validated')
        self.assertIs(json.loads(row['evidence'])['receipt']['historical_snapshot_recovered'], False)
        notice.assert_called_once()
        self.assertIn('não foi gravado e não foi recriado', notice.call_args.args[1])
        runner.assert_not_called()

    def test_early_tick_keeps_same_request_read_only_and_preserves_human_gate(self):
        q = self.queue()
        now = datetime.fromisoformat('2026-12-18T05:07:00-05:00').timestamp()
        obs = {}

        def reconcile():
            supervisor.reconcile_dr_contention(q, obs, base=self.base, profiles=self.base, now=now,
                                               active=lambda _: False, readback=lambda *a, **k: None)

        reconcile()
        row = self.row(q)
        self.assertEqual(row['state'], 'verifying')
        self.assertGreater(row['due'], now)
        q.defer(dr.CONTENTION_KEY, 'blocked_decision', 'fixture human gate', now=now)
        reconcile()
        self.assertEqual(self.row(q)['state'], 'blocked_decision')
        self.assertFalse(obs)

    def test_old_or_claimed_slot_and_mismatching_ack_are_rejected(self):
        read = Mock(side_effect=self.get)
        old = dict(self.job, last_dispatch={'scheduled_at': dr.CONTENTION_SLOT,
                                           'dispatched_at': '2026-12-18T04:23:06-05:00'})
        for job in (old, dict(self.job, fire_claim={'active': True}), dict(self.job, enabled=False)):
            self.assertIsNone(dr.contention_success(job, self.profile, base=self.base, reader=read))
        read.assert_not_called()
        self.ack['file_id'] = 'other'
        self.assertIsNone(dr.contention_success(self.job, self.profile, base=self.base, reader=read))

    def interrupted_fixture(self):
        self.job.update(deliver='local', last_run_at='2026-12-29T19:42:22.110000-05:00',
                        last_dispatch={'scheduled_at': dr.INTERRUPTED_NEXT,
                                       'dispatched_at': '2026-12-29T19:23:09-05:00'})
        self.jobs.write_text(json.dumps({'jobs': [self.job]}))
        self.result['created_at_utc'] = '2026-12-30T00:42:14+00:00'
        (self.base / 'data/mgs-offsite-backup-state.json').write_text(json.dumps({'last_success': {'quick': self.result}}))
        (self.output / '2026-12-29_19-42-22.md').write_text(
            f'**Job ID:** {dr.JOB}\n**Mode:** no_agent (script)\n---\n' + json.dumps(self.result))
        self.executions = self.profile / 'cron/executions.db'
        with sqlite3.connect(self.executions) as db:
            db.execute('''CREATE TABLE executions(id, job_id, source, status, error, delivery_outcome,
                          handoff_pending, scheduled_instant, started_at, finished_at)''')
            db.executemany('INSERT INTO executions VALUES (?,?,?,?,?,?,?,?,?,?)', [
                (dr.INTERRUPTED_EXECUTION, dr.JOB, 'builtin', 'unknown', 'worker exited with status -15',
                 None, 0, '2026-12-29T23:23:00+00:00', '2026-12-29T18:23:10-05:00', '2026-12-29T18:28:16-05:00'),
                ('next-native', dr.JOB, 'builtin', 'completed', None, 'suppressed', 0,
                 '2026-12-30T00:23:00+00:00', '2026-12-29T19:23:11-05:00', '2026-12-29T19:42:22.133538-05:00'),
            ])
        self.source.update(alert_id=dr.INTERRUPTED_ALERT, alert_channel=dr.CHANNEL)
        q = Queue(self.base / 'interrupted.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue(dr.CONTENTION_SOURCE, self.source, 'fixture',
                        now=datetime.fromisoformat('2026-12-29T18:32:06-05:00').timestamp())
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (dr.INTERRUPTED_KEY, row['key']))
        return q

    def test_shutdown_requires_canonical_success_and_get_before_supervisor_notice(self):
        q = self.interrupted_fixture()
        now = datetime.fromisoformat('2026-12-29T19:47:00-05:00').timestamp()
        generic = {dr.CONTENTION_SOURCE: {'status': 'OK', 'verified': True, 'at': now,
                                          'target': dr.CONTENTION_SOURCE, 'receipt': 'scheduler green'}}
        runner = Mock(side_effect=AssertionError('must not replay backup'))
        notice = Mock()
        self.assertFalse(supervisor.completion_scope_matches(self.source, generic[dr.CONTENTION_SOURCE],
                                                            alert_id=dr.INTERRUPTED_ALERT))
        supervisor.drive(q, generic, runner, lambda: False, lambda _: False, notice, now=now, max_jobs=0)
        self.assertEqual(self.row(q, dr.INTERRUPTED_KEY)['state'], 'queued')
        reader = Mock(side_effect=self.get)
        supervisor.reconcile_dr_interrupted(q, generic, profiles=self.base, base=self.base, now=now,
                                            active=lambda _: False, readback=lambda job, profile, **kw:
                                            dr.interrupted_success(job, profile, reader=reader, **kw))
        self.assertEqual(reader.call_count, 3)
        supervisor.drive(q, generic, runner, lambda: False, lambda _: False, notice, now=now, max_jobs=1)
        row = self.row(q, dr.INTERRUPTED_KEY)
        self.assertEqual(row['state'], 'completed_validated')
        self.assertEqual(json.loads(row['evidence'])['receipt']['verified_execution'], 'next-native')
        notice.assert_called_once()
        self.assertIn('não foi gravado e não foi recriado', notice.call_args.args[1])
        runner.assert_not_called()

    def test_shutdown_pending_keeps_existing_row_and_does_not_claim_before_native_window(self):
        q = self.interrupted_fixture()
        prior = dict(self.job, last_status='error', last_dispatch={'scheduled_at': dr.INTERRUPTED_SLOT})
        self.jobs.write_text(json.dumps({'jobs': [prior]}))
        now = datetime.fromisoformat('2026-12-29T18:42:00-05:00').timestamp()
        def reconcile():
            supervisor.reconcile_dr_interrupted(q, {}, profiles=self.base, base=self.base,
                                                now=now, active=lambda _: False)
        reconcile()
        row = self.row(q, dr.INTERRUPTED_KEY)
        self.assertEqual((row['state'], row['attempts']), ('verifying', 0))
        self.assertGreater(row['due'], datetime.fromisoformat(dr.INTERRUPTED_NEXT).timestamp())
        runner = Mock(return_value='Pendente: ainda falta o GET.')
        supervisor.drive(q, {}, runner, lambda: False, lambda _: False, Mock(), now=now, max_jobs=1)
        runner.assert_not_called()
        supervisor.drive(q, {}, runner, lambda: False, lambda _: False, Mock(), now=row['due'], max_jobs=1)
        self.assertEqual(runner.call_args.args[1], 'verify_only')
        self.assertEqual(self.row(q, dr.INTERRUPTED_KEY)['state'], 'verifying')
        q.defer(dr.INTERRUPTED_KEY, 'blocked_decision', 'fixture human gate', now=now)
        reconcile()
        self.assertEqual(self.row(q, dr.INTERRUPTED_KEY)['state'], 'blocked_decision')

    def test_shutdown_rejects_wrong_slot_status_or_missing_delivery(self):
        self.interrupted_fixture()
        reader = Mock(side_effect=self.get)
        wrong = dict(self.job, last_dispatch={'scheduled_at': '2026-12-29T20:23:00-05:00'})
        for job in (wrong, dict(self.job, enabled=False), dict(self.job, fire_claim={'active': True}),
                    dict(self.job, last_delivery_unverified=True)):
            self.assertIsNone(dr.interrupted_success(job, self.profile, base=self.base, reader=reader))
        with sqlite3.connect(self.executions) as db:
            db.execute("UPDATE executions SET delivery_outcome=NULL WHERE id='next-native'")
        self.assertIsNone(dr.interrupted_success(self.job, self.profile, base=self.base, reader=reader))
        reader.assert_not_called()
