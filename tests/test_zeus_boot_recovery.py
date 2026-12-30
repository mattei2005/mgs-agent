import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from scripts import mgs_automation_supervisor as supervisor

z = supervisor.zeus_boot


class ZeusBootRecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'zeus').mkdir()
        (self.root / 'proc/42').mkdir(parents=True)
        (self.root / 'proc/42/stat').write_text('42 (hermes) S ' + '0 ' * 18 + '123\n')
        (self.root / 'boot').write_text(z.BOOT)
        self.profile_state = self.root / 'zeus/gateway_state.json'
        self.runtime = {'pid': 42, 'start_time': 123, 'gateway_state': 'running',
                        'restart_requested': False, 'updated_at': '2026-12-29T23:56:00+00:00',
                        'platforms': {'discord': {'state': 'connected',
                                                  'updated_at': '2026-12-29T23:32:52+00:00'}}}
        self.now = z.stamp('2026-12-29T23:57:00+00:00')
        self.service = {'ActiveState': 'active', 'SubState': 'running', 'Result': 'success',
                        'InvocationID': z.INVOCATION, 'NRestarts': '7', 'MainPID': '42',
                        'ActiveEnterTimestamp': z.ACTIVE_ENTER}
        self.journal = (
            ['A gateway already owns this host and has not published its served set yet.'] * 7 +
            [f'zeus-gateway.service: Scheduled restart job, restart counter is at {i}.' for i in range(1, 8)]
        )
        self.alert = {'id': z.ALERT, 'channel_id': z.CHANNEL, 'timestamp': z.ALERT_AT,
                      'content': '', 'author': {'id': z.BOT}, 'embeds': [{
                          'title': 'Service reiniciando em excesso', 'color': 15158332,
                          'fields': [{'name': name, 'value': value} for name, value in [
                              ('Service', '`zeus-gateway`'), ('Reinícios', '6x'), ('Janela', '24h'),
                              ('Ação', 'Investigar logs e causa do restart.')]]}]}
        self.source = {'kind': 'alert', 'profile': 'zeus', 'alert_id': z.ALERT, 'alert_channel': z.CHANNEL}

    def observe(self, message=None, *, service=None):
        self.profile_state.write_text(json.dumps(self.runtime))
        return z.observe(message if message is not None else self.alert, profiles=self.root, now=self.now,
                         service=service or (lambda: dict(self.service)), journal=lambda: self.journal,
                         boot_path=self.root / 'boot', proc=self.root / 'proc')

    def queue(self):
        q = supervisor.Queue(self.root / 'queue.sqlite')
        self.addCleanup(q.close)
        row = q.enqueue(z.TARGET, self.source, 'alert_unresolved', now=z.stamp(z.ALERT_AT))
        assert row is not None
        q.db.execute('UPDATE requests SET key=? WHERE key=?', (z.KEY, row['key']))
        return q

    @staticmethod
    def row(q):
        row = q.get(z.KEY)
        assert row is not None
        return row

    def test_exact_readback_closes_and_notifies_without_running_gateway(self):
        q = self.queue()
        obs = {}
        getter = Mock(return_value=self.alert)
        supervisor.reconcile_zeus_boot(q, obs, getter, active=lambda _: False,
                                       readback=lambda message, **kw: self.observe(message))
        runner = Mock(side_effect=AssertionError('must not call recovery worker'))
        notify = Mock()
        supervisor.drive(q, obs, runner, lambda: False, lambda _: False, notify, now=self.now)
        self.assertEqual(self.row(q)['state'], 'completed_validated')
        getter.assert_called_once_with(z.ALERT)
        runner.assert_not_called()
        self.assertIn('prevenção', notify.call_args.args[1])

    def test_exact_message_and_live_incarnation_are_required(self):
        self.assertIsNotNone(self.observe())
        self.assertIsNone(self.observe({**self.alert, 'id': 'unrelated'}))
        self.runtime['start_time'] += 1
        self.assertIsNone(self.observe())
        self.runtime['start_time'] -= 1
        self.service['NRestarts'] = '8'
        self.assertIsNone(self.observe())
        self.service['NRestarts'] = '7'
        self.assertIsNone(self.observe(service=Mock(side_effect=[self.service, {**self.service, 'MainPID': '48'}])))

    def test_stale_disconnected_or_incomplete_journal_never_goes_green(self):
        self.runtime['platforms']['discord']['state'] = 'disconnected'
        self.assertIsNone(self.observe())
        self.runtime['platforms']['discord']['state'] = 'connected'
        self.now += 181
        self.assertIsNone(self.observe())
        self.now -= 181
        self.journal.pop()
        self.assertIsNone(self.observe())

    def test_owned_and_decision_rows_are_not_probed_and_unknown_is_read_only(self):
        q = self.queue()
        getter = Mock(side_effect=AssertionError('owned/human row must not be probed'))
        q.claim('owner', now=self.now)
        supervisor.reconcile_zeus_boot(q, {}, getter, active=lambda _: False)
        q.defer(z.KEY, 'blocked_decision', 'human gate', now=self.now)
        supervisor.reconcile_zeus_boot(q, {}, getter, active=lambda _: False)
        self.assertEqual(self.row(q)['state'], 'blocked_decision')
        getter.assert_not_called()
        q.defer(z.KEY, 'retry_scheduled', 'test', now=self.now, delay=0)
        fake = {z.TARGET: {'status': 'OK', 'verified': True, 'target': z.TARGET,
                           'receipt': 'generic green', 'at': self.now}}
        runner = Mock(return_value='Pendente: verificação.')
        supervisor.drive(q, fake, runner, lambda: False, lambda _: False, Mock(), now=self.now + 1)
        self.assertEqual(runner.call_args.args[1], 'verify_only')
        self.assertEqual(self.row(q)['state'], 'verifying')
