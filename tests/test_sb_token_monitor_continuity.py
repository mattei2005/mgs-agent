import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import mgs_sb_token_monitor_continuity as target


class TokenMonitorContinuityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'reports/automation-recovery' / target.KEY
        self.root.mkdir(parents=True)
        (self.base / 'data').mkdir()
        (self.base / 'scripts').mkdir()
        self.script = self.base / 'scripts/monitor-sb-messenger-token-invalid.py'
        self.script.write_text('# fixture\n')
        self.receipt = {'operation_key': target.KEY, 'alert_id': target.ALERT,
                        'authority_message_ids': ['1569193434189668453', '1545180305961386055'],
                        'status': 'business_recovered_waiting_supervisor_closure',
                        'initial_pending': None, 'apply_exit': 0, 'apply_mode': 'noop',
                        'preserved_cursor': 755062, 'natural_tick_not_before': 1794951720,
                        'canonical_script_sha256': hashlib.sha256(self.script.read_bytes()).hexdigest()}
        self.state = {'last_check': '2026-11-17T16:42:10-05:00', 'last_seen_id': 755062,
                      'consecutive_failures': 0, 'last_error': None, 'pending': None}
        self.live = {'ok': True, 'mode': 'noop', 'new_alerts': 0,
                     'last_seen_id': 755062, 'alerts_seen': 577}
        self.save()

    def save(self):
        (self.root / 'checkpoint.json').write_text(json.dumps(self.receipt))
        (self.base / 'data/sb-messenger-token-invalid-monitor.json').write_text(json.dumps(self.state))

    def observe(self, reader=None, queue_path=None):
        return target.observation(self.base, reader or (lambda base: self.live),
                                  now=1794951900, queue_path=queue_path)

    def test_exact_fresh_occurrence(self):
        r = self.observe()
        self.assertTrue(r['verified'])
        self.assertEqual(r['target'], target.SOURCE_KEY)
        self.assertFalse(r['evidence']['new_business_delivery_required'])

    def test_other_occurrence_not_green(self):
        self.receipt['alert_id'] = 'other'; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_repeated_occurrence_uses_own_receipt(self):
        key = 'e853905050082dbd77669386'
        alert = '1575042753283227769'
        root = self.base / 'reports/automation-recovery' / key
        root.mkdir()
        receipt = dict(self.receipt, operation_key=key, alert_id=alert)
        (root / 'checkpoint.json').write_text(json.dumps(receipt))
        result = target.observation(self.base, lambda base: self.live,
                                    now=1794951900, queue_path=None, key=key, alert=alert)
        self.assertTrue(result['verified'])
        self.assertEqual(result['target'], 'alert:' + alert)
        self.assertIsNone(target.observation(self.base, queue_path=None, key=key, alert=target.ALERT))
        (root / 'checkpoint.json').write_text(json.dumps(self.receipt))
        self.assertFalse(target.observation(self.base, lambda base: self.live,
                                           now=1794951900, queue_path=None, key=key, alert=alert)['verified'])

    def test_prior_manual_success_not_natural_tick(self):
        self.state['last_check'] = '2026-11-17T16:38:01-05:00'; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_december_occurrence_has_independent_receipt_and_closure(self):
        self.assert_occurrence_closes(
            '30a0fa5072c640801ae68885', '1577677620479262761',
            '2026-12-02T08:42:10-05:00', 1796218056.555, 1796218390.2164075, 1796219500,
        )

    def test_dec17_occurrence_has_independent_receipt_and_closure(self):
        self.assert_occurrence_closes(
            'cdd665cd23879e737e88f70a', '1583109662067134546',
            '2026-12-17T08:27:10-05:00', 1797513156.192, 1797514399.1644282, 1797514620,
        )

    def test_jan01_requires_exact_native_noop_and_delivers_diagnostic(self):
        key, alert = target.JAN01_RECOVERY, target.JAN01_ALERT
        tick = '2027-01-01T05:12:09-05:00'
        slot = datetime.fromisoformat('2027-01-01T05:12:00-05:00').timestamp()
        now = slot + 300
        self.state.update(last_check=tick, last_seen_id=838743)
        self.live['last_seen_id'] = 838743
        self.save()
        root = self.base / 'reports/automation-recovery' / key
        root.mkdir()
        path = root / 'checkpoint.json'
        native = dict(self.live)
        receipt = dict(self.receipt, operation_key=key, alert_id=alert, preserved_cursor=838743,
                       natural_tick_not_before=slot, natural_tick_verified=tick, natural_run_result=native)

        def observe(candidate):
            path.write_text(json.dumps(candidate))
            return target.observation(self.base, lambda base: self.live, now=now,
                                      queue_path=None, key=key, alert=alert)

        self.assertFalse(observe(dict(receipt, natural_tick_verified='2027-01-01T05:27:09-05:00'))['verified'])
        self.assertFalse(observe(dict(receipt, natural_run_result=dict(native, mode='suppressed')))['verified'])
        self.assertFalse(observe(dict(receipt, natural_run_result=dict(native, last_seen_id=838744)))['verified'])
        result = observe(receipt)
        self.assertTrue(result['verified'])
        self.assertEqual(result['evidence']['recovered_slot'], tick)
        from mgs_automation_continuity import Queue  # type: ignore[reportMissingImports]
        from mgs_automation_supervisor import drive  # type: ignore[reportMissingImports]
        q = Queue(self.base / 'jan01-isolated.sqlite3')
        self.addCleanup(q.close)
        q.enqueue('alert:' + alert, {'kind': 'alert', 'profile': 'zeus', 'alert_id': alert,
                                    'alert_channel': '1498132022634483894'}, 'alert_unresolved', now=1798796897.8973649)
        self.assertIsNotNone(q.get(key))
        calls = []
        drive(q, {result['target']: result}, lambda *args: self.fail('business replay'),
              lambda: False, lambda source: False, lambda row, text: calls.append((row['key'], text)), now=now)
        self.assertEqual(q.get(key)['state'], 'completed_validated')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], key)
        self.assertIn('05h12 ET', calls[0][1])

    def test_dec24_native_suppression_does_not_replay(self):
        key, alert = 'e37bd440c556174244acbd6a', '1585808695391035392'
        tick = '2026-12-24T19:12:12-05:00'
        ids = [830485]
        self.state.update(last_check=tick, last_seen_id=ids[-1], delivered_ids=ids,
                          last_delivery={'at': tick, 'cursor_ids': ids, 'notification_ids': [], 'message_ids': []})
        self.live['last_seen_id'] = ids[-1]
        self.save()
        root = self.base / 'reports/automation-recovery' / key
        root.mkdir()
        changes = dict(preserved_cursor=830031, natural_tick_verified=tick,
                       apply_mode='suppressed', suppressed_notification_ids=ids,
                       natural_run_result={'ok': True, 'mode': 'suppressed', 'new_alerts': 1,
                                           'notification_ids': ids, 'payloads': 0,
                                           'classification': {'source_rows': 1, 'suppressed_active': 1,
                                                               'resolved': 0, 'deliverable': 0}})
        (root / 'checkpoint.json').write_text(json.dumps(dict(
            self.receipt, **changes, operation_key=key, alert_id=alert,
        )))

        def read():
            return target.observation(self.base, lambda base: self.live, now=1798157820,
                                      queue_path=None, key=key, alert=alert)

        for field, value in [('message_ids', ['accepted']), ('notification_ids', ids), ('cursor_ids', [830486])]:
            with self.subTest(field=field):
                original = self.state['last_delivery'][field]
                self.state['last_delivery'][field] = value
                self.save()
                self.assertFalse(read()['verified'])
                self.state['last_delivery'][field] = original
        self.save()
        result = read()
        self.assertTrue(result['verified'])
        self.assertEqual(result['evidence']['suppressed_notification_ids'], ids)
        self.assertFalse(result['evidence']['new_business_delivery_required'])
        self.assert_occurrence_closes(key, alert, tick, 1798156655.882, 1798156991.1770625,
                                      1798157820, changes)

    def assert_occurrence_closes(self, key, alert, last_check, not_before, enqueued, now, changes=None):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        self.state['last_check'] = last_check
        self.save()
        root = self.base / 'reports/automation-recovery' / key
        root.mkdir(exist_ok=True)
        receipt = dict(self.receipt, operation_key=key, alert_id=alert,
                       natural_tick_not_before=not_before)
        receipt.update(changes or {})
        (root / 'checkpoint.json').write_text(json.dumps(receipt))
        q = Queue(self.base / 'december-isolated.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue('alert:' + alert, {'kind': 'alert', 'profile': 'zeus'},
                        'alert_unresolved', now=enqueued)
        self.assertEqual(row['key'], key)
        result = target.observation(self.base, lambda base: self.live,
                                    now=now, queue_path=q.path,
                                    key=key, alert=alert)
        self.assertTrue(result['verified'])
        self.assertEqual(result['target'], 'alert:' + alert)
        calls = []
        drive(q, {result['target']: result}, lambda *args: self.fail('business replay'),
              lambda: False, lambda source: False, lambda *args: calls.append(args),
              now=now, max_jobs=1)
        self.assertEqual(q.get(key)['state'], 'completed_validated')
        self.assertEqual(len(calls), 1)
        self.assertIsNone(target.observation(self.base, lambda base: self.fail('closed probe'),
                                            now=now, queue_path=q.path,
                                            key=key, alert=alert))
        self.assertIsNone(target.observation(self.base, queue_path=None,
                                            key=key, alert=target.ALERT))
        (root / 'checkpoint.json').write_text(json.dumps(self.receipt))
        self.assertFalse(target.observation(self.base, lambda base: self.live,
                                           now=now, queue_path=None,
                                           key=key, alert=alert)['verified'])

    def test_subsequent_failure_not_green(self):
        self.state['consecutive_failures'] = 1; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_pending_not_green(self):
        self.state['pending'] = {'message_ids': ['accepted']}; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_later_cursor_not_this_noop(self):
        self.state['last_seen_id'] += 1; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_probe_failure_keeps_pending(self):
        def fail(base):
            raise TimeoutError()
        self.assertFalse(self.observe(fail)['verified'])

    def test_new_live_notification_not_green(self):
        self.live['new_alerts'] = 1
        self.assertFalse(self.observe()['verified'])

    def test_changed_consumer_not_green(self):
        self.script.write_text('# changed\n')
        self.assertFalse(self.observe()['verified'])

    def test_closed_queue_does_not_probe(self):
        dbpath = self.base / 'queue.sqlite3'
        with sqlite3.connect(dbpath) as db:
            db.execute('CREATE TABLE requests(key TEXT,source_key TEXT,state TEXT)')
            db.execute('INSERT INTO requests VALUES(?,?,?)', (target.KEY,target.SOURCE_KEY,'completed_validated'))
        def fail(base):
            self.fail('closed request probed')
        self.assertIsNone(self.observe(fail, queue_path=dbpath))

    def test_concurrent_state_mutation_not_green(self):
        def mutate(base):
            self.state['last_seen_id'] += 1; self.save()
            return self.live
        self.assertFalse(self.observe(mutate)['verified'])

    def test_live_probe_uses_only_canonical_dry_run(self):
        with patch.object(target.subprocess, 'run') as run:
            run.return_value = target.subprocess.CompletedProcess([], 0, json.dumps(self.live), '')
            self.assertEqual(target.probe(self.base), self.live)
            args = run.call_args.args[0]
            self.assertEqual(args[-1], '--dry-run')
            self.assertNotIn('--apply', args)
            self.assertEqual(args[:3], ['flock', '-n', '/var/lock/monitor_sb_messenger_token_invalid.lock'])

    def test_supervisor_closes_exact_alert_without_business_replay(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'isolated.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue(target.SOURCE_KEY, {'kind':'alert','profile':'zeus'}, 'alert_unresolved', now=1794951000)
        calls = []
        drive(q, {target.SOURCE_KEY:self.observe()}, lambda *args:self.fail('business replay'),
              lambda:False, lambda source:False, lambda *args:calls.append(args),
              now=1794951900, max_jobs=1)
        self.assertEqual(q.get(row['key'])['state'], 'completed_validated')
        self.assertEqual(len(calls), 1)

    def test_active_owner_prevents_supervisor_completion(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'isolated.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue(target.SOURCE_KEY, {'kind':'alert','profile':'zeus'}, 'alert_unresolved', now=1794951000)
        drive(q, {target.SOURCE_KEY:self.observe()}, lambda *args:self.fail('business replay'),
              lambda:False, lambda source:True, lambda *args:self.fail('premature notice'),
              now=1794951900, max_jobs=0)
        self.assertNotEqual(q.get(row['key'])['state'], 'completed_validated')

    def test_decision_gate_not_overridden_by_green_probe(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'isolated.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue(target.SOURCE_KEY, {'kind':'alert','profile':'zeus'}, 'alert_unresolved', now=1794951000)
        q.defer(row['key'], 'blocked_decision', 'scope_changed', now=1794951100)
        drive(q, {target.SOURCE_KEY:self.observe()}, lambda *args:self.fail('business replay'),
              lambda:False, lambda source:False, lambda *args:self.fail('premature notice'),
              now=1794951900, max_jobs=0)
        self.assertEqual(q.get(row['key'])['state'], 'blocked_decision')


if __name__ == '__main__':
    unittest.main()
