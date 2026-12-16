from argparse import Namespace
from datetime import date, datetime
import importlib.util
from pathlib import Path
import time
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent
STAGE = ROOT / 'candidate'
S = importlib.util.spec_from_file_location('candidate_daily', STAGE / 'shein-campaign-creation-daily.py')
m = importlib.util.module_from_spec(S)
S.loader.exec_module(m)
P = m.load(STAGE / 'shein-campaign-creation-daily.json')
P['approved_selection'] = str(STAGE / Path(P['approved_selection']).name)
A = m.load(P['approved_selection'])['accounts']
DAY = date.fromisoformat(P['rejections']['first_day'])
AT = datetime.combine(DAY, datetime.min.time(), m.NY).replace(hour=22, minute=1)
START, CUTOFF = m.period(AT, True)


def account(a):
    return {**a, 'brand': a['name'].split('-')[0], 'ids': [], 'after': None, 'used_cursors': [], 'complete': False, 'identity_verified': True}


def ad(a, n='123', **overrides):
    return {'id': n, 'account_id': a['account_id'], 'effective_status': 'DISAPPROVED', **overrides}


def snapshot():
    return {'start': START.isoformat(), 'cutoff': CUTOFF.isoformat(), 'accounts': [
        {**account(a), 'manager': a['manager_name'], 'campaigns': [], 'complete': True} for a in A]}


class Discord:
    def __init__(self):
        self.posts = []; self.gets = []
    def call(self, method, path, payload=None):
        if method == 'POST':
            self.posts.append(payload)
            return {'id': str(len(self.posts))}
        if '/messages/' in path:
            mid = int(path.rsplit('/', 1)[-1]); self.gets.append(mid)
            return {'channel_id': P['destination_thread_id'], 'author': {'id': m.BOT_ID}, 'content': self.posts[mid - 1]['content']}
        return {'guild_id': P['destination_guild_id']}
    def verify(self, bindings):
        return {'bindings': bindings}


class CandidateTests(unittest.TestCase):
    def test_scope_44_catalog_projection_and_not_future_rows(self):
        catalog = m.load(m.BASE / P['catalog'])['accounts']
        extra = {'account_id': '9999991', 'name': 'OUTSIDE'}
        original = m.load
        with patch.object(m, 'load', side_effect=lambda p: {'accounts':[extra, *catalog]} if p == m.BASE / P['catalog'] else original(p)), \
             patch.object(m.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='{"allowed":true}')) as checker:
            self.assertEqual(len(m.resolve(P)), 44)
            calls = [c.args[0][3] for c in checker.call_args_list if c.args[0][2] == 'check-account']
            self.assertCountEqual(calls, [a['account_id'] for a in A])

    def test_legacy_day_or_checkpoint_does_not_change_scope(self):
        with TemporaryDirectory(dir=ROOT) as temp:
            root = Path(temp)
            self.assertEqual(m.effective_policy(P, date(2026, 12, 15), root)['expected_account_count'], 38)
            self.assertEqual(m.effective_policy(P, DAY, root)['expected_account_count'], 44)
            m.save(root / 'snapshot.json', {'accounts': [{}] * 38})
            self.assertIsNone(m.effective_policy(P, DAY, root)['rejections'])
        self.assertEqual((CUTOFF.hour, CUTOFF.minute), (18, 8))
        self.assertEqual(P['publication_time'], [22, 0])

    def test_page_atomic_dedupes_and_validates_status_account_cursor(self):
        row = account(A[0]); sample = ad(row)
        m.add_rejection_page(row, {'data': [sample, sample], 'paging': {'next':'not-used', 'cursors':{'after':'c1'}}})
        self.assertEqual(row['ids'], ['123']); self.assertFalse(row['complete'])
        for body, msg in (({'data':[ad(row, '456', effective_status='WITH_ISSUES')]}, 'AD_STATUS_MISMATCH'),
                          ({'data':[ad(row, '456', account_id='other')]}, 'AD_ACCOUNT_MISMATCH'),
                          ({'data':[ad(row, '456')], 'paging': {'next':'not-used', 'cursors':{'after':'c1'}}}, 'REPEATED_AD_CURSOR')):
            with self.assertRaisesRegex(AssertionError, msg): m.add_rejection_page(row, body)
            self.assertEqual(row['ids'], ['123'])
        m.add_rejection_page(row, {'data': [sample, ad(row, '456')]})
        self.assertEqual(row['ids'], ['123','456']); self.assertTrue(row['complete'])

    def test_retry_only_incomplete_by_account_and_cursor(self):
        rows = [account(a) for a in A[:3]]; rows[2]['identity_verified'] = False
        first, second = rows[:2]
        pages = iter([[{'code':200,'body':{'data':[ad(first)],'paging':{'next':'x','cursors':{'after':'c'}}}}, {'code':403,'body':{}}],
                      [{'code':200,'body':{'data':[ad(first)]}}], [{'code':200,'body':{'data':[]}}]])
        runner = SimpleNamespace(batch=Mock(side_effect=lambda req: next(pages)))
        m.collect_rejections(runner, rows, 3)
        calls = [c.args[0] for c in runner.batch.call_args_list]
        self.assertEqual([[r['name'] for r in call] for call in calls], [[first['account_id'],second['account_id']],[first['account_id']],[second['account_id']]])
        self.assertEqual(calls[1][0]['params']['after'], 'c')
        self.assertTrue(all(r['params']['effective_status'] == '["DISAPPROVED"]' for call in calls for r in call))
        self.assertTrue(first['complete']); self.assertTrue(second['complete']); self.assertFalse(rows[2]['complete'])

    def test_render_44_and_distinguishes_zero_and_nd(self):
        rows = [account(a) for a in A]
        for i, a in enumerate(rows):
            a.update(complete=i<43, ids=[str(i)] if i % 2 == 0 else [])
        text, covered, observed = m.render_rejections(rows, P, AT, AT)
        self.assertEqual(covered, 43); self.assertEqual(observed, 22)
        self.assertIn('Parcial confirmado', text); self.assertIn('n/d', text)
        self.assertTrue(any(row.endswith(' 0') for row in text.splitlines()))
        self.assertEqual(len(text.splitlines()[5:-1]), 44)

    def test_projection_cannot_expand_sheet_or_map_wrong_identity(self):
        sheet = SimpleNamespace(config=lambda:m.load(m.BASE/'data/ares/meta-ads/policies/campaign-creation-sheet.json'))
        snap = snapshot(); result = m.sheet_projection(snap, sheet)
        self.assertEqual(len(snap['accounts']),44); self.assertEqual(len(result['accounts']),38)
        result['accounts'][0]['name'] = 'WRONG'
        with self.assertRaisesRegex(AssertionError, 'SHEET_PROJECTION_IDENTITY'):
            m.sheet_projection(snap, sheet)

    def test_scheduled_path_orders_two_exact_get_deliveries_and_no_duplicate(self):
        d = Discord(); snap = snapshot()
        def batch(req): return [{'name':r['name'], 'code':200, 'body':{'data':[]}} for r in req]
        runner = SimpleNamespace(collect=Mock(return_value=snap), batch=Mock(side_effect=batch))
        with TemporaryDirectory(dir=ROOT) as temp, patch.object(m, 'STATE', Path(temp)), \
             patch.object(m, 'POLICY', 'staged'), patch.object(m, 'now', return_value=AT), \
             patch.object(m, 'resolve', return_value=A), patch.object(m, 'Collector', return_value=runner), \
             patch.object(m, 'module', return_value=SimpleNamespace(Discord=lambda:d)), \
             patch.object(m, 'signal'), patch.object(m, 'update_creation_sheet') as sheet:
            original = m.load
            with patch.object(m, 'load', side_effect=lambda path:P if path == 'staged' else original(path)):
                args = Namespace(scheduled=True, publish_test=False)
                root = Path(temp) / DAY.isoformat()
                m.save(root/'snapshot.json', snap)
                self.assertEqual(m.main(args), 0)
                self.assertEqual([m.load(root/'outbox.json')['status'],m.load(root/'rejections/outbox.json')['status']], ['GET_VERIFIED']*2)
                self.assertIn('Campanhas novas', d.posts[0]['content']); self.assertIn('Anúncios SHEIN reprovados', d.posts[1]['content'])
                self.assertEqual(d.gets, [1,2]); self.assertNotEqual(d.posts[0]['nonce'],d.posts[1]['nonce'])
                # Simulate interruption after the webhook readback and before the local receipt.
                (root/'rejections/delivery.json').rename(root/'rejections/interrupted-receipt.json')
                m.save(root/'sheet-refresh.json', {})
                prior_calls = runner.batch.call_count
                self.assertEqual(m.main(args), 0)
                self.assertEqual(runner.batch.call_count, prior_calls)
                self.assertEqual(m.load(root/'rejections/delivery.json')['message_id'], '2')
                self.assertEqual(d.gets, [1,2,1,2]); self.assertEqual(len(d.posts),2)
                sheet.assert_called_once()

    def test_rejections_failure_keeps_creation_outbox_intact(self):
        d = Discord()
        with TemporaryDirectory(dir=ROOT) as temp, patch.object(m,'finish_rejections',side_effect=RuntimeError('STOP')):
            root = Path(temp); m.save(root/'outbox.json',{'status':'GET_VERIFIED'})
            self.assertFalse(m.safe_scheduled_rejections(d,root,P,snapshot(),A,DAY,time.monotonic()+10))
            self.assertEqual(m.load(root/'outbox.json')['status'],'GET_VERIFIED')
            self.assertTrue(m.load(root/'rejections/failure.json')['resumable'])


if __name__ == '__main__': unittest.main(verbosity=2)
