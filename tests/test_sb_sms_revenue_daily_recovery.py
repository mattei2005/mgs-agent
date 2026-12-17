import asyncio
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from mgs_automation_continuity import Queue
import mgs_automation_supervisor as supervisor
import mgs_sb_sms_revenue_continuity as sms

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('sb_sms_daily', BASE / 'scripts/sync-sb-sms-revenue-daily.py')
assert spec and spec.loader
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class AuthGate(unittest.IsolatedAsyncioTestCase):
    async def test_confirmed_wall_is_not_retried(self):
        future = asyncio.get_running_loop().create_future()
        page = SimpleNamespace(url='https://jbfdigital.us.auth0.com/u/login?state=never-log')
        with self.assertRaises(runner.SmartBiddingLoginRequired) as ctx:
            await runner.wait_for_report_request(page, future, timeout=1)
        self.assertFalse(runner.is_retryable_error(ctx.exception))
        self.assertNotIn('never-log', str(ctx.exception))

    async def test_late_redirect_is_detected(self):
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        page = SimpleNamespace(url=runner.DASHBOARD)
        loop.call_soon(setattr, page, 'url', 'https://jbfdigital.us.auth0.com/u/mfa')
        with self.assertRaises(runner.SmartBiddingLoginRequired):
            await runner.wait_for_report_request(page, future, timeout=.03)

    async def test_healthy_and_transient_paths_preserved(self):
        future = asyncio.get_running_loop().create_future()
        page = SimpleNamespace(url=runner.DASHBOARD)
        with self.assertRaisesRegex(TimeoutError, 'request not observed') as ctx:
            await runner.wait_for_report_request(page, future, timeout=.01)
        self.assertTrue(runner.is_retryable_error(ctx.exception))
        self.assertTrue(runner.is_retryable_error(RuntimeError('HTTP 401')))
        future.set_result('report')
        self.assertEqual(await runner.wait_for_report_request(page, future), 'report')
        self.assertFalse(runner.login_wall('https://jbfdigital.us.auth0.com/authorize'))
        self.assertFalse(runner.login_wall('https://other.example/u/login'))


class ExactRecovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.log = self.base / 'logs' / 'sync-sb-sms-revenue-daily.log'
        self.log.parent.mkdir()
        self.q = Queue(self.base / 'queue.db')
        self.addCleanup(self.q.close)
        self.created = 1797513125.2830853
        self.now = self.created + 240
        self.source = {'kind': 'producer', 'script': sms.SCRIPT, 'alert_id': sms.ALERT, 'alert_channel': sms.CHANNEL}
        self.assertEqual(self.q.enqueue(sms.SOURCE, self.source, 'fixture', now=self.created)['key'], sms.KEY)
        self.fields = {'groups': 2, 'source_rows': 3, 'revenue_cents': 100, 'net_revenue_cents': 90, 'investment_cents': 0}
        self.got = {'status': 'WORDPRESS_READBACK', 'publisher': sms.PUBLISHER, 'domain': sms.DOMAIN,
                    'target_date': sms.DAY, 'unique_campaigns': 2, 'newest_sync': self.stamp(self.created+62).split('+')[0], **self.fields}
        self.calls = []

    @staticmethod
    def stamp(at):
        return datetime.fromtimestamp(at, timezone.utc).isoformat(timespec='seconds')

    def log_run(self, day=sms.DAY, rc=0, complete=True):
        start, end = self.stamp(self.created+60), self.stamp(self.created+75)
        row = {'status': 'SYNC_OK', 'target_date': day, **self.fields,
               'readback': {'status': 'DAILY_REVENUE_IMPORT_OK', 'target_date': day, **self.fields}}
        self.log.write_text(f'[{start}] sync-sb-sms-revenue-daily START args=--date\\ {day}\n' + json.dumps(row) + '\n' +
                            (f'[{end}] sync-sb-sms-revenue-daily END rc={rc} attempts=1\n' if complete else ''))

    def readback(self, base):
        self.calls.append(base)
        return self.got

    def observe(self, active=lambda _: False):
        obs = {sms.SOURCE: {'status': 'OK', 'verified': True, 'target': sms.SOURCE, 'receipt': 'monitor-predicate:healthy', 'at': self.now}}
        supervisor.reconcile_sb_sms_revenue(self.q, obs, active=active, base=self.base, now=self.now, readback=self.readback)
        return obs

    def test_closes_only_exact_canonical_run_with_live_wp_match(self):
        self.log_run()
        obs = self.observe()
        receipt = obs[sms.SOURCE]['receipt']
        self.assertEqual(receipt['target_date'], sms.DAY)
        self.assertEqual(receipt['fields'], self.fields)
        no_replay = lambda *_: self.fail('unexpected business retry')
        notifications = []
        supervisor.drive(self.q, obs, no_replay, no_replay, lambda _: False,
                         lambda row, text: notifications.append(row['key']), now=self.now)
        self.assertEqual(self.q.get(sms.KEY)['state'], 'completed_validated')
        self.assertEqual(notifications, [sms.KEY])

    def test_no_replay_or_close_from_next_day_or_missing_wrapper_end(self):
        for day, rc, complete in [('2026-12-17', 0, True), (sms.DAY, 1, True), (sms.DAY, 0, False)]:
            with self.subTest(day=day, rc=rc, complete=complete):
                self.log_run(day, rc, complete)
                obs = self.observe()[sms.SOURCE]
                self.assertFalse(supervisor.completion_scope_matches(self.source, obs, operation=sms.KEY))
                self.assertFalse(supervisor.completion_scope_matches(self.source, obs, alert_id=sms.ALERT))
        self.assertEqual(self.calls, [])

    def test_live_drift_and_writer_fail_closed(self):
        self.log_run()
        self.assertEqual(self.observe(active=lambda _: True)[sms.SOURCE]['receipt'], 'monitor-predicate:healthy')
        self.assertEqual(self.calls, [])
        self.got['net_revenue_cents'] += 1
        self.assertEqual(self.observe()[sms.SOURCE]['receipt'], 'monitor-predicate:healthy')

    def test_exact_mode_prompt_does_not_use_relative_date(self):
        prompt = supervisor.build_prompt(self.q.get(sms.KEY), 'probe_only', self.base)
        self.assertIn(sms.DAY, prompt)
        self.assertIn('--verify-wordpress', prompt)
