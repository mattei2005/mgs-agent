import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from scripts import mgs_automation_supervisor as supervisor
from scripts.mgs_automation_continuity import Queue
from scripts.mgs_report_scheduler_health import NY, WEEKLY, WEEKLY_BOT, WEEKLY_SCRIPT, WEEKLY_THREAD, report_health, weekly_slot


def stamp(value):
    return datetime.fromisoformat(value).timestamp()


class WeeklyObserverTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / 'data/ares/meta-ads/state'
        self.policies = self.root.parent / 'policies'
        self.source = {'kind': 'producer', 'script': WEEKLY_SCRIPT}
        self.now = stamp('2026-12-08T07:17:00-05:00')
        self.old = supervisor.WEEKLY_RECOVERY_PERIOD
        self.latest = '2026-11-30'
        self.old_id = supervisor.WEEKLY_RECOVERY_MESSAGE
        self.latest_id = '1579468673372913748'
        self.write(self.policies / (WEEKLY + '.json'), {
            'enabled': True, 'authorized_by_discord_id': '344196393512075265',
            'authorization_message_id': '1575049871080030280', 'destination_thread_id': WEEKLY_THREAD,
            'source_thread_id': WEEKLY_THREAD, 'mode': 'read_only_meta_discord_reports_only',
            'schedule': '2 7 * * 1', 'publication_time': [7, 2], 'timezone': NY.key,
            'meta_writes': False, 'sheet_writes': False, 'expected_account_count': 1,
            'scope_expansion_authorization_message_id': '123', 'approved_selection': 'policies/test-selection.json',
        })
        self.write(self.policies / 'test-selection.json', {'authorization_message_id': '123', 'accounts': [
            {'account_id': '42', 'name': 'Yolokfx-A-SHEIN-G002', 'manager_code': 'G002', 'manager_name': 'Manager'},
        ]})
        self.fixture(self.old, self.old_id, datetime.fromisoformat('2026-12-03T20:53:27-05:00'))
        self.fixture(self.latest, self.latest_id, datetime.fromisoformat('2026-12-07T07:04:37-05:00'))
        self.write(self.root / WEEKLY / self.old / 'failure.json', {
            'status': 'FAILED_RESUMABLE', 'at': supervisor.WEEKLY_FAILURE_AT,
        })

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def fixture(self, week, mid, complete):
        directory = self.root / WEEKLY / week
        key, text = f'weekly-{week}', f'Frozen weekly report: {week}'
        digest = hashlib.sha256(text.encode()).hexdigest()
        nonce = str(int(hashlib.sha256((key + digest).encode()).hexdigest()[:15], 16))
        start = datetime.fromisoformat(week).replace(tzinfo=NY)
        signature = [{'id': '42', 'name': 'Yolokfx-A-SHEIN-G002', 'manager': 'G002'}]
        self.write(directory / 'snapshot.json', {
            'start': start.isoformat(), 'cutoff': (start + timedelta(days=7, microseconds=-1)).isoformat(),
            'completed_at': (complete - timedelta(seconds=3)).isoformat(),
            'selection_signature': hashlib.sha256(json.dumps(signature, sort_keys=True).encode()).hexdigest(),
            'accounts': [{'account_id': '42', 'name': 'Yolokfx-A-SHEIN-G002', 'manager_code': 'G002', 'manager': 'Manager',
                          'complete': True, 'identity_verified': True,
                          'campaigns': [{'id': '101', 'account_id': '42', 'created_time': start.isoformat()}]}],
        })
        self.write(directory / 'counts.json', {'complete': True, 'observed_total': 1, 'complete_accounts': 1})
        self.write(directory / 'run.json', {'status': 'complete', 'complete_accounts': 1, 'observed_total': 1,
                                             'meta_writes': 0, 'sheet_writes': 0, 'completed_at': complete.isoformat()})
        delivery = {'status': 'GET_VERIFIED', 'message_id': mid, 'thread_id': WEEKLY_THREAD}
        self.write(directory / 'delivery.json', delivery)
        self.write(directory / 'outbox.json', {**delivery, 'key': key, 'content': text, 'nonce': nonce, 'sha256': digest,
                                               'started_at': (complete - timedelta(seconds=2)).isoformat(),
                                               'verified_at': (complete - timedelta(seconds=1)).isoformat()})
        (directory / 'report.md').write_text(text + '\n')

    def health(self, now=None, log=0.0):
        result = report_health(WEEKLY_SCRIPT, self.now if now is None else now, log, self.root, self.policies)
        assert result is not None
        return result

    def get(self, channel, mid):
        week = {self.old_id: self.old, self.latest_id: self.latest}[mid]
        return {'id': mid, 'channel_id': channel, 'author': {'id': WEEKLY_BOT}, 'content': f'Frozen weekly report: {week}'}

    def row(self, q, *, historical=True, created=None):
        row = q.enqueue(supervisor.WEEKLY_SOURCE, self.source, 'unhealthy_observation', now=created or self.now - 1)
        assert row is not None
        if historical:
            # The production key was derived by Queue at the actual admission time.
            q.db.execute('UPDATE requests SET key=? WHERE key=?', (supervisor.WEEKLY_RECOVERY, row['key']))
            row = q.get(supervisor.WEEKLY_RECOVERY)
            assert row is not None
        return row

    def observations(self):
        label = supervisor.WEEKLY_SOURCE
        return {label: {'status': 'OK', 'verified': True, 'at': self.now, 'receipt': 'monitor-predicate: latest',
                        'target': label, 'source': self.source}}

    def test_current_receipt_beats_stale_log_but_not_newer_failure(self):
        self.assertEqual(self.health(log=stamp('2026-11-30T07:02:28-05:00'))[0], 'OK')
        self.assertEqual(self.health(log=stamp('2026-12-07T07:05:00-05:00'))[0], 'ERROR')
        self.write(self.root / WEEKLY / self.latest / 'recovery-failure.json', {'at': '2026-12-07T07:05:00-05:00'})
        self.assertEqual(self.health()[0], 'ERROR')

    def test_never_fall_back_to_last_green_week(self):
        self.assertEqual(self.health(stamp('2026-12-14T07:01:59-05:00'))[0], 'OK')
        during_slot = stamp('2026-12-14T07:10:00-05:00')
        self.assertEqual(self.health(during_slot)[0], 'WARMUP')
        self.assertEqual(self.health(during_slot, log=during_slot - 60)[0], 'ERROR')
        self.assertEqual(self.health(stamp('2026-12-14T07:17:00-05:00'))[0], 'ERROR')
        self.assertEqual(weekly_slot(stamp('2026-11-02T07:02:00-05:00'))[0], '2026-10-26')

    def test_wrong_identity_period_or_delivery_is_unhealthy(self):
        directory = self.root / WEEKLY / self.latest
        cases = [('snapshot.json', lambda d: d['accounts'][0].update(account_id='99')),
                 ('snapshot.json', lambda d: d.update(start='2026-11-23T00:00:00-05:00')),
                 ('outbox.json', lambda d: d.update(sha256='drift')),
                 ('delivery.json', lambda d: d.update(status='POST_RETURNED'))]
        for filename, mutate in cases:
            with self.subTest(filename=filename, mutate=mutate):
                path = directory / filename
                original = path.read_text()
                value = json.loads(original)
                mutate(value)
                self.write(path, value)
                self.assertEqual(self.health()[0], 'ERROR')
                path.write_text(original)

    def test_active_owner_wrong_message_and_changed_failure_cannot_close(self):
        q = Queue(self.base / 'q.sqlite3')
        self.addCleanup(q.close)
        row = self.row(q)
        obs = self.observations()
        get = Mock(side_effect=self.get)
        reconcile = supervisor.reconcile_shein_weekly
        self.assertFalse(supervisor.completion_scope_matches(self.source, obs[supervisor.WEEKLY_SOURCE], operation=row['key']))
        reconcile(q, obs, get, active=lambda _: True, base=self.base, now=self.now)
        get.assert_not_called()
        q.claim('fixture', now=self.now)
        reconcile(q, obs, get, active=lambda _: False, base=self.base, now=self.now)
        get.assert_not_called()
        q.defer(row['key'], 'blocked_decision', 'human_gate', now=self.now - 10, delay=1)
        reconcile(q, obs, get, active=lambda _: False, base=self.base, now=self.now)
        get.assert_not_called()
        q.defer(row['key'], 'verifying', 'fixture', now=self.now - 10, delay=1)
        reconcile(q, obs, lambda *_: self.get(WEEKLY_THREAD, self.latest_id), active=lambda _: False, base=self.base, now=self.now)
        self.assertFalse(supervisor.completion_scope_matches(self.source, obs[supervisor.WEEKLY_SOURCE], operation=row['key']))
        self.write(self.root / WEEKLY / self.old / 'failure.json', {'status': 'FAILED_RESUMABLE', 'at': '2026-11-30T07:02:27-05:00'})
        reconcile(q, obs, get, active=lambda _: False, base=self.base, now=self.now)
        get.assert_not_called()

    def test_later_week_cannot_complete_or_replay_an_older_request(self):
        q = Queue(self.base / 'q.sqlite3')
        self.addCleanup(q.close)
        row = self.row(q, historical=False, created=stamp('2026-11-16T07:18:00-05:00'))
        obs = self.observations()
        get = Mock(side_effect=self.get)
        supervisor.reconcile_shein_weekly(q, obs, get, active=lambda _: False, base=self.base, now=self.now)
        get.assert_not_called()
        runner = Mock(return_value='Pendente: recibo da semana original ausente.')
        supervisor.drive(q, obs, runner, Mock(), lambda _: False, Mock(), now=self.now)
        self.assertEqual(runner.call_args.args[1], 'verify_only')
        saved = q.get(row['key'])
        assert saved is not None
        self.assertNotEqual(saved['state'], 'completed_validated')

    def test_supervisor_main_closes_exact_historical_request_without_a_runner(self):
        path = self.base / 'q.sqlite3'
        q = Queue(path)
        self.row(q)
        q.close()
        resolver = Mock()
        resolver.load_state.return_value = {'processed': {}}
        resolver.fetch_messages.return_value = []
        resolver.discord_api.side_effect = lambda _auth, method, endpoint: (
            200, self.get(*endpoint.split('/')[2:5:2])) if method == 'GET' else self.fail(method)
        with patch.object(sys, 'argv', ['resolver']), patch.object(supervisor, 'Queue', lambda: Queue(path)), \
             patch.object(supervisor, 'collect', return_value=(self.observations(), [])), \
             patch.object(supervisor, 'reconcile_watchdog'), patch.object(supervisor, 'reconcile_dr_sla'), \
             patch.object(supervisor, 'original_active', return_value=False), \
             patch.object(supervisor, 'reconcile_shein_weekly', wraps=lambda q, obs, get: self.reconcile_fixed(q, obs, get)), \
             patch.object(supervisor, 'run_worker', side_effect=AssertionError('must not replay')) as worker:
            self.assertEqual(supervisor.main(resolver), 0)
            worker.assert_not_called()
        resolver.discord_api.assert_called_once()
        self.assertEqual(resolver.discord_api.call_args.args[2], f'/channels/{WEEKLY_THREAD}/messages/{self.old_id}')
        q = Queue(path)
        self.addCleanup(q.close)
        row = q.get(supervisor.WEEKLY_RECOVERY)
        assert row is not None
        self.assertEqual(row['state'], 'completed_validated')
        self.assertTrue(json.loads(row['evidence'])['receipt']['get_verified'])
        self.assertEqual(json.loads(row['evidence'])['receipt']['period_start'], self.old)
        self.assertEqual(row['attempts'], 0)

    def reconcile_fixed(self, q, obs, get):
        return RECONCILE_WEEKLY(q, obs, get, active=lambda _: False, base=self.base, now=self.now)


RECONCILE_WEEKLY = supervisor.reconcile_shein_weekly
