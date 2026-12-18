from datetime import datetime
import hashlib
import json
from pathlib import Path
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

    def row(self, q):
        row = q.get(dr.CONTENTION_KEY)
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
