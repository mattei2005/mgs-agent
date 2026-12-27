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
        self.jobs: dict[str, dict[str, Any]] = {job: dict(id=job, enabled=True, state='scheduled', no_agent=True,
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
        self.state: dict[str, Any] = {'last_success': {'full': self.result}}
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

    def assert_supervisor_closes_only_sla(self):
        q = Queue(self.db)
        key, alert, source_key = self.row['key'], self.source['alert_id'], self.row['source_key']
        row = q.enqueue(source_key, self.source, 'alert_unresolved',
                        now=self.dec27_created if key == dr.DEC27_KEY else self.before)
        if key == dr.DEC27_KEY:
            self.assertEqual(row['key'], key)
        else:
            q.db.execute('UPDATE requests SET key=? WHERE key=?', (key, row['key']))
        if key in (dr.COMBINED_KEY, dr.RESTORE_ONLY_KEY, dr.DEC27_KEY):
            q.defer(key, 'verifying', 'waiting_native_dr_sla_recovery', now=self.before, delay=300)
        historical_job = dr.RESTORE if key == dr.RESTORE_ONLY_KEY else dr.FULL
        historical = q.enqueue(f'native:zeus:{historical_job}', {'kind': 'native', 'job_id': historical_job}, 'original', now=self.before)
        q.defer(historical['key'], 'blocked_decision', 'preserve', now=self.before, delay=300)
        q.close()
        legacy = {'last_seen_id': alert, 'processed': {alert: {'status': 'continuity_owned', 'continuity_key': key}}}
        resolver = SimpleNamespace(CHANNEL_ID=dr.CHANNEL, load_token=lambda: 'fixture-transport',
            load_state=lambda: legacy, save_state=lambda _: None, fetch_messages=lambda *a, **kw: [],
            discord_api=lambda _, method, path: (200, self.alert if path.endswith('/'+alert) else self.notice),
            is_candidate=lambda msg: msg == self.alert, recovered_cron_script=lambda _: None, message_url=lambda _: 'fixture')
        recon = supervisor.reconcile_dr_sla
        def actual(q, obs, message, get_notice, **kwargs):
            def gate(*a, **k):
                return dr.read_gate(*a, **k, make_drive=self.make_drive, load=self.load)
            return recon(q, obs, message, get_notice, base=self.base, profiles=self.base/'profiles',
                         now=self.after, read_gate=gate, **kwargs)
        with patch.dict(os.environ, MGS_CONTINUITY_DB=str(self.db)), patch.object(sys, 'argv', ['fixture']), \
             patch.object(supervisor.time, 'time', return_value=self.after), \
             patch.object(supervisor, 'collect', return_value=({}, [])), patch.object(supervisor, 'original_active', return_value=False), \
             patch.object(supervisor, 'reconcile_dr_sla', side_effect=actual), patch.object(supervisor, 'run_worker') as worker, \
             patch('mgs_alert_transport.post_verified') as post:
            self.assertEqual(supervisor.main(resolver), 0)
            worker.assert_not_called()
            # Only the unchanged separate historical decision reminder is eligible.
            self.assertFalse(any(call.kwargs.get('channel') == dr.CHANNEL for call in post.call_args_list))
        q = Queue(self.db)
        self.assertEqual(q.get(key)['state'], 'completed_validated')
        self.assertEqual(q.get(historical['key'])['state'], 'blocked_decision')
        self.assertEqual(legacy['processed'][alert]['status'], 'done')
        q.close()

    def test_isolated_supervisor_main_closes_only_sla_without_replay_or_repost(self):
        self.assert_supervisor_closes_only_sla()

    def combined_fixture(self):
        self.before = dr.stamp('2026-12-21T17:20:00-05:00').timestamp()
        self.after = dr.stamp('2026-12-27T06:35:00-05:00').timestamp()
        self.alert.update(id=dr.COMBINED_ALERT, timestamp=dr.COMBINED_AT)
        fields = self.alert['embeds'][0]['fields']
        fields[:] = [dict(name='Estado', value=dr.COMBINED_ISSUES), dict(name='Último teste', value=dr.COMBINED_LAST_TEST)]
        self.source['alert_id'] = dr.COMBINED_ALERT
        self.row.update(key=dr.COMBINED_KEY, source_key=dr.COMBINED_SOURCE, source=json.dumps(self.source))
        self.jobs[dr.RESTORE] = dict(id=dr.RESTORE, enabled=True, state='scheduled', no_agent=True,
                                    script='restore.sh', schedule={'kind': 'cron'}, last_status='ok',
                                    last_dispatch={'scheduled_at': '2026-12-27T05:45:00-05:00'},
                                    last_run_at='2026-12-27T06:10:15-05:00', next_run_at='2027-01-03T05:45:00-05:00')
        contract = patch.object(dr, 'RESTORE_CONTRACT', native_contract_hash(self.jobs[dr.RESTORE]))
        contract.start()
        self.addCleanup(contract.stop)
        self.jobs[dr.FULL].update(last_run_at='2026-12-27T04:47:00-05:00',
                                  last_dispatch={'scheduled_at': '2026-12-27T04:15:00-05:00'},
                                  next_run_at='2026-12-28T04:15:00-05:00')
        self.jobs[dr.SLA]['last_run_at'] = '2026-12-27T06:30:05-05:00'
        self.sync_jobs()
        name = 'mgs-dr-daily-20261227T091506Z.zip.gpg'
        self.result.update(remote_name=name, created_at_utc='2026-12-27T09:46:00+00:00')
        output = self.output.with_name('2026-12-27_04-47-00.md')
        output.write_text(self.output.read_text().replace('fixture.zip.gpg', name))
        self.event.update(ts_utc='2026-12-27T09:46:08+00:00')
        self.log.write_text(json.dumps(self.event) + '\n')
        self.drive['fixture-archive-id', False]['name'] = name
        restored = dict(remote_file_id='fixture-archive-id', status='PASS', tested_at_utc='2026-12-27T11:10:14+00:00',
                        remote_name=name, remote_size_bytes=123, download_sha256='c'*64, bundle_mode='full',
                        isolated_only=True, knowledge_validation='PASS', finance_postgresql_archive_list='PASS')
        self.state.update(last_restore_test=restored, last_restore_attempt={k: restored[k] for k in ('remote_file_id', 'status', 'tested_at_utc')})
        self.restore_output = self.profile/'cron/output'/dr.RESTORE/'2026-12-27_06-10-15.md'
        self.restore_output.parent.mkdir(parents=True)
        self.sync_restore()
        self.sla.update(last_check_at='2026-12-27T11:30:04+00:00')
        self.sync_sla()
        self.notice.update(self.adapter.payload(True, [], self.state), timestamp='2026-12-27T11:30:03+00:00')

    def sync_restore(self):
        self.restore_output.write_text(f'**Job ID:** {dr.RESTORE}\n**Mode:** no_agent (script)\n\n---\n\n'
                                       + json.dumps(self.state['last_restore_test']))

    def test_combined_preflight_defers_to_unmodified_native_full_slot(self):
        self.combined_fixture()
        self.jobs[dr.FULL].update(last_status='error', next_run_at='2026-12-22T04:15:00-05:00',
                                  last_dispatch={'scheduled_at': '2026-12-21T04:15:00-05:00'})
        self.sync_jobs()
        q = Queue(self.db)
        self.addCleanup(q.close)
        row = q.enqueue(dr.COMBINED_SOURCE, self.source, 'test', now=self.before)
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (dr.COMBINED_KEY, row['key']))
        supervisor.reconcile_dr_sla(q, {}, self.alert, self.get_notice, active=lambda _: False,
                                    base=self.base, profiles=self.base/'profiles', now=self.before)
        saved = q.get(dr.COMBINED_KEY)
        self.assertEqual(saved['state'], 'verifying')
        self.assertEqual(saved['due'], dr.stamp('2026-12-22T05:35:00-05:00').timestamp())
        worker = Mock()
        supervisor.drive(q, {}, worker, lambda: False, lambda _: False, Mock(), now=self.before)
        worker.assert_not_called()
        self.get_notice.assert_not_called()

    def test_combined_requires_new_restore_and_matching_existing_delivery(self):
        self.combined_fixture()
        proof, due = self.gate()
        self.assertIsNone(due)
        self.assertTrue(dr.qualifies(proof, combined=True))
        self.assertFalse(dr.qualifies(proof))
        self.assertTrue(supervisor.completion_scope_matches(self.source, proof, operation=dr.COMBINED_KEY))
        self.assertFalse(supervisor.completion_scope_matches(self.source, {'verified': True}, operation=dr.COMBINED_KEY))
        post = Mock()
        supervisor.notify_result(None, {'state': 'completed_validated', 'source': json.dumps(self.source),
                                        'key': dr.COMBINED_KEY, 'evidence': json.dumps(proof)}, '', post)
        post.assert_not_called()
        for field, bad in [('isolated_only', False), ('remote_name', 'mgs-dr-weekly-20261220T091508Z.zip.gpg'),
                           ('download_sha256', 'd'*64)]:
            with self.subTest(field=field), patch.dict(self.state['last_restore_test'], {field: bad}):
                self.sync_restore()
                self.assertEqual(self.gate(), (None, None))
        self.sync_restore()
        self.notice['timestamp'] = '2026-12-27T10:30:03+00:00'
        self.assertEqual(self.gate(), (None, None))

    def test_combined_full_pass_waits_for_restore_without_reading_delivery(self):
        self.combined_fixture()
        self.jobs[dr.RESTORE].update(last_status='error', next_run_at='2026-12-27T05:45:00-05:00',
                                     last_dispatch={'scheduled_at': '2026-12-20T05:45:00-05:00'})
        self.jobs[dr.SLA]['last_run_at'] = '2026-12-27T05:00:04-05:00'
        self.sync_jobs()
        proof, due = self.gate(now=dr.stamp('2026-12-27T05:10:00-05:00').timestamp())
        self.assertIsNone(proof)
        self.assertEqual(due, dr.stamp('2026-12-27T07:15:00-05:00').timestamp())
        self.get_notice.assert_not_called()
        self.make_drive.assert_not_called()

    def test_combined_supervisor_main_closes_only_current_health_without_repost(self):
        self.combined_fixture()
        self.assert_supervisor_closes_only_sla()

    def dec27_fixture(self):
        self.combined_fixture()
        self.dec27_created = 1798408996.2863476
        self.before = dr.stamp('2026-12-27T17:06:00-05:00').timestamp()
        self.alert.update(id=dr.DEC27_ALERT, timestamp=dr.DEC27_AT)
        self.alert['embeds'][0]['fields'][1]['value'] = dr.DEC27_LAST_TEST
        self.source['alert_id'] = dr.DEC27_ALERT
        self.row.update(key=dr.DEC27_KEY, source_key='alert:' + dr.DEC27_ALERT,
                        source=json.dumps(self.source))

    def test_dec27_defers_to_daily_then_weekly_without_api_or_worker(self):
        self.dec27_fixture()
        self.jobs[dr.FULL].update(last_status='error', next_run_at='2026-12-28T04:15:00-05:00')
        self.jobs[dr.RESTORE].update(last_status='error', next_run_at='2027-01-03T05:45:00-05:00')
        self.sync_jobs()
        q = Queue(self.db)
        self.addCleanup(q.close)
        row = q.enqueue(self.row['source_key'], self.source, 'test', now=self.dec27_created)
        self.assertEqual(row['key'], dr.DEC27_KEY)
        active = lambda _: False
        worker = Mock()
        supervisor.reconcile_dr_sla(q, {}, self.alert, self.get_notice, active=active,
                                    base=self.base, profiles=self.base/'profiles', now=self.before)
        self.assertEqual(q.get(dr.DEC27_KEY)['state'], 'verifying')
        daily_probe = dr.stamp('2026-12-28T05:35:00-05:00').timestamp()
        self.assertEqual(q.get(dr.DEC27_KEY)['due'], daily_probe)
        supervisor.drive(q, {}, worker, lambda: False, active, Mock(), now=self.before)
        self.jobs[dr.FULL].update(last_status='ok', last_run_at='2026-12-28T04:52:00-05:00',
                                  last_dispatch={'scheduled_at': '2026-12-28T04:15:00-05:00'},
                                  next_run_at='2026-12-29T04:15:00-05:00')
        self.jobs[dr.SLA].update(last_run_at='2026-12-28T05:30:05-05:00')
        self.sync_jobs()
        supervisor.reconcile_dr_sla(q, {}, self.alert, self.get_notice, active=active,
                                    base=self.base, profiles=self.base/'profiles', now=daily_probe)
        self.assertEqual(q.get(dr.DEC27_KEY)['due'], dr.stamp('2027-01-03T07:15:00-05:00').timestamp())
        supervisor.drive(q, {}, worker, lambda: False, active, Mock(), now=daily_probe)
        worker.assert_not_called()
        self.get_notice.assert_not_called()
        self.make_drive.assert_not_called()

    def test_dec27_supervisor_accepts_only_new_pass_and_original_green_notice(self):
        self.dec27_fixture()
        # A green receipt from before the exact red alert proves nothing here.
        proof, _ = self.gate()
        self.assertIsNone(proof)
        self.after = dr.stamp('2027-01-03T07:16:00-05:00').timestamp()
        def advance(date):
            return date.replace('2026-12-27', '2027-01-03').replace('20261227', '20270103')
        for job in (dr.FULL, dr.RESTORE):
            j = self.jobs[job]
            j['last_dispatch']['scheduled_at'] = advance(j['last_dispatch']['scheduled_at'])
            j['last_run_at'] = advance(j['last_run_at'])
        self.jobs[dr.FULL]['next_run_at'] = '2027-01-04T04:15:00-05:00'
        self.jobs[dr.RESTORE]['next_run_at'] = '2027-01-10T05:45:00-05:00'
        self.jobs[dr.SLA]['last_run_at'] = advance(self.jobs[dr.SLA]['last_run_at'])
        self.sync_jobs()
        for field in ('remote_name', 'created_at_utc'):
            self.result[field] = advance(self.result[field])
        restore = self.state['last_restore_test']
        for field in ('remote_name', 'tested_at_utc'):
            restore[field] = advance(restore[field])
        self.state['last_restore_attempt']['tested_at_utc'] = restore['tested_at_utc']
        self.drive['fixture-archive-id', False]['name'] = self.result['remote_name']
        full_output = self.output.with_name('2026-12-27_04-47-00.md')
        full_output.with_name(advance(full_output.name)).write_text(advance(full_output.read_text()))
        self.restore_output = self.restore_output.with_name(advance(self.restore_output.name))
        self.sync_restore()
        self.event['ts_utc'] = advance(self.event['ts_utc'])
        self.log.write_text(json.dumps(self.event) + '\n')
        self.sla['last_check_at'] = advance(self.sla['last_check_at'])
        self.sync_sla()
        self.notice.update(self.adapter.payload(True, [], self.state), timestamp=advance(self.notice['timestamp']))
        self.alert['embeds'][0]['fields'][1]['value'] = dr.COMBINED_LAST_TEST
        self.assertEqual(self.gate(), (None, None))
        self.alert['embeds'][0]['fields'][1]['value'] = dr.DEC27_LAST_TEST
        self.assert_supervisor_closes_only_sla()

    def restore_only_fixture(self):
        self.combined_fixture()
        self.before = dr.stamp('2026-12-23T05:08:00-05:00').timestamp()
        self.alert.update(id=dr.RESTORE_ONLY_ALERT, timestamp=dr.RESTORE_ONLY_AT)
        self.alert['embeds'][0]['fields'][0]['value'] = dr.RESTORE_ONLY_ISSUES
        self.source['alert_id'] = dr.RESTORE_ONLY_ALERT
        self.row.update(key=dr.RESTORE_ONLY_KEY, source_key='alert:' + dr.RESTORE_ONLY_ALERT,
                        source=json.dumps(self.source))

    def test_restore_only_waits_for_native_restore_without_a_backup_replay(self):
        self.restore_only_fixture()
        self.jobs[dr.FULL].update(last_status='ok', last_run_at='2026-12-23T04:52:33-05:00',
                                  last_dispatch={'scheduled_at': '2026-12-23T04:15:00-05:00'},
                                  next_run_at='2026-12-24T04:15:00-05:00')
        self.jobs[dr.RESTORE].update(last_status='error', next_run_at='2026-12-27T05:45:00-05:00',
                                     last_dispatch={'scheduled_at': '2026-12-20T05:45:00-05:00'})
        self.sync_jobs()
        proof, due = self.gate(now=self.before)
        self.assertIsNone(proof)
        self.assertEqual(due, dr.stamp('2026-12-27T07:15:00-05:00').timestamp())
        self.row.update(state='running', owner='supervisor:fixture')
        self.assertEqual(self.gate(now=self.before), (None, None))
        self.get_notice.assert_not_called()
        self.make_drive.assert_not_called()

    def test_restore_only_cannot_certify_older_alert_or_unverified_restore(self):
        self.restore_only_fixture()
        proof, _ = self.gate()
        self.assertTrue(supervisor.completion_scope_matches(self.source, proof, operation=dr.RESTORE_ONLY_KEY))
        self.assertFalse(supervisor.completion_scope_matches(self.source, proof, operation=dr.COMBINED_KEY))
        self.assertFalse(dr.qualifies(proof, combined=True))
        with patch.dict(self.state['last_restore_attempt'], {'status': 'FAIL'}):
            self.assertEqual(self.gate(), (None, None))
        self.alert['embeds'][0]['fields'][1]['value'] = 'different failed test'
        self.assertEqual(self.gate(), (None, None))

    def test_restore_only_supervisor_closes_after_receipts_without_replay_or_repost(self):
        self.restore_only_fixture()
        self.assert_supervisor_closes_only_sla()

    def test_restore_only_worker_fallback_remains_read_only(self):
        self.restore_only_fixture()
        q = Queue(self.db)
        self.addCleanup(q.close)
        row = q.enqueue(self.row['source_key'], self.source, 'alert_unresolved', now=self.before)
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (dr.RESTORE_ONLY_KEY, row['key']))
        worker = Mock(return_value='Pendente: recibo nativo ainda não disponível.')
        notify = Mock()
        supervisor.drive(q, {}, worker, lambda: False, lambda _: False, notify, now=self.before)
        worker.assert_called_once()
        self.assertEqual(worker.call_args.args[1], 'verify_only')
        self.assertEqual(q.get(dr.RESTORE_ONLY_KEY)['state'], 'verifying')
        notify.assert_not_called()
