import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import mgs_autopush_continuity as target


class AutopushContinuityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        (self.base / 'data').mkdir()
        self.receipt = {'operation_key': target.KEY, 'alert_id': target.ALERT,
                        'authority_message_id': '1569193434189668453',
                        'status': 'recovered_waiting_supervisor_validation',
                        'validated_artifact_hashes': {str(i): 'hash' for i in range(5)},
                        'recovery_not_before': 100}
        self.state = {'last_check': '1970-01-01T00:02:00Z',
                      'consecutive_failures': 0, 'last_failure_details': []}
        self.save()

    def save(self):
        (self.base / 'recovery-evidence.json').write_text(json.dumps(self.receipt))
        (self.base / 'data/auto-push-monitor.json').write_text(json.dumps(self.state))

    def observe(self, reader=None, db=None):
        return target.observation(self.base, self.base, db,
                                  reader or (lambda *args: {'live': True}), now=150)

    def test_exact_occurrence(self):
        result = self.observe()
        self.assertTrue(result['verified'])
        self.assertEqual(result['target'], target.SOURCE_KEY)

    def test_wrong_occurrence(self):
        self.receipt['alert_id'] = 'other'; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_uncertified_receipt(self):
        self.receipt['status'] = 'validated_waiting_native_batch'; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_historic_healthy_monitor_not_enough(self):
        self.receipt['recovery_not_before'] = 130; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_failure_remains_pending(self):
        self.state['consecutive_failures'] = 1; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_live_failure_remains_pending(self):
        def fail(*args):
            raise ValueError('Remote drift')
        self.assertFalse(self.observe(fail)['verified'])

    def test_concurrent_change_not_green(self):
        def mutate(*args):
            self.state['consecutive_failures'] = 1; self.save()
            return {'live': True}
        self.assertFalse(self.observe(mutate)['verified'])

    def test_closed_request_does_not_probe(self):
        path = self.base / 'queue.db'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE requests(key TEXT,source_key TEXT,state TEXT)')
            db.execute('INSERT INTO requests VALUES(?,?,?)', (target.KEY, target.SOURCE_KEY, 'completed_validated'))
        self.assertIsNone(self.observe(lambda *args: self.fail('closed probe'), path))

    def test_independent_closure_no_business_replay(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'queue.db'); self.addCleanup(q.close)
        row = q.enqueue(target.SOURCE_KEY, {'kind': 'alert'}, 'alert_unresolved', now=90)
        calls = []
        drive(q, {target.SOURCE_KEY: self.observe()}, lambda *args: self.fail('replay'),
              lambda: False, lambda source: False, lambda *args: calls.append(args), now=150, max_jobs=0)
        self.assertEqual(q.get(row['key'])['state'], 'completed_validated')
        self.assertEqual(len(calls), 1)

    def test_owner_blocks_closure(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'queue.db'); self.addCleanup(q.close)
        row = q.enqueue(target.SOURCE_KEY, {'kind': 'alert'}, 'alert_unresolved', now=90)
        drive(q, {target.SOURCE_KEY: self.observe()}, lambda *args: self.fail('replay'),
              lambda: False, lambda source: True, lambda *args: self.fail('notice'), now=150, max_jobs=0)
        self.assertNotEqual(q.get(row['key'])['state'], 'completed_validated')


class IndexLockContinuityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        (self.base / 'data').mkdir()
        self.receipt = {'operation_key': target.INDEX_KEY, 'alert_id': target.INDEX_ALERT,
                        'authority_message_id': '1569193434189668453',
                        'status': 'recovered_waiting_supervisor_validation',
                        'recovery_not_before': 100}
        self.state = {'last_check': '1970-01-01T00:02:00Z',
                      'consecutive_failures': 0, 'last_failure_details': []}
        self.save()

    def save(self):
        (self.base / 'recovery-evidence.json').write_text(json.dumps(self.receipt))
        (self.base / 'data/auto-push-monitor.json').write_text(json.dumps(self.state))

    def observe(self, reader=None, db=None):
        return target.index_lock_observation(self.base, self.base, db,
                                            reader or (lambda *args: {'live': True}), now=150)

    def test_exact_occurrence(self):
        self.assertTrue(self.observe()['verified'])
        self.assertEqual(self.observe()['target'], 'alert:' + target.INDEX_ALERT)

    def test_wrong_alert_not_green(self):
        self.receipt['alert_id'] = target.ALERT; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_partial_receipt_not_green(self):
        self.receipt['status'] = 'waiting_native_retry'; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_old_monitor_not_green(self):
        self.receipt['recovery_not_before'] = 130; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_failure_not_green(self):
        self.state['consecutive_failures'] = 1; self.save()
        self.assertFalse(self.observe()['verified'])

    def test_readback_failure_not_green(self):
        def fail(*args):
            raise ValueError('GET failed')
        self.assertFalse(self.observe(fail)['verified'])

    def test_concurrent_mutation_not_green(self):
        def mutate(*args):
            self.state['consecutive_failures'] = 1; self.save()
            return {'live': True}
        self.assertFalse(self.observe(mutate)['verified'])

    def test_closed_does_not_probe(self):
        path = self.base / 'queue.db'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE requests(key TEXT,source_key TEXT,state TEXT)')
            db.execute('INSERT INTO requests VALUES(?,?,?)', (target.INDEX_KEY, 'alert:' + target.INDEX_ALERT, 'completed_validated'))
        self.assertIsNone(self.observe(lambda *args: self.fail('closed probe'), path))

    def test_owner_and_decision_gates_preserved(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'queue.db'); self.addCleanup(q.close)
        row = q.enqueue('alert:' + target.INDEX_ALERT, {'kind': 'alert'}, 'alert_unresolved', now=90)
        def drive_once(active=False):
            drive(q, {row['source_key']: self.observe()}, lambda *args: self.fail('replay'),
                  lambda: False, lambda source: active, lambda *args: None, now=150, max_jobs=0)
        drive_once(True)
        self.assertNotEqual(q.get(row['key'])['state'], 'completed_validated')
        q.defer(row['key'], 'blocked_decision', 'decision', now=150)
        drive_once()
        self.assertEqual(q.get(row['key'])['state'], 'blocked_decision')

    def test_independent_closure_without_replay(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'queue.db'); self.addCleanup(q.close)
        row = q.enqueue('alert:' + target.INDEX_ALERT, {'kind': 'alert'}, 'alert_unresolved', now=90)
        drive(q, {row['source_key']: self.observe()}, lambda *args: self.fail('replay'),
              lambda: False, lambda source: False, lambda *args: None, now=150, max_jobs=0)
        self.assertEqual(q.get(row['key'])['state'], 'completed_validated')


class RepeatedIndexLockContinuityTests(IndexLockContinuityTests):
    operation_key = '5372f4df6089c7f3c6810be5'
    alert_id = '1573981654010036305'
    failure_start = ''
    failure_end = ''
    observation_now = 150

    def observe(self, reader=None, db=None):
        key = self.operation_key
        alert = self.alert_id
        # Reuse all failure/owner fixtures without treating an older receipt as
        # proof of the new occurrence. Only the fixture's original identity moves.
        receipt = dict(self.receipt)
        if receipt['operation_key'] == target.INDEX_KEY:
            receipt['operation_key'] = key
        if receipt['alert_id'] == target.INDEX_ALERT:
            receipt['alert_id'] = alert
        (self.base / 'recovery-evidence.json').write_text(json.dumps(receipt))
        return target.index_lock_observation(
            self.base, self.base, db, reader or (lambda *args: {'live': True}),
            now=self.observation_now, key=key, alert=alert)

    def test_exact_occurrence(self):
        result = self.observe()
        self.assertTrue(result['verified'])
        self.assertEqual(result['target'], 'alert:' + self.alert_id)

    def test_closed_does_not_probe(self):
        path = self.base / 'queue.db'
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE requests(key TEXT,source_key TEXT,state TEXT)')
            db.execute('INSERT INTO requests VALUES(?,?,?)', (
                self.operation_key, 'alert:' + self.alert_id, 'completed_validated'))
        self.assertIsNone(self.observe(lambda *args: self.fail('closed probe'), path))

    def test_prior_receipt_cannot_certify_new_occurrence(self):
        result = target.index_lock_observation(
            self.base, self.base, None, lambda *args: self.fail('old receipt probe'),
            now=150, key=self.operation_key, alert=self.alert_id)
        self.assertFalse(result['verified'])

    def test_unregistered_pair_not_probed(self):
        self.assertIsNone(target.index_lock_observation(
            self.base, self.base, None, lambda *args: self.fail('unregistered probe'),
            now=150, key=self.operation_key, alert=target.INDEX_ALERT))

    def test_independent_closure_without_replay(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'queue.db'); self.addCleanup(q.close)
        row = q.enqueue('alert:' + self.alert_id, {'kind': 'alert'}, 'alert_unresolved', now=90)
        drive(q, {row['source_key']: self.observe()}, lambda *args: self.fail('replay'),
              lambda: False, lambda source: False, lambda *args: None, now=150, max_jobs=0)
        self.assertEqual(q.get(row['key'])['state'], 'completed_validated')

    def test_owner_and_decision_gates_preserved(self):
        from mgs_automation_continuity import Queue
        from mgs_automation_supervisor import drive
        q = Queue(self.base / 'queue.db'); self.addCleanup(q.close)
        row = q.enqueue('alert:' + self.alert_id, {'kind': 'alert'}, 'alert_unresolved', now=90)
        def check(active):
            drive(q, {row['source_key']: self.observe()}, lambda *args: self.fail('replay'),
                  lambda: False, lambda source: active, lambda *args: None, now=150, max_jobs=0)
        check(True)
        self.assertNotEqual(q.get(row['key'])['state'], 'completed_validated')
        q.defer(row['key'], 'blocked_decision', 'decision', now=150)
        check(False)
        self.assertEqual(q.get(row['key'])['state'], 'blocked_decision')

    def test_live_read_uses_exact_new_alert(self):
        from unittest.mock import patch
        commit = 'a' * 40
        (self.base / 'logs').mkdir()
        (self.base / 'logs/auto-commit-watcher.log').write_text(
            f'{self.failure_start}'
            "Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
            f'{self.failure_end}[main {commit[:10]}]\n')
        (self.base / 'logs/auto-push.log').write_text(
            f'[1970-01-01T00:02:00+00:00] auto-push OK commit={commit[:10]} branch=main\n')
        source = {'id': self.alert_id, 'author': {'id': '1496296175014252634'},
                  'content': '', 'timestamp': '1970-01-01T00:01:30Z', 'embeds': [{
                      'title': 'Auto-push falhando', 'color': 15158332, 'fields': [{
                          'name': 'Último erro',
                          'value': 'auto-commit falhou [commit/push não iniciou; consultar auto-commit-watcher.log]'}]}]}
        notice = {'id': 'notice', 'author': {'id': '1496296175014252634'},
                  'content': '', 'timestamp': '1970-01-01T00:02:10Z', 'embeds': [{
                      'title': 'Auto-push restabelecido', 'color': 3066993, 'fields': [{
                          'name': 'Último commit OK', 'value': commit[:10]}]}]}
        receipt = dict(self.receipt, alert_id=source['id'], native_retry_commit=commit,
                       recovery_notice_id='notice')
        # This fixture covers the legacy exact-ID path independently of the
        # scheduled discovery contract exercised by the per-slot fixtures.
        with patch.dict(target.SCHEDULED_INDEX_NOTICES, {}, clear=True), \
             patch.object(target.subprocess, 'check_output', side_effect=[b'active', commit.encode()]), \
             patch.object(target.subprocess, 'run'), \
             patch('mgs_alert_transport.request', side_effect=[source, notice]) as get:
            result = target.index_lock_live_check(self.base, receipt)
        self.assertEqual(result['native_retry_commit'], commit)
        self.assertTrue(get.call_args_list[0].args[1].endswith('/' + self.alert_id))
        source['id'] = target.INDEX_ALERT
        with patch.object(target.subprocess, 'check_output', side_effect=[b'active', commit.encode()]), \
             patch.object(target.subprocess, 'run'), \
             patch('mgs_alert_transport.request', return_value=source):
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                target.index_lock_live_check(self.base, receipt)


class CurrentIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '86efe843bbb6734a0efbc5b4'
    alert_id = '1574619607724072962'


class November26IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'ae6dff3c0d514b3f8976d1a2'
    alert_id = '1575450070235619379'


class December08IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '035b519109b680bfbc526681'
    alert_id = '1580047874794983435'
    failure_start = '[2026-12-08 21:25:50] Flush do auto-commit: reason=batch_target batches=10 elapsed=549s\n'
    failure_end = '[2026-12-08 21:26:03] ERRO no commit (talvez nada novo)\n'

    def test_historical_lock_not_attributed_to_new_flush(self):
        log = ("Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
               + self.failure_start + 'fatal: other failure\n' + self.failure_end)
        self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))


class December18IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'e7b7e1e2bd5db78dfd727dd6'
    alert_id = '1583573603423752263'
    failure_start = '[2026-12-18 14:54:45] Flush do auto-commit: reason=max_wait batches=9 elapsed=600s\n'
    failure_end = '[2026-12-18 14:54:47] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_missing_original_lock_cannot_use_other_flushes(self):
        lock_error = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        later_flush = '[2026-12-18 15:00:42] Flush do auto-commit: reason=batch_target\n'
        for log in (
            lock_error + self.failure_start + 'fatal: another error\n' + self.failure_end + later_flush + lock_error,
            self.failure_start + later_flush + lock_error + self.failure_end,
            later_flush + lock_error,
        ):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))


class December18EveningIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '4e691155f9cebe06191d0dd8'
    alert_id = '1583660423142449185'
    failure_start = '[2026-12-18 20:40:51] Flush do auto-commit: reason=batch_target batches=10 elapsed=357s\n'
    failure_end = '[2026-12-18 20:40:52] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_later_flush_cannot_supply_original_lock_error(self):
        lock_error = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        later = '[2026-12-18 20:44:52] Flush do auto-commit: reason=batch_target\n'
        self.assertFalse(target.index_lock_failure_matches(
            self.failure_start + 'fatal: unrelated\n' + self.failure_end + later + lock_error,
            self.alert_id))

    def test_later_notice_commit_needs_native_push_before_notice_and_ancestry(self):
        from subprocess import CalledProcessError
        from unittest.mock import patch
        first, latest, remote = 'a' * 40, 'b' * 40, 'c' * 40
        logs = self.base / 'logs'
        logs.mkdir()
        (logs / 'auto-commit-watcher.log').write_text(
            self.failure_start + "Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
            + self.failure_end + f'[main {first[:10]}] native retry\n')
        push_log = logs / 'auto-push.log'
        source = {'id': self.alert_id, 'author': {'id': '1496296175014252634'},
                  'content': '', 'timestamp': '1970-01-01T00:01:30Z', 'embeds': [{
                      'title': 'Auto-push falhando', 'color': 15158332, 'fields': [{
                          'name': 'Último erro',
                          'value': 'auto-commit falhou [commit/push não iniciou; consultar auto-commit-watcher.log]'}]}]}
        notice = {'id': 'notice', 'author': source['author'], 'content': '',
                  'timestamp': '1970-01-01T00:02:15Z', 'embeds': [{
                      'title': 'Auto-push restabelecido', 'color': 3066993, 'fields': [{
                          'name': 'Último commit OK', 'value': f'`{latest[:10]}`'}]}]}
        receipt = dict(self.receipt, alert_id=self.alert_id, native_retry_commit=first,
                       recovery_notice_commit=latest, recovery_notice_id='notice')

        def run(latest_time, ancestry_fail=False):
            push_log.write_text(f'[1970-01-01T00:02:00Z] auto-push OK commit={first[:10]} branch=main\n'
                                f'[{latest_time}] auto-push OK commit={latest[:10]} branch=main\n')
            with patch.object(target.subprocess, 'check_output', side_effect=[b'active', remote.encode()]), \
                 patch.object(target.subprocess, 'run') as ancestry, \
                 patch('mgs_alert_transport.request', side_effect=[source, notice]):
                if ancestry_fail:
                    ancestry.side_effect = CalledProcessError(1, 'merge-base')
                evidence = target.index_lock_live_check(self.base, receipt)
            self.assertEqual([c.args[0][-2:] for c in ancestry.call_args_list],
                             [[first, latest], [latest, remote]])
            return evidence

        self.assertEqual(run('1970-01-01T00:02:10Z')['recovery_notice_commit'], latest)
        with self.assertRaisesRegex(ValueError, 'push outside'):
            run('1970-01-01T00:02:20Z')
        with self.assertRaises(CalledProcessError):
            run('1970-01-01T00:02:10Z', ancestry_fail=True)


class December19EveningIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '8cacc0ffc66c19007ab9cc58'
    alert_id = '1584056783582928967'
    failure_start = '[2026-12-19 22:41:30] Flush do auto-commit: reason=batch_target batches=10 elapsed=368s\n'
    failure_end = '[2026-12-19 22:41:32] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_previous_incident_and_later_flush_cannot_supply_lock_error(self):
        lock_error = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        old_start, old_end = target.INDEX_FAILURE_BOUNDS[target.DECEMBER_18_EVENING_INDEX_ALERT]
        old_incident = old_start + '\n' + lock_error + old_end + '\n'
        later = '[2026-12-19 22:46:38] Flush do auto-commit: reason=batch_target\n'
        for log in (old_incident, old_incident + self.failure_start + self.failure_end + later + lock_error,
                    self.failure_start + later + lock_error + self.failure_end):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            old_incident + self.failure_start + lock_error + self.failure_end, self.alert_id))


class December21MorningIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'b7f51adcb71a47f22d8f0bc8'
    alert_id = '1584536213774143643'
    failure_start = '[2026-12-21 06:38:44] Flush do auto-commit: reason=batch_target batches=10 elapsed=265s\n'
    failure_end = '[2026-12-21 06:38:45] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_earlier_or_later_flush_does_not_supply_failure_evidence(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = '[2026-12-21 06:34:18] Flush do auto-commit: reason=batch_target\n'
        later = '[2026-12-21 06:43:53] Flush do auto-commit: reason=batch_target\n'
        for log in (
            earlier + locked + self.failure_start + self.failure_end,
            self.failure_start + self.failure_end + later + locked,
            self.failure_start + later + locked + self.failure_end,
        ):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + locked + self.failure_start + locked + self.failure_end + later, self.alert_id))


class December22MorningIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '9de9a869dcc0651303ac0aca'
    alert_id = '1584951440999190529'
    failure_start = '[2026-12-22 10:05:51] Flush do auto-commit: reason=batch_target batches=10 elapsed=432s\n'
    failure_end = '[2026-12-22 10:05:53] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_exact_pre_alert_staging_failure_is_required(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = '[2026-12-22 09:58:31] Flush do auto-commit: reason=batch_target\n'
        later = '[2026-12-22 10:11:36] Flush do auto-commit: reason=batch_target\n'
        for log in (
            earlier + locked + self.failure_start + self.failure_end,
            self.failure_start + self.failure_end + later + locked,
            self.failure_start + later + locked + self.failure_end,
        ):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + locked + self.failure_start + locked + self.failure_end + later, self.alert_id))


class December22LateMorningIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'b4f2a779b346a1ecc0d4a231'
    alert_id = '1584966530859532299'
    failure_start = '[2026-12-22 11:09:48] Flush do auto-commit: reason=batch_target batches=10 elapsed=367s\n'
    failure_end = '[2026-12-22 11:09:50] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_incident_requires_its_own_staging_failure(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = December22MorningIndexLockContinuityTests
        old = earlier.failure_start + locked + earlier.failure_end
        later = '[2026-12-22 11:15:30] Flush do auto-commit: reason=batch_target\n'
        for log in (old, old + self.failure_start + self.failure_end,
                    self.failure_start + self.failure_end + later + locked,
                    self.failure_start + later + locked + self.failure_end):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            old + self.failure_start + locked + self.failure_end + later, self.alert_id))


class December22AfternoonIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '0d4fb32dafc55b84f557be1a'
    alert_id = '1585042031041052773'
    failure_start = '[2026-12-22 16:09:58] Flush do auto-commit: reason=max_wait batches=6 elapsed=600s\n'
    failure_end = '[2026-12-22 16:10:00] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_repeated_lock_must_be_in_original_flush(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = December22LateMorningIndexLockContinuityTests
        old = earlier.failure_start + locked + earlier.failure_end
        later = '[2026-12-22 16:20:00] Flush do auto-commit: reason=max_wait\n'
        exact = self.failure_start + locked + self.failure_end
        for log in (old, old + self.failure_start + self.failure_end,
                    self.failure_start + later + locked + self.failure_end,
                    self.failure_start + self.failure_end + later + locked):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(old + exact + later, self.alert_id))


class December22EveningIndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'c6932c1a7946aafc08ae3981'
    alert_id = '1585140178207514787'
    failure_start = '[2026-12-22 22:35:41] Flush do auto-commit: reason=batch_target batches=10 elapsed=393s\n'
    failure_end = '[2026-12-22 22:35:43] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_requires_same_flush_before_monitor_alert(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        past = December22AfternoonIndexLockContinuityTests
        earlier = past.failure_start + locked + past.failure_end
        later = '[2026-12-22 22:41:53] Flush do auto-commit: reason=batch_target\n'
        for log in (earlier, earlier + self.failure_start + self.failure_end,
                    self.failure_start + later + locked + self.failure_end,
                    self.failure_start + self.failure_end + later + locked):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + locked + self.failure_end + later, self.alert_id))


class December23IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'fe68fca08e9e1b36add0abc8'
    alert_id = '1585170381893926957'
    failure_start = '[2026-12-23 00:36:19] Flush do auto-commit: reason=batch_target batches=10 elapsed=380s\n'
    failure_end = '[2026-12-23 00:36:20] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_requires_failure_in_exact_pre_alert_flush(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier_start = '[2026-12-23 00:29:57] Flush do auto-commit: reason=max_wait\n'
        earlier_end = '[2026-12-23 00:29:59] ERRO no commit: staging falhou; lote preservado para retry\n'
        later_start = '[2026-12-23 00:44:30] Flush do auto-commit: reason=batch_target\n'
        later_end = '[2026-12-23 00:44:32] ERRO no commit: staging falhou; lote preservado para retry\n'
        earlier, later = earlier_start + locked + earlier_end, later_start + locked + later_end
        exact = self.failure_start + locked + self.failure_end
        for log in (earlier + later, earlier + self.failure_start + self.failure_end + later,
                    earlier + self.failure_start + later + self.failure_end):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(earlier + exact + later, self.alert_id))


class December23At0141IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '4ec30c557e3c3c58e8582241'
    alert_id = '1585185479299698692'
    failure_start = '[2026-12-23 01:36:36] Flush do auto-commit: reason=batch_target batches=10 elapsed=314s\n'
    failure_end = '[2026-12-23 01:36:42] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_same_day_prior_alert_and_post_alert_flush_cannot_supply_failure(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        previous = December23IndexLockContinuityTests
        old = previous.failure_start + locked + previous.failure_end
        later = ('[2026-12-23 01:42:46] Flush do auto-commit: reason=batch_target\n'
                 + locked + '[2026-12-23 01:42:48] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (old + later, old + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            old + self.failure_start + locked + self.failure_end + later, self.alert_id))


class December23At0326IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'bb5ca9e7ed9704cde4212df2'
    alert_id = '1585211898595508255'
    failure_start = '[2026-12-23 03:21:52] Flush do auto-commit: reason=batch_target batches=10 elapsed=297s\n'
    failure_end = '[2026-12-23 03:21:54] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_earlier_occurrence_and_later_flush_cannot_substitute_for_original(self):
        locked = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        previous = December23At0141IndexLockContinuityTests
        old = previous.failure_start + locked + previous.failure_end
        later = ('[2026-12-23 03:31:54] Flush do auto-commit: reason=max_wait\n'
                 + locked + '[2026-12-23 03:32:04] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (old + later, old + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            old + self.failure_start + locked + self.failure_end + later, self.alert_id))


class December23At0511IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'c7339933493cb32f0689e6f4'
    alert_id = '1585238330222579739'
    failure_start = '[2026-12-23 05:08:52] Flush do auto-commit: reason=batch_target batches=10 elapsed=378s\n'
    failure_end = '[2026-12-23 05:08:54] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_adjacent_failures_do_not_substitute_for_the_pre_alert_flush(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = ('[2026-12-23 05:02:19] Flush do auto-commit: reason=max_wait\n'
                   + lock + '[2026-12-23 05:02:21] ERRO no commit: staging falhou; lote preservado para retry\n')
        later = ('[2026-12-23 05:15:02] Flush do auto-commit: reason=batch_target\n'
                 + lock + '[2026-12-23 05:15:06] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (earlier + later, earlier + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            with self.subTest(log=log):
                self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December23At0941IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '0d03578cac1f242a6a46aa90'
    alert_id = '1585306275384791043'
    failure_start = '[2026-12-23 09:35:09] Flush do auto-commit: reason=max_wait batches=1 elapsed=600s\n'
    failure_end = '[2026-12-23 09:35:17] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_adjacent_failed_flushes_cannot_substitute_for_original(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        previous = December23At0511IndexLockContinuityTests
        earlier = previous.failure_start + lock + previous.failure_end
        later = ('[2026-12-23 09:45:17] Flush do auto-commit: reason=max_wait\n'
                 + lock + '[2026-12-23 09:45:19] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (earlier + later, earlier + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December23At1041IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '6fa5ed9375b8e2e143134e57'
    alert_id = '1585321377529860158'
    failure_start = '[2026-12-23 10:39:13] Flush do auto-commit: reason=max_wait batches=6 elapsed=600s\n'
    failure_end = '[2026-12-23 10:39:16] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_other_flushes_cannot_certify_this_alert(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        previous = December23At0941IndexLockContinuityTests
        old = previous.failure_start + lock + previous.failure_end
        later = '[2026-12-23 10:49:16] Flush do auto-commit: reason=max_wait\n' + lock
        for log in (old + later, old + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            old + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December23At1141IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '457d8b591d644123e2cdb0c4'
    alert_id = '1585336470766485636'
    failure_start = '[2026-12-23 11:39:38] Flush do auto-commit: reason=max_wait batches=8 elapsed=600s\n'
    failure_end = '[2026-12-23 11:39:40] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_only_failure_before_alert_binds_this_occurrence(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        previous = December23At1041IndexLockContinuityTests
        old = previous.failure_start + lock + previous.failure_end
        later = ('[2026-12-23 11:49:43] Flush do auto-commit: reason=max_wait\n'
                 + lock + '[2026-12-23 11:49:46] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (old + later, old + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            old + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December23At1641IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'f058b5cda5eca29d9549aa5f'
    alert_id = '1585411972789440613'
    failure_start = '[2026-12-23 16:37:47] Flush do auto-commit: reason=batch_target batches=10 elapsed=348s\n'
    failure_end = '[2026-12-23 16:37:49] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_only_last_pre_alert_failed_flush_binds_occurrence(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = ('[2026-12-23 16:31:57] Flush do auto-commit: reason=max_wait\n'
                   + lock + '[2026-12-23 16:31:59] ERRO no commit: staging falhou; lote preservado para retry\n')
        later = ('[2026-12-23 16:43:18] Flush do auto-commit: reason=batch_target\n'
                 + lock + '[2026-12-23 16:43:20] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (earlier + later, earlier + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December23At1941IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '45d64cda3645fc1e85fcbdf4'
    alert_id = '1585457272111501534'
    failure_start = '[2026-12-23 19:40:51] Flush do auto-commit: reason=batch_target batches=10 elapsed=299s\n'
    failure_end = '[2026-12-23 19:40:53] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_only_last_pre_alert_failed_flush_binds_occurrence(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = ('[2026-12-23 19:35:47] Flush do auto-commit: reason=batch_target\n'
                   + lock + '[2026-12-23 19:35:52] ERRO no commit: staging falhou; lote preservado para retry\n')
        later = ('[2026-12-23 19:47:18] Flush do auto-commit: reason=batch_target\n'
                 + lock + '[2026-12-23 19:47:20] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (earlier + later, earlier + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December24At0041IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'b6bed9bc6b6da20f3123d4b3'
    alert_id = '1585532766471200841'
    failure_start = '[2026-12-24 00:35:03] Flush do auto-commit: reason=batch_target batches=10 elapsed=222s\n'
    failure_end = '[2026-12-24 00:35:05] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_adjacent_failed_flushes_cannot_substitute_for_original(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = ('[2026-12-24 00:31:20] Flush do auto-commit: reason=max_wait\n'
                   + lock + '[2026-12-24 00:31:21] ERRO no commit: staging falhou; lote preservado para retry\n')
        later = ('[2026-12-24 00:41:35] Flush do auto-commit: reason=batch_target\n'
                 + lock + '[2026-12-24 00:41:37] ERRO no commit: staging falhou; lote preservado para retry\n')
        for log in (earlier + later, earlier + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December24At0226IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '8df0f3a07083911ffdbddc92'
    alert_id = '1585559191219605515'
    failure_start = '[2026-12-24 02:21:51] Flush do auto-commit: reason=batch_target batches=10 elapsed=270s\n'
    failure_end = '[2026-12-24 02:21:53] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_requires_lock_error_between_the_exact_flush_boundaries(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        prior = December24At0041IndexLockContinuityTests
        earlier = prior.failure_start + lock + prior.failure_end
        later_start = '[2026-12-24 02:31:53] Flush do auto-commit: reason=max_wait batches=5 elapsed=600s\n'
        for log in (earlier, earlier + self.failure_start + self.failure_end + later_start + lock,
                    self.failure_start + later_start + lock + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later_start, self.alert_id))


class December24At0356IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '92edc95241947f844c337dad'
    alert_id = '1585581850116497459'
    failure_start = '[2026-12-24 03:52:43] Flush do auto-commit: reason=batch_target batches=10 elapsed=285s\n'
    failure_end = '[2026-12-24 03:52:45] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_persistent_lock_requires_the_last_pre_alert_failed_flush(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = ('[2026-12-24 03:47:55] Flush do auto-commit: reason=max_wait\n' + lock
                   + '[2026-12-24 03:47:58] ERRO no commit: staging falhou; lote preservado para retry\n')
        later = ('[2026-12-24 03:58:53] Flush do auto-commit: reason=batch_target\n' + lock
                 + '[2026-12-24 03:58:55] ERRO no commit: staging falhou; lote preservado para retry\n')
        self.assertFalse(target.index_lock_failure_matches(earlier + later, self.alert_id))
        self.assertFalse(target.index_lock_failure_matches(
            earlier + self.failure_start + self.failure_end + later, self.alert_id))
        self.assertFalse(target.index_lock_failure_matches(
            self.failure_start + later + self.failure_end, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December24At0441IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = 'deb779c501862c19ec5b731f'
    alert_id = '1585593171113414727'
    failure_start = '[2026-12-24 04:39:02] Flush do auto-commit: reason=max_wait batches=4 elapsed=600s\n'
    failure_end = '[2026-12-24 04:39:06] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_only_the_last_pre_alert_flush_can_certify_this_incident(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        prior = ('[2026-12-24 04:28:58] Flush do auto-commit: reason=max_wait\n' + lock
                 + '[2026-12-24 04:29:01] ERRO no commit: staging falhou; lote preservado para retry\n')
        next_flush = '[2026-12-24 04:49:06] Flush do auto-commit: reason=max_wait\n'
        for log in (prior, prior + self.failure_start + self.failure_end + next_flush + lock,
                    self.failure_start + next_flush + lock + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            prior + self.failure_start + lock + self.failure_end + next_flush, self.alert_id))


class December25At0041IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '04d7c0fceed8aaec98d9a823'
    alert_id = '1585895150708858981'
    failure_start = '[2026-12-25 00:40:41] Flush do auto-commit: reason=batch_target batches=10 elapsed=227s\n'
    failure_end = '[2026-12-25 00:40:42] ERRO no commit: staging falhou; lote preservado para retry'

    def test_requires_raw_lock_error_in_the_exact_pre_alert_flush(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        prior = ('[2026-12-25 00:36:52] Flush do auto-commit: reason=batch_target\n' + lock
                 + '[2026-12-25 00:36:54] ERRO no commit: staging falhou; lote preservado para retry\n')
        later = '[2026-12-25 00:46:03] Flush do auto-commit: reason=batch_target\n' + lock
        for log in (prior, prior + self.failure_start + self.failure_end + '\n' + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            prior + self.failure_start + lock + self.failure_end + '\n' + later, self.alert_id))


class December25At1441IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '863c543354ffbea720809b8c'
    alert_id = '1586106542372167695'
    failure_start = '[2026-12-25 14:40:01] Flush do auto-commit: reason=batch_target batches=10 elapsed=220s\n'
    failure_end = '[2026-12-25 14:40:07] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_only_the_exact_pre_alert_flush_supplies_lock_evidence(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        prior = '[2026-12-25 14:36:18] Flush do auto-commit: reason=batch_target\n' + lock
        later = '[2026-12-25 14:44:19] Flush do auto-commit: reason=batch_target\n' + lock
        for log in (prior + later, prior + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            prior + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December25At1241IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '08381f6066a932aad212b45d'
    alert_id = '1586076347074089063'
    failure_start = '[2026-12-25 12:36:18] Flush do auto-commit: reason=batch_target batches=10 elapsed=589s\n'
    failure_end = '[2026-12-25 12:36:20] ERRO no commit: staging falhou; lote preservado para retry\n'

    def test_adjacent_failed_flushes_cannot_substitute_for_original(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = December25At0041IndexLockContinuityTests
        prior = earlier.failure_start + lock + earlier.failure_end
        later = '[2026-12-25 12:41:33] Flush do auto-commit: reason=batch_target\n' + lock
        for log in (prior + later, prior + self.failure_start + self.failure_end + later,
                    self.failure_start + later + self.failure_end):
            self.assertFalse(target.index_lock_failure_matches(log, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(
            prior + self.failure_start + lock + self.failure_end + later, self.alert_id))


class December25At1541IndexLockContinuityTests(RepeatedIndexLockContinuityTests):
    operation_key = '96532e7939c069b3be848550'
    alert_id = '1586121647390466189'
    failure_start = '[2026-12-25 15:36:52] Flush do auto-commit: reason=batch_target batches=10 elapsed=398s\n'
    failure_end = '[2026-12-25 15:36:56] ERRO no commit: staging falhou; lote preservado para retry\n'
    source_stamp = '2026-12-25T15:41:09-05:00'
    first_push_stamp = '2026-12-25T16:02:00-05:00'
    latest_push_stamp = '2026-12-25T16:10:10-05:00'
    notice_stamp = '2026-12-25T16:11:10-05:00'
    other_slot = '2026-12-25T16:26:10-05:00'
    failures = '2'

    def setUp(self):
        super().setUp()
        self.receipt['recovery_notice_id'] = 'validated-fixture-notice'

    def test_missing_notice_remains_unverified_before_scheduled_tick(self):
        self.receipt.pop('recovery_notice_id')
        self.assertFalse(self.observe(lambda *args: self.fail('pre-slot live probe'))['verified'])

    def test_scheduled_discovery_and_exact_readback(self):
        from copy import deepcopy
        from datetime import datetime
        from unittest.mock import patch
        first, latest, remote = 'a'*40, 'b'*40, 'c'*40
        source_stamp = self.source_stamp
        source_at = datetime.fromisoformat(source_stamp).timestamp()
        push_stamp = self.latest_push_stamp
        logs = self.base / 'logs'; logs.mkdir()
        (logs / 'auto-commit-watcher.log').write_text(self.failure_start
            + "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
            + self.failure_end + f'[main {first[:10]}] native retry\n')
        (logs / 'auto-push.log').write_text(
            f'[{self.first_push_stamp}] auto-push OK commit={first[:10]} branch=main\n'
            f'[{push_stamp}] auto-push OK commit={latest[:10]} branch=main\n')
        bot = {'id': '1496296175014252634'}
        source = {'id': self.alert_id, 'author': bot, 'content': '', 'timestamp': source_stamp,
                  'embeds': [{'title': 'Auto-push falhando', 'color': 15158332, 'fields': [
                      {'name': 'Falhas consecutivas', 'value': self.failures},
                      {'name': 'Último erro', 'value': 'auto-commit falhou [commit/push não iniciou; consultar auto-commit-watcher.log]'}]}]}
        notice = {'id': '1586129173183143936', 'author': bot, 'content': '', 'mentions': [],
                  'channel_id': '1498132022634483894', 'timestamp': self.notice_stamp,
                  'embeds': [{'title': 'Auto-push restabelecido', 'color': 3066993, 'fields': [
                      {'name': 'Último commit OK', 'value': f'`{latest[:10]}`'},
                      {'name': 'Falhas anteriores', 'value': self.failures}, {'name': 'Horário', 'value': push_stamp}]}]}
        receipt = dict(self.receipt, operation_key=self.operation_key, alert_id=self.alert_id,
                       native_retry_commit=first, recovery_not_before=source_at)
        receipt.pop('recovery_notice_id', None)
        wrong = deepcopy(notice); wrong['timestamp'] = self.other_slot
        wrong_count = deepcopy(notice); wrong_count['embeds'][0]['fields'][1]['value'] = '9'
        for candidates, exact, failure in (([wrong, notice], notice, None),
                ([wrong], notice, 'missing or ambiguous'), ([notice, notice], notice, 'missing or ambiguous'),
                ([wrong_count], notice, 'missing or ambiguous'), ([notice], wrong, 'readback mismatch'),
                ([notice], wrong_count, 'readback mismatch')):
            with self.subTest(failure=failure), \
                 patch.object(target.subprocess, 'check_output', side_effect=[b'active', latest.encode(), remote.encode()]), \
                 patch.object(target.subprocess, 'run') as ancestry, \
                 patch('mgs_alert_transport.request', side_effect=[source, candidates, exact]) as get:
                if failure:
                    with self.assertRaisesRegex(ValueError, failure):
                        target.index_lock_live_check(self.base, receipt)
                else:
                    evidence = target.index_lock_live_check(self.base, receipt)
                    self.assertEqual(evidence['recovery_notice_get_verified'], notice['id'])
                    self.assertEqual([call.args[0][-2:] for call in ancestry.call_args_list],
                                     [[first, latest], [latest, remote]])
                    self.assertTrue(get.call_args.args[1].endswith('/' + notice['id']))
                self.assertTrue(all(call.args[0] == 'GET' for call in get.call_args_list))

    def test_adjacent_failure_does_not_supply_lock_error(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        later = '[2026-12-25 15:41:52] Flush do auto-commit: reason=batch_target\n' + lock
        self.assertFalse(target.index_lock_failure_matches(self.failure_start + self.failure_end + later, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(self.failure_start + lock + self.failure_end + later, self.alert_id))


class December25At2041IndexLockContinuityTests(December25At1541IndexLockContinuityTests):
    operation_key = 'dd4ac5496e55dd13f5b42f41'
    alert_id = '1586197144606605334'
    failure_start = '[2026-12-25 20:39:33] Flush do auto-commit: reason=batch_target batches=10 elapsed=222s\n'
    failure_end = '[2026-12-25 20:39:35] ERRO no commit: staging falhou; lote preservado para retry\n'
    source_stamp = '2026-12-25T20:41:09-05:00'
    first_push_stamp = '2026-12-25T20:49:00-05:00'
    latest_push_stamp = '2026-12-25T20:55:00-05:00'
    notice_stamp = '2026-12-25T20:56:10-05:00'
    other_slot = '2026-12-25T21:11:10-05:00'
    failures = '1'
    observation_now = 1798250190  # 20:56:30 ET

    def setUp(self):
        super().setUp()
        self.state['last_check'] = '2026-12-25T20:56:02-05:00'
        self.save()

    def test_missing_notice_remains_unverified_before_scheduled_tick(self):
        self.state['last_check'] = '2026-12-25T20:55:59-05:00'
        self.save()
        self.assertFalse(self.observe(lambda *args: self.fail('pre-slot live probe'))['verified'])

    def test_old_monitor_not_green(self):
        self.receipt['recovery_not_before'] = self.observation_now
        self.save()
        self.assertFalse(self.observe()['verified'])


class December25At2141IndexLockContinuityTests(December25At2041IndexLockContinuityTests):
    operation_key = '8d43882e94bd4f625fece0e2'
    alert_id = '1586212243333456055'
    failure_start = '[2026-12-25 21:39:52] Flush do auto-commit: reason=batch_target batches=10 elapsed=250s\n'
    failure_end = '[2026-12-25 21:39:53] ERRO no commit: staging falhou; lote preservado para retry\n'
    source_stamp = '2026-12-25T21:41:09-05:00'
    first_push_stamp = '2026-12-25T21:50:00-05:00'
    latest_push_stamp = '2026-12-25T21:55:00-05:00'
    notice_stamp = '2026-12-25T21:56:10-05:00'
    other_slot = '2026-12-25T22:11:10-05:00'
    observation_now = 1798253790  # 21:56:30 ET

    def setUp(self):
        super().setUp()
        self.state['last_check'] = '2026-12-25T21:56:02-05:00'
        self.save()

    def test_missing_notice_remains_unverified_before_scheduled_tick(self):
        self.state['last_check'] = '2026-12-25T21:55:59-05:00'
        self.save()
        self.assertFalse(self.observe(lambda *args: self.fail('pre-slot live probe'))['verified'])

    def test_neighbouring_flushes_do_not_certify_this_alert(self):
        lock = "fatal: Unable to create '/root/mgs-agent/.git/index.lock': File exists.\n"
        earlier = '[2026-12-25 21:35:40] Flush do auto-commit: reason=batch_target\n' + lock
        later = '[2026-12-25 21:44:01] Flush do auto-commit: reason=batch_target\n' + lock
        self.assertFalse(target.index_lock_failure_matches(earlier + later, self.alert_id))
        self.assertFalse(target.index_lock_failure_matches(earlier + self.failure_start + self.failure_end + later, self.alert_id))
        self.assertTrue(target.index_lock_failure_matches(earlier + self.failure_start + lock + self.failure_end + later, self.alert_id))


if __name__ == '__main__':
    unittest.main()
