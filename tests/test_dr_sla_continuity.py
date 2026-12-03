import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from typing import Any
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import mgs_automation_supervisor as supervisor  # pyright: ignore[reportMissingImports]
import mgs_dr_sla_continuity as dr  # pyright: ignore[reportMissingImports]
from mgs_automation_continuity import Queue, native_contract_hash  # pyright: ignore[reportMissingImports]


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.profile = self.base/'profiles/zeus'
        self.db = self.base/'queue.sqlite3'
        self.after = dr.stamp('2026-12-04T05:05:00-05:00').timestamp()
        self.before = dr.stamp('2026-12-03T17:06:00-05:00').timestamp()
        self.alert: dict[str, Any] = dict(id=dr.ALERT, channel_id=dr.CHANNEL, author={'id': dr.BOT}, timestamp=dr.ALERT_AT,
                          embeds=[{'title': 'Backups MGS — verificação com falha', 'color': 15158332,
                                   'fields': [{'name': 'Estado', 'value': dr.ISSUE}]}])
        self.source = dict(kind='alert', profile='zeus', alert_id=dr.ALERT, alert_channel=dr.CHANNEL)
        self.jobs = {job: dict(id=job, enabled=True, state='scheduled', no_agent=True,
                               script=f'{job}.sh', schedule={'kind': 'cron'}) for job in dr.CONTRACTS}
        contracts = patch.object(dr, 'CONTRACTS', {k: native_contract_hash(v) for k, v in self.jobs.items()})
        contracts.start()
        self.addCleanup(contracts.stop)
        self.jobs[dr.FULL].update(last_run_at='2026-12-04T04:46:12-05:00', last_status='ok',
                                  last_dispatch={'scheduled_at': dr.NEXT_SLOT},
                                  next_run_at='2026-12-05T04:15:00-05:00')
        self.jobs[dr.SLA].update(last_run_at='2026-12-04T05:00:05-05:00', last_status='ok')
        self.sync_jobs()
        self.result = dict(status='PASS', mode='full', tier='daily', remote_file_id='fixture-archive-id',
                           remote_name='fixture.zip.gpg', remote_size_bytes=123, duration_seconds=1800,
                           archive_native_ack={'file_id': 'fixture-ack-id', 'sha256': 'a'*64},
                           encrypted_md5='b'*32, encrypted_sha256='c'*64, tier_folder_id='parent', archive_root_id='root',
                           created_at_utc='2026-12-04T09:46:00+00:00', archive_sha256_stream_verified=True,
                           retention_trashed_count=0, retention_applied=False)
        self.state = {'last_success': {'full': self.result}}
        self.mod = SimpleNamespace(monitor=lambda: (True, []), load_config=lambda: {}, state_load=lambda _: self.state)
        self.adapter = dr.loader(Path(__file__).resolve().parents[1]/'scripts/mgs-dr-sla-alert.py', 'sla_fixture')
        self.load = lambda _, name: self.mod if name == 'dr_sla_canonical_monitor' else self.adapter
        self.mid = '1578311111111111111'
        self.sla: dict[str, Any] = dict(active=False, issues=[], last_message_id=self.mid,
                        last_transition_at=dr.ALERT_AT, last_check_at='2026-12-04T10:00:04+00:00')
        self.sync_sla()
        self.notice = dict(self.adapter.payload(True, [], self.state), id=self.mid, channel_id=dr.CHANNEL,
                           author={'id': dr.BOT}, mentions=[], mention_roles=[], mention_everyone=False,
                           timestamp='2026-12-04T10:00:03+00:00')
        self.get_notice = Mock(return_value=self.notice)
        keys = ('status', 'mode', 'tier', 'remote_file_id', 'remote_name', 'remote_size_bytes',
                'duration_seconds', 'retention_trashed_count', 'retention_applied')
        self.output = self.profile/'cron/output'/dr.FULL/'2026-12-04_04-46-12.md'
        self.output.parent.mkdir(parents=True)
        self.output.write_text(f'**Job ID:** {dr.FULL}\n**Mode:** no_agent (script)\n\n---\n\n'
                               + json.dumps({k: self.result[k] for k in keys}))
        self.event = dict(event='backup_success', mode='full', tier='daily', remote_file_id='fixture-archive-id',
                          size_bytes=123, sha256='c'*64, ts_utc='2026-12-04T09:46:09+00:00')
        self.log = self.base/'logs/mgs-offsite-backup.jsonl'
        self.log.parent.mkdir()
        self.log.write_text('unrelated old broken row\n' + json.dumps(self.event) + '\n')
        self.drive = {('fixture-archive-id', False): dict(id='fixture-archive-id', name='fixture.zip.gpg',
                      parents=['parent'], size='123', md5Checksum='b'*32, sha256Checksum='c'*64, trashed=False),
                      ('fixture-ack-id', False): dict(id='fixture-ack-id', parents=[dr.ACK_PARENT],
                      sha256Checksum='a'*64, trashed=False, properties={'mgsArchiveType': 'backup_direct_ack'}),
                      ('fixture-ack-id', True): dict(schema='mgs.backup.direct.archive.ack.v1', status='verified',
                      tier='daily', file_id='fixture-archive-id', parent_id='parent', archive_root_id='root',
                      size='123', md5='b'*32, sha256='c'*64, canonical_sa_upload=True,
                      independent_sa_stream_verified=True, archive_trash_enabled=False)}
        self.make_drive = Mock(return_value=lambda fid, media=False: self.drive[fid, media])
        self.row = dict(key=dr.KEY, source_key=dr.SOURCE, source=json.dumps(self.source), owner=None,
                        state='retry_scheduled', needs_reconciliation=0)

    def sync_jobs(self):
        path = self.profile/'cron/jobs.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'jobs': list(self.jobs.values())}))

    def sync_sla(self):
        path = self.base/'data/mgs-dr-sla-alert-state.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.sla))

    def gate(self, **kwargs):
        args = dict(base=self.base, profile=self.profile, get_notice=self.get_notice, active=lambda _: False,
                    now=self.after, make_drive=self.make_drive, load=self.load)
        return dr.read_gate(self.row, self.alert, **(args | kwargs))

    def test_reads_exact_native_archive_ack_and_existing_notice_after_retry(self):
        proof, due = self.gate()
        self.assertIsNone(due)
        self.assertTrue(dr.qualifies(proof))
        self.assertEqual(proof['receipt']['recovery_notice_get_verified'], self.mid)
        self.get_notice.assert_called_once_with(self.mid)
        self.make_drive.assert_called_once()

    def test_original_failure_waits_for_natural_slot_without_api_io(self):
        self.jobs[dr.FULL].update(last_status='error', last_dispatch={'scheduled_at': '2026-12-03T04:15:00-05:00'},
                                  next_run_at=dr.NEXT_SLOT)
        self.sync_jobs()
        proof, due = self.gate(now=self.before)
        self.assertIsNone(proof)
        self.assertEqual(due, dr.stamp('2026-12-04T05:35:00-05:00').timestamp())
        self.get_notice.assert_not_called()
        self.make_drive.assert_not_called()

    def test_owner_decision_pause_and_contract_drift_are_not_green(self):
        for state, owner in [('running', 'other'), ('verifying', 'other'), ('blocked_decision', None), ('waiting_human', None)]:
            with self.subTest(state=state, owner=owner):
                self.row.update(state=state, owner=owner)
                self.assertEqual(self.gate(), (None, None))
        self.row.update(state='verifying', owner=None)
        self.assertEqual(self.gate(active=lambda _: True), (None, None))
        self.jobs[dr.FULL]['script'] = 'unexpected.sh'
        self.sync_jobs()
        self.assertEqual(self.gate(), (None, None))
        self.get_notice.assert_not_called()

    def test_full_success_without_a_verified_notice_is_not_green(self):
        self.sla['pending_delivery'] = {'message_id': self.mid}
        self.sync_sla()
        self.assertEqual(self.gate(), (None, None))
        self.sla.pop('pending_delivery')
        self.sync_sla()
        self.notice.update(mentions=[{'id': 'unexpected'}])
        self.assertEqual(self.gate(), (None, None))
        self.make_drive.assert_not_called()

    def test_later_scheduler_green_alone_is_not_proof(self):
        self.output.write_text('not a native output receipt')
        self.assertEqual(self.gate(), (None, None))
        self.get_notice.assert_not_called()

    def test_incorrect_ack_is_not_green(self):
        self.drive['fixture-ack-id', True]['file_id'] = 'different-archive'
        self.assertEqual(self.gate(), (None, None))

    def test_mismatched_original_and_duplicate_events_fail_closed(self):
        self.alert['author']['id'] = 'another-bot'
        self.assertEqual(self.gate(), (None, None))
        self.alert['author']['id'] = dr.BOT
        self.log.write_text(self.log.read_text() + json.dumps(self.event) + '\n')
        self.assertEqual(self.gate(), (None, None))
        self.get_notice.assert_not_called()

    def test_isolated_supervisor_main_closes_only_sla_without_replay_or_repost(self):
        q = Queue(self.db)
        row = q.enqueue(dr.SOURCE, self.source, 'alert_unresolved', now=self.before)
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (dr.KEY, row['key']))
        historical = q.enqueue('native:zeus:f0222c3bfcf0', {'kind': 'native', 'job_id': dr.FULL}, 'original', now=self.before)
        q.defer(historical['key'], 'blocked_decision', 'preserve', now=self.before, delay=300)
        q.close()
        legacy = {'last_seen_id': dr.ALERT, 'processed': {dr.ALERT: {'status': 'continuity_owned', 'continuity_key': dr.KEY}}}
        resolver = SimpleNamespace(CHANNEL_ID=dr.CHANNEL, load_token=lambda: 'fixture-transport',
            load_state=lambda: legacy, save_state=lambda _: None, fetch_messages=lambda *a, **kw: [],
            discord_api=lambda _, method, path: (200, self.alert if path.endswith('/'+dr.ALERT) else self.notice),
            is_candidate=lambda msg: msg == self.alert, recovered_cron_script=lambda _: None, message_url=lambda _: 'fixture')
        recon = supervisor.reconcile_dr_sla
        def actual(q, obs, message, get_notice, **kwargs):
            def gate(*a, **k):
                return dr.read_gate(*a, **k, make_drive=self.make_drive, load=self.load)
            return recon(q, obs, message, get_notice, base=self.base, profiles=self.base/'profiles',
                         now=self.after, read_gate=gate, **kwargs)
        with patch.dict(os.environ, MGS_CONTINUITY_DB=str(self.db)), patch.object(sys, 'argv', ['fixture']), \
             patch.object(supervisor, 'collect', return_value=({}, [])), patch.object(supervisor, 'original_active', return_value=False), \
             patch.object(supervisor, 'reconcile_dr_sla', side_effect=actual), patch.object(supervisor, 'run_worker') as worker, \
             patch('mgs_alert_transport.post_verified') as post:
            self.assertEqual(supervisor.main(resolver), 0)
            worker.assert_not_called()
            # Only the unchanged separate historical decision reminder is eligible.
            self.assertFalse(any(call.kwargs.get('channel') == dr.CHANNEL for call in post.call_args_list))
        q = Queue(self.db)
        self.assertEqual(q.get(dr.KEY)['state'], 'completed_validated')
        self.assertEqual(q.get(historical['key'])['state'], 'blocked_decision')
        self.assertEqual(legacy['processed'][dr.ALERT]['status'], 'done')
        q.close()
