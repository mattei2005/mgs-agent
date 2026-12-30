from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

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


class AtenaBootRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.o = o = z.ATENA
        self.now = z.stamp('2026-12-30T00:05:00+00:00')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'atena').mkdir()
        (self.root / 'proc/42').mkdir(parents=True)
        (self.root / 'proc/42/stat').write_text('42 (hermes) S ' + '0 ' * 18 + '123\n')
        (self.root / 'boot').write_text(z.BOOT)
        self.runtime = {'pid': 42, 'start_time': 123, 'gateway_state': 'running',
                        'restart_requested': False, 'updated_at': '2026-12-30T00:04:30+00:00',
                        'platforms': {'discord': {'state': 'connected', 'writer_pid': 42, 'writer_start_time': 123,
                                                  'updated_at': '2026-12-29T23:32:41+00:00'}}}
        self.service = {'ActiveState': 'active', 'SubState': 'running', 'Result': 'success',
                        'InvocationID': o.invocation, 'NRestarts': '12', 'MainPID': '42',
                        'ActiveEnterTimestamp': o.active_enter}
        self.journal = ['A gateway already owns this host and has not published its served set yet.'] * 12
        for i, status in enumerate(o.exit_statuses, 1):
            reason = 'TEMPFAIL' if status == 75 else 'FAILURE'
            self.journal.extend([f'atena-gateway.service: Main process exited, code=exited, status={status}/{reason}',
                                 f'atena-gateway.service: Scheduled restart job, restart counter is at {i}.'])
        self.alert = {'id': o.alert, 'channel_id': z.CHANNEL, 'timestamp': o.alert_at, 'content': '',
                      'author': {'id': z.BOT}, 'embeds': [{'title': 'Service reiniciando em excesso', 'color': 15158332,
                          'fields': [{'name': name, 'value': value} for name, value in [
                              ('Service', '`atena-gateway`'), ('Reinícios', '10x'), ('Janela', '24h'),
                              ('Ação', 'Investigar logs e causa do restart.')]]}]}
        self.source = {'kind': 'alert', 'profile': 'zeus', 'alert_id': o.alert, 'alert_channel': z.CHANNEL}
        self.q = supervisor.Queue(self.root / 'queue.sqlite')
        self.addCleanup(self.q.close)
        row = self.q.enqueue(o.target, self.source, 'alert_unresolved', now=z.stamp(o.alert_at))
        self.q.db.execute('UPDATE requests SET key=? WHERE key=?', (o.key, row['key']))

    def observe(self, message=None, **_):
        (self.root / 'atena/gateway_state.json').write_text(json.dumps(self.runtime))
        return z.observe(self.alert if message is None else message, profiles=self.root, occurrence=self.o,
                         now=self.now, service=lambda: dict(self.service), journal=lambda: self.journal,
                         boot_path=self.root / 'boot', proc=self.root / 'proc')

    def reconcile(self, getter, active=lambda _: False):
        obs = {}
        supervisor.reconcile_gateway_boot(self.q, obs, getter, occurrence=self.o, active=active, readback=self.observe)
        return obs

    def test_only_exact_atena_alert_closes_without_replay_and_uses_canonical_notice(self):
        getter = Mock(return_value=self.alert)
        obs = self.reconcile(getter)
        self.assertTrue(supervisor.completion_scope_matches(self.source, obs[self.o.target], operation=self.o.key))
        self.assertFalse(supervisor.completion_scope_matches(self.source, obs[self.o.target], operation=z.KEY))
        self.assertFalse(supervisor.completion_scope_matches(self.source, obs[self.o.target], alert_id=z.ALERT))
        runner = Mock(side_effect=AssertionError('must not start or replay'))
        transport = Mock(return_value='123456789')
        notify = lambda row, text: supervisor.notify_result(self.q, row, text, transport)
        supervisor.drive(self.q, obs, runner, lambda: False, lambda _: False, notify, now=self.now)
        getter.assert_called_once_with(self.o.alert)
        runner.assert_not_called()
        row = self.q.get(self.o.key)
        assert row is not None
        self.assertEqual(row['state'], 'completed_validated')
        self.assertEqual(transport.call_args.args[0]['message_reference']['message_id'], self.o.alert)
        self.assertIn('Atena', transport.call_args.args[0]['embeds'][0]['description'])
        notify(row, 'must not post twice')
        transport.assert_called_once()

    def test_owner_human_and_foreign_writer_are_never_probed(self):
        getter = Mock(side_effect=AssertionError('guard must precede GET'))
        self.assertEqual(self.reconcile(getter, active=lambda _: True), {})
        self.q.claim('another-supervisor', now=self.now)
        self.assertEqual(self.reconcile(getter), {})
        self.q.defer(self.o.key, 'waiting_human', 'live gate', now=self.now)
        self.assertEqual(self.reconcile(getter), {})
        getter.assert_not_called()

    def test_wrong_delta_newer_invocation_or_missing_exit_are_not_success(self):
        self.assertIsNotNone(self.observe())
        alert = deepcopy(self.alert)
        alert['embeds'][0]['fields'][1]['value'] = '12x'
        self.assertIsNone(self.observe(alert))
        self.runtime['platforms']['discord']['writer_start_time'] += 1
        self.assertIsNone(self.observe())
        self.runtime['platforms']['discord']['writer_start_time'] -= 1
        self.service['InvocationID'] = 'newer'
        self.assertIsNone(self.observe())
        self.service['InvocationID'] = self.o.invocation
        self.journal.pop(-2)
        self.assertIsNone(self.observe())

    def test_missing_evidence_never_runs_a_replay_mode(self):
        runner = Mock(return_value='Pendente: verificação.')
        supervisor.drive(self.q, {}, runner, lambda: False, lambda _: False, Mock(), now=self.now)
        self.assertEqual(runner.call_args.args[1], 'verify_only')
        row = self.q.get(self.o.key)
        assert row is not None
        self.assertEqual(row['state'], 'verifying')

    def test_entrypoint_reconciles_legacy_and_get_verifies_one_reply(self):
        mid = self.o.alert
        legacy = {'last_seen_id': mid, 'processed': {mid: {'status': 'continuity_owned', 'continuity_key': self.o.key}}}
        resolver = Mock(CHANNEL_ID=z.CHANNEL)
        resolver.load_state.return_value = legacy
        resolver.fetch_messages.return_value = []
        resolver.discord_api.return_value = (200, self.alert)
        resolver.is_candidate.return_value = False
        resolver.recovered_cron_script.return_value = None
        posted = []
        read = []
        def request(method, url, payload=None):
            if method == 'POST':
                posted.append(payload)
                return {'id': '123456789'}
            self.assertEqual(method, 'GET')
            self.assertTrue(url.endswith('/123456789'))
            read.append(url)
            return {'id': '123456789', 'content': posted[0]['content'], 'embeds': posted[0]['embeds']}
        observation = self.observe()
        queue_class = supervisor.Queue
        runner = Mock(side_effect=AssertionError('must not dispatch work'))
        with (patch.object(supervisor, 'Queue', return_value=self.q),
              patch.object(supervisor, 'collect', return_value=({}, [])),
              patch.object(supervisor, 'original_active', return_value=False),
              patch.object(supervisor, 'run_worker', runner),
              patch.object(z, 'observe', return_value=observation),
              patch('mgs_alert_transport.request', side_effect=request),
              patch.object(sys, 'argv', ['isolated-resolver'])):
            self.assertEqual(supervisor.main(resolver), 0)
        check = queue_class(self.root / 'queue.sqlite')
        self.addCleanup(check.close)
        row = check.get(self.o.key)
        assert row is not None
        self.assertEqual(row['state'], 'completed_validated')
        self.assertEqual(legacy['processed'][mid]['status'], 'done')
        self.assertEqual(len(posted), 1)
        self.assertEqual(len(read), 1)
        self.assertEqual(posted[0]['message_reference']['message_id'], mid)
        runner.assert_not_called()

    def repeat_fixture(self):
        original_observation = self.observe()
        self.q.complete(z.ATENA.key, original_observation, now=self.now)
        original_alert = deepcopy(self.alert)
        self.o = o = z.ATENA_REPEAT
        self.now = z.stamp('2026-12-30T12:00:00+00:00')
        self.runtime['updated_at'] = '2026-12-30T11:59:30+00:00'
        self.alert.update(id=o.alert, timestamp=o.alert_at)
        self.source.update(alert_id=o.alert)
        row = self.q.enqueue(o.target, self.source, 'alert_unresolved', now=z.stamp(o.alert_at) + 30)
        self.q.db.execute('UPDATE requests SET key=? WHERE key=?', (o.key, row['key']))
        return {
            o.alert: self.alert,
            z.ATENA.alert: original_alert,
            o.original_delivery: {'id': o.original_delivery, 'channel_id': z.CHANNEL, 'content': '',
                                  'timestamp': '2026-12-30T00:18:21.847000+00:00',
                                  'author': {'id': z.BOT}, 'embeds': [{'title': '✅ ALERTA CORRIGIDO', 'color': 3066993}],
                                  'message_reference': {'message_id': z.ATENA.alert, 'channel_id': z.CHANNEL}},
        }

    def test_repeat_needs_own_live_readback_and_prior_gets_then_notifies_exact_alert(self):
        messages = self.repeat_fixture()
        getter = Mock(side_effect=messages.__getitem__)
        original = self.q.get(z.ATENA.key)
        self.assertFalse(z.qualifies(self.source, self.observe(), self.o))
        obs = self.reconcile(getter)
        self.assertEqual([c.args[0] for c in getter.call_args_list],
                         [self.o.alert, z.ATENA.alert, self.o.original_delivery])
        self.assertTrue(supervisor.completion_scope_matches(self.source, obs[self.o.target], operation=self.o.key))
        runner = Mock(side_effect=AssertionError('no duplicated work'))
        transport = Mock(return_value='123456789')
        notify = lambda row, text: supervisor.notify_result(self.q, row, text, transport)
        supervisor.drive(self.q, obs, runner, lambda: False, lambda _: False, notify, now=self.now)
        self.assertEqual(self.q.get(z.ATENA.key), original)
        closed = self.q.get(self.o.key)
        assert closed is not None
        self.assertEqual(closed['state'], 'completed_validated')
        self.assertEqual(transport.call_args.args[0]['message_reference']['message_id'], self.o.alert)
        self.assertIn('repetiu', transport.call_args.args[0]['embeds'][0]['description'])
        runner.assert_not_called()

    def test_repeat_refuses_changed_invocation_notice_or_unclosed_original(self):
        messages = self.repeat_fixture()
        self.service['InvocationID'] = 'different'
        self.assertEqual(self.reconcile(messages.__getitem__), {})
        self.service['InvocationID'] = self.o.invocation
        messages[self.o.original_delivery]['message_reference']['message_id'] = self.o.alert
        self.assertEqual(self.reconcile(messages.__getitem__), {})
        messages[self.o.original_delivery]['message_reference']['message_id'] = z.ATENA.alert
        self.q.db.execute("UPDATE requests SET state='blocked_decision' WHERE key=?", (z.ATENA.key,))
        self.assertEqual(self.reconcile(messages.__getitem__), {})

    def test_repeat_refuses_cross_occurrence_or_changed_original_writer(self):
        messages = self.repeat_fixture()
        old = self.q.get(z.ATENA.key)
        assert old is not None
        prior = json.loads(old['evidence'])
        prior['receipt']['process_start_ticks'] += 1
        self.q.db.execute('UPDATE requests SET evidence=? WHERE key=?', (json.dumps(prior), z.ATENA.key))
        self.assertEqual(self.reconcile(messages.__getitem__), {})
        self.q.db.execute('UPDATE requests SET evidence=? WHERE key=?', (old['evidence'], z.ATENA.key))
        messages[self.o.alert] = messages[z.ATENA.alert]
        self.assertEqual(self.reconcile(messages.__getitem__), {})
