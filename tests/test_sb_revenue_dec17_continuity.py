"""Recovery must certify the exact December 17 Sheet write, without replay."""
# pyright: reportMissingImports=false
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import mgs_automation_supervisor as supervisor
import mgs_sb_revenue_continuity as adapter
from mgs_automation_continuity import Queue

KEY = '538052986cbf31fe2255d28a'
ALERT = '1583111301587271804'
SOURCE = 'alert:' + ALERT
ENQUEUED = 1797514399.1719162


class December17RevenueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.runs = self.base / 'private'
        self.root = self.runs / KEY
        self.root.mkdir(parents=True)
        self.state_path = self.base / 'data/sb-messenger-revenue-sheet-sync-state.json'
        self.state_path.parent.mkdir()
        script = self.base / 'scripts/sync-sb-messenger-revenue-sheet.py'
        script.parent.mkdir()
        script.write_bytes(b'# test-only native runner\n')
        script_sha = hashlib.sha256(script.read_bytes()).hexdigest()
        cells = {'row_count': 242, 'values': {'2': '5.50', '4': '0.00'}}
        frozen = self.root / 'expected-column.json'
        frozen.write_text(json.dumps(cells))
        self.patch = patch.dict(adapter.RECOVERIES[KEY], {
            'script_sha': script_sha, 'sha': hashlib.sha256(frozen.read_bytes()).hexdigest(),
        })
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.values = [['RECEITA 7 DIAS'], [5.50], [], [0]]
        self.state = {'status': 'SYNC_OK', 'readback': 'exact_cents_ok',
                      'started_at_et': '2026-12-17T08:45:17-05:00', 'completed_at_et': '2026-12-17T08:45:23-05:00',
                      'period_start': '2026-12-11', 'period_end': '2026-12-17', 'days': 7,
                      'includes_current_day': True, 'current_day_partial': True,
                      'written_rows': 2, 'written_total': '5.50'}
        self.receipt = {'operation_id': KEY, 'alert_id': ALERT, 'status': 'business_validated',
                        'authority_message_id': '1572624743071350866', 'script_sha256': script_sha,
                        'target': {'sheet_id': adapter.SHEET, 'tab': 'Migracao 22/06', 'gid': 542936436, 'column': 'C'},
                        'canonical_state': self.state, 'other_columns_formulas_preserved': True}
        self.store()
        self.q = Queue(self.base / 'queue.sqlite3')
        self.addCleanup(self.q.close)
        source = {'kind': 'alert', 'profile': 'zeus', 'alert_id': ALERT, 'alert_channel': '1498132022634483894'}
        row = self.q.enqueue(SOURCE, source, 'fixture', now=ENQUEUED)
        self.assertEqual(row['key'], KEY)

    def store(self):
        self.state_path.write_text(json.dumps(self.state))
        (self.root / 'closure.json').write_text(json.dumps(self.receipt))

    def observe(self):
        return adapter.observation(base=self.base, key=KEY, run_root=self.runs,
                                   queue_path=self.base / 'queue.sqlite3', reader=lambda _: self.values)

    def test_exact_read_closes_without_replay_or_new_business_writer(self):
        obs = self.observe()
        self.assertTrue(obs['verified'])
        self.assertEqual(obs['target'], SOURCE)
        supervisor.drive(self.q, {SOURCE: obs}, lambda *a: self.fail('replayed'),
                         lambda: False, lambda _: False, lambda *a: None, now=ENQUEUED + 1000)
        self.assertEqual(self.q.get(KEY)['state'], 'completed_validated')
        self.assertIsNone(self.observe())

    def test_earlier_execution_cannot_certify_same_date(self):
        self.state['started_at_et'] = '2026-12-17T08:17:01-05:00'
        self.store()
        self.assertFalse(self.observe()['verified'])

    def test_later_date_cannot_certify_original_partial_window(self):
        self.state['completed_at_et'] = '2026-12-18T00:00:01-05:00'
        self.store()
        self.assertFalse(self.observe()['verified'])

    def test_same_total_and_count_with_different_rows_fails(self):
        self.values[2], self.values[3] = self.values[3], self.values[2]
        self.assertFalse(self.observe()['verified'])

    def test_previous_alert_receipt_fails(self):
        self.receipt['alert_id'] = '1577675480759402648'
        self.store()
        self.assertFalse(self.observe()['verified'])

    def test_failed_get_defers_readback_without_another_worker(self):
        self.values[1] = [5]
        verifier = adapter.verification_only
        with patch.object(adapter, 'verification_only', side_effect=lambda *a: verifier(*a, run_root=self.runs)):
            supervisor.drive(self.q, {SOURCE: self.observe()}, lambda *a: self.fail('replayed'),
                             lambda: False, lambda _: False, lambda *a: None, now=ENQUEUED + 1000)
        self.assertEqual(self.q.get(KEY)['state'], 'verifying')
        self.assertEqual(self.q.get(KEY)['cause'], 'revenue_readback_pending')


if __name__ == '__main__':
    unittest.main()
