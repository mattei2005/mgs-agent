# pyright: reportMissingImports=false
import copy
import json
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from typing import Any

BASE = Path('/root/mgs-agent')
sys.path.insert(0, str(BASE / 'scripts'))
import mgs_sb_revenue_continuity as adapter
import mgs_automation_supervisor as supervisor
from mgs_automation_continuity import Queue

KEY = 'd84eb6aaf2efe7742303e905'
SOURCE = 'alert:1577675480759402648'

class DecemberRevenueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / 'reports/automation-recovery' / KEY
        self.root.mkdir(parents=True)
        (self.base / 'data').mkdir()
        (self.base / 'scripts').mkdir()
        for name in ('checkpoint.json', 'expected-column.json'):
            (self.root / name).write_bytes((BASE / 'reports/automation-recovery' / KEY / name).read_bytes())
        script = 'sync-sb-messenger-revenue-sheet.py'
        # An exact historical receipt tests the historical runner, not HEAD.
        (self.base / 'scripts' / script).write_bytes(subprocess.check_output(
            ['git', 'show', f'e75d436c19:scripts/{script}'], cwd=BASE,
        ))
        self.receipt = json.loads((self.root / 'checkpoint.json').read_text())
        self.state = self.receipt['canonical_state']
        self.save_state()
        expected = json.loads((self.root / 'expected-column.json').read_text())
        self.values: list[list[Any]] = [['RECEITA 7 DIAS']] + [[] for _ in range(expected['row_count'] - 1)]
        for row, value in expected['values'].items():
            self.values[int(row) - 1] = [float(value)]

    def save_state(self):
        (self.base / 'data/sb-messenger-revenue-sheet-sync-state.json').write_text(json.dumps(self.state))

    def observe(self):
        return adapter.observation(base=self.base, key=KEY, reader=lambda n: copy.deepcopy(self.values), queue_path=None)

    def test_exact_occurrence(self):
        result = self.observe()
        self.assertTrue(result['verified'])
        self.assertEqual(result['target'], SOURCE)
        self.assertEqual(result['evidence']['written_rows'], 137)
        self.assertEqual(result['evidence']['written_total'], '1015.47')

    def test_wrong_header(self):
        self.values[0] = ['RECEITA 3 DIAS']
        self.assertFalse(self.observe()['verified'])

    def test_cell_drift(self):
        row = next(i for i in range(1, len(self.values)) if self.values[i])
        self.values[row][0] += 1
        self.assertFalse(self.observe()['verified'])

    def test_later_period(self):
        self.state['period_end'] = '2026-12-03'
        self.save_state()
        self.assertFalse(self.observe()['verified'])

    def test_other_occurrence_receipt(self):
        self.receipt['operation_id'] = adapter.KEY
        (self.root / 'checkpoint.json').write_text(json.dumps(self.receipt))
        self.assertFalse(self.observe()['verified'])

    def test_source_drift(self):
        with (self.base / 'scripts/sync-sb-messenger-revenue-sheet.py').open('a') as f:
            f.write('\n# drift\n')
        self.assertFalse(self.observe()['verified'])

    def test_supervisor_closes_without_business_replay(self):
        q = Queue(self.base / 'queue.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue(SOURCE, {'kind': 'alert', 'profile': 'zeus'}, 'fixture', now=100)
        supervisor.drive(q, {SOURCE: self.observe()}, lambda *a: self.fail('business replay'), lambda: False, lambda s: False, lambda *a: None, now=200)
        self.assertEqual(q.get(row['key'])['state'], 'completed_validated')

    def test_decision_gate_preserved(self):
        q = Queue(self.base / 'queue.sqlite3')
        self.addCleanup(q.close)
        row = q.enqueue(SOURCE, {'kind': 'alert'}, 'fixture', now=100)
        q.defer(row['key'], 'blocked_decision', 'fixture', now=100)
        supervisor.drive(q, {SOURCE: self.observe()}, lambda *a: self.fail('business replay'), lambda: False, lambda s: False, lambda *a: None, now=200)
        self.assertEqual(q.get(row['key'])['state'], 'blocked_decision')

if __name__ == '__main__':
    unittest.main()
