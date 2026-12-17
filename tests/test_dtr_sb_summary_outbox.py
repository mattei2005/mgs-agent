"""Offline regression for daily restricted summary delivery; no real POST."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('summary_outbox', '/root/mgs-agent/scripts/dtr-sb-restricted-summary.py')
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class OutboxTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / '2026-12-17.json'
        self.sync = SimpleNamespace(TEAM_MENTIONS='<@&123>', TEAM_ROLE_IDS=['123'])
        self.calls = []

    def transport(self, payload, *, channel, prior_id, on_created):
        self.calls.append(('GET' if prior_id else 'POST_GET', prior_id, payload))
        self.assertEqual(channel, mod.TARGET_CHANNEL_ID)
        self.assertTrue(self.path.exists())
        if not prior_id:
            on_created(str(1000 + len(self.calls)))
            stored = json.loads(self.path.read_text())
            self.assertTrue(any(p.get('message_id') for p in stored['parts']))
            prior_id = str(1000 + len(self.calls))
        return prior_id

    def deliver(self, **kw):
        return mod.deliver_summary(self.path, '2026-12-17', blocks=['summary'], result={'ok': True, 'mode': 'posted'}, sync=self.sync, transport=kw.pop('transport', self.transport), **kw)

    def test_first_delivery_has_durable_id_and_readback(self):
        r = self.deliver()
        self.assertTrue(r['post_statuses'][0]['readback_ok'])
        p = json.loads(self.path.read_text())['parts'][0]
        self.assertEqual(p['stage'], 'verified')
        self.assertEqual(p['payload']['allowed_mentions']['roles'], ['123'])
        self.assertEqual(len(p['payload']['nonce']), 24)

    def test_repeat_only_get_and_frozen_content(self):
        self.deliver()
        mod.deliver_summary(self.path, '2026-12-17', blocks=['different'], result={'ok': False}, sync=self.sync, transport=self.transport)
        self.assertEqual([x[0] for x in self.calls], ['POST_GET', 'GET'])
        self.assertEqual(self.calls[0][2], self.calls[1][2])

    def test_accepted_get_failure_resumes_get_only(self):
        def broken(payload, *, on_created, **kw):
            on_created('999')
            raise RuntimeError('GET timeout fixture')
        with self.assertRaises(RuntimeError):
            self.deliver(transport=broken)
        self.deliver()
        self.assertEqual(self.calls[0][:2], ('GET', '999'))

    def test_ambiguous_post_never_reposts(self):
        def broken(*a, **kw):
            raise TimeoutError('POST ambiguous fixture')
        with self.assertRaises(TimeoutError):
            self.deliver(transport=broken)
        with self.assertRaisesRegex(RuntimeError, 'Ambiguous'):
            self.deliver()
        self.assertEqual(self.calls, [])

    def test_crash_after_posting_gate_stops(self):
        self.deliver()
        state = json.loads(self.path.read_text())
        state['parts'][0].pop('message_id')
        state['parts'][0]['stage'] = 'posting'
        mod.save_outbox(self.path, state)
        with self.assertRaisesRegex(RuntimeError, 'Ambiguous'):
            self.deliver()

    def test_cross_date_rejected(self):
        self.deliver()
        with self.assertRaisesRegex(RuntimeError, 'scope mismatch'):
            mod.deliver_summary(self.path, '2026-12-18', transport=self.transport)

    def test_cross_channel_rejected(self):
        self.deliver()
        state = json.loads(self.path.read_text())
        state['channel_id'] = 'other'
        mod.save_outbox(self.path, state)
        with self.assertRaisesRegex(RuntimeError, 'scope mismatch'):
            self.deliver()

    def test_multiblock_resume_preserves_accepted_ids(self):
        r = mod.deliver_summary(self.path, '2026-12-17', blocks=['one', 'two'], result={'ok': True}, sync=self.sync, transport=self.transport)
        self.assertEqual(len(r['post_statuses']), 2)
        self.assertEqual(self.calls[1][2]['allowed_mentions']['roles'], [])
        mod.deliver_summary(self.path, '2026-12-17', transport=self.transport)
        self.assertEqual([c[0] for c in self.calls], ['POST_GET', 'POST_GET', 'GET', 'GET'])

    def test_main_resume_does_not_recollect(self):
        self.deliver()
        with patch.object(mod, 'OUTBOX_DIR', self.path.parent), patch.object(mod, 'datetime') as clock, patch.object(mod, 'load_module', side_effect=AssertionError('must not recollect')), patch.object(mod, 'deliver_summary', return_value={'ok': True}) as send, patch('sys.argv', ['summary']):
            clock.now.return_value.date.return_value.isoformat.return_value = '2026-12-17'
            mod.main()
            send.assert_called_once_with(self.path, '2026-12-17')

if __name__ == '__main__':
    unittest.main()
