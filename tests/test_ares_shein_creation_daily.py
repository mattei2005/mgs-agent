import importlib.util
import json
from pathlib import Path
from datetime import datetime
import tempfile
import unittest
from unittest.mock import patch
spec = importlib.util.spec_from_file_location('creation_counts', '/root/.hermes/profiles/ares/scripts/shein-campaign-creation-daily.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
policy = m.load(m.POLICY)


def snapshot():
    s = {'start': '2026-10-29T00:00:00-04:00', 'cutoff': '2026-10-29T18:08:00-04:00', 'accounts': []}
    for a in m.load(m.BASE / policy['approved_selection'])['accounts']:
        s['accounts'].append({'account_id': a['account_id'], 'name': a['name'], 'manager_code': a['manager_code'], 'manager': a['manager_name'], 'brand': a['name'].split('-')[0], 'complete': True, 'campaigns': []})
    return s


class CountsTests(unittest.TestCase):
    def test_dedupe_and_actual_created_time(self):
        a = {'account_id':'12345','campaigns':[],'seen_ids':[],'pages':0,'used_cursors':[]}
        c = {'id':'99999','account_id':'12345','name':'30/10 misleading date COPY C1','created_time':'2026-10-29T12:00:00-0400','status':'PAUSED'}
        body = {'data':[c,c]}
        m.add_page(a, body, datetime.fromisoformat('2026-10-29T00:00:00-04:00'),datetime.fromisoformat('2026-10-29T18:08:00-04:00'))
        self.assertEqual(len(a['campaigns']),1); self.assertTrue(a['complete']); self.assertEqual(a['scanned'],1)
    def test_exact_boundaries_and_eastern_conversion(self):
        a = {'account_id':'12345','campaigns':[],'seen_ids':[],'pages':0,'used_cursors':[]}
        stamps = ['2026-10-29T03:59:59+00:00','2026-10-29T04:00:00+00:00','2026-10-29T22:08:00+00:00','2026-10-29T22:08:01+00:00']
        data=[{'id':str(10000+i),'account_id':'12345','name':'anything','created_time':v,'status':'ARCHIVED'} for i,v in enumerate(stamps)]
        m.add_page(a, {'data':data},datetime.fromisoformat('2026-10-29T00:00:00-04:00'),datetime.fromisoformat('2026-10-29T18:08:00-04:00'))
        self.assertEqual([c['id'] for c in a['campaigns']],['10001','10002'])
    def test_pagination_repeated_cursor_fails(self):
        a = {'account_id':'12345','campaigns':[],'seen_ids':[],'pages':0,'used_cursors':['repeated']}
        with self.assertRaises(AssertionError):m.add_page(a,{'data':[],'paging':{'next':'not-followed','cursors':{'after':'repeated'}}},m.now(),m.now())
    def test_partial_is_never_zero(self):
        s=snapshot();next(a for a in s['accounts'] if a['manager_code']=='G001' and a['brand']=='Boostingecon')['complete']=False
        a=m.aggregate(s,policy)
        self.assertIsNone(a['rows'][0]['cells']['Boostingecon']);self.assertIsNone(a['rows'][0]['total']);self.assertFalse(a['complete'])
        text=m.render(s,policy);self.assertIn('Parcial',text);self.assertIn('n/d',text)
    def test_all_approved_accounts_reconcile(self):
        s=snapshot()
        for a in s['accounts']:a['campaigns']=[{'id':a['account_id']}]
        c=m.aggregate(s,policy)
        self.assertEqual(c['observed_total'],policy['expected_account_count']);self.assertEqual(sum(r['total'] for r in c['rows']),policy['expected_account_count']);self.assertEqual(sum(c['site_totals'].values()),policy['expected_account_count'])
        self.assertLessEqual(len(m.render(s,policy)),1900)
    def test_dst_fixed_local_cutoff(self):
        for stamp in ['2026-10-31T19:00:00-04:00','2026-11-01T19:00:00-05:00']:
            start,end=m.period(datetime.fromisoformat(stamp),True)
            self.assertEqual((start.hour,end.hour,end.minute),(0,18,8));self.assertEqual(start.date(),end.date())
    def test_wrong_account_rejected(self):
        a={'account_id':'12345','campaigns':[],'seen_ids':[],'pages':0,'used_cursors':[]}
        with self.assertRaises(AssertionError):m.add_page(a,{'data':[{'id':'99999','account_id':'12346'}]},m.now(),m.now())
    def test_delivery_exact_get_and_replay_without_second_post(self):
        class Discord:
            def __init__(self):self.posts=0;self.content=None
            def verify(self,bindings):return {'threads':bindings}
            def call(self,method,path,payload=None):
                if method=='POST':self.posts+=1;self.content=payload['content'];return {'id':'123456789'}
                if '/messages/' in path:return {'channel_id':policy['destination_thread_id'],'author':{'id':m.BOT_ID},'content':self.content}
                return {'guild_id':policy['destination_guild_id']}
        with tempfile.TemporaryDirectory(dir='/root/.hermes/profiles/ares/cache/scratch') as temp:
            d=Discord();p=Path(temp)
            self.assertEqual(m.deliver(d,p,policy,'test report','key'),'123456789')
            self.assertEqual(m.deliver(d,p,policy,'test report','key'),'123456789')
            self.assertEqual(d.posts,1)
    def test_ambiguous_post_never_repeated(self):
        class Discord:
            def verify(self,bindings):return {}
            def call(self,method,path,payload=None):
                if method=='POST':raise AssertionError('Unexpected repeated POST')
                return [] if 'messages?' in path else {'guild_id':policy['destination_guild_id']}
        with tempfile.TemporaryDirectory(dir='/root/.hermes/profiles/ares/cache/scratch') as temp:
            p=Path(temp);content='test report';sha=m.hashlib.sha256(content.encode()).hexdigest()
            m.save(p/'outbox.json',{'sha256':sha,'content':content,'status':'IN_FLIGHT'})
            with self.assertRaisesRegex(AssertionError,'AMBIGUOUS_POST'):m.deliver(Discord(),p,policy,content,'key')


class ReportScopeTests(unittest.TestCase):
    def setUp(self):
        self.approved = m.load(m.BASE / policy['approved_selection'])
        self.accounts = [dict(a) for a in self.approved['accounts']]

    def run_resolve(self, accounts, gate):
        docs = {m.BASE / policy['catalog']: {'accounts': accounts},
                m.BASE / policy['approved_selection']: self.approved}
        with patch.object(m, 'load', side_effect=docs.__getitem__), patch.object(m.subprocess, 'run', gate):
            return m.resolve(policy)

    def test_global_addition_does_not_expand_report_or_account_gate(self):
        from unittest.mock import Mock
        from types import SimpleNamespace
        extra = dict(self.accounts[0], account_id='999999999999', name='outside-approved-report')
        gate = Mock(return_value=SimpleNamespace(returncode=0, stdout='{"allowed":true}'))
        selected = self.run_resolve([extra, *self.accounts], gate)
        approved = {a['account_id'] for a in self.accounts}
        self.assertEqual({a['account_id'] for a in selected}, approved)
        checked = [c.args[0][3] for c in gate.call_args_list if c.args[0][2] == 'check-account']
        self.assertCountEqual(checked, approved)

    def test_missing_duplicate_or_drift_in_approved_scope_fails_before_gates(self):
        from unittest.mock import Mock
        gate = Mock()
        changed = dict(self.accounts[0], manager_name='drifted')
        for rows, code in ((self.accounts[1:], 'CATALOG_CARDINALITY_DRIFT'),
                           ([*self.accounts, self.accounts[0]], 'CATALOG_CARDINALITY_DRIFT'),
                           ([changed, *self.accounts[1:]], 'UNAPPROVED_CATALOG_DRIFT')):
            with self.subTest(code=code), self.assertRaisesRegex(AssertionError, code):
                self.run_resolve(rows, gate)
        gate.assert_not_called()

    def test_scheduled_scope_drift_has_receipt_and_notice_without_collection(self):
        from argparse import Namespace
        from types import SimpleNamespace
        at = datetime.fromisoformat('2026-12-03T22:00:25-05:00')
        with tempfile.TemporaryDirectory() as td, patch.object(m, 'STATE', Path(td)), \
             patch.object(m, 'now', return_value=at), patch.object(m, 'signal'), \
             patch.object(m, 'module', return_value=SimpleNamespace(Discord=object)), \
             patch.object(m, 'resolve', side_effect=AssertionError('UNAPPROVED_CATALOG_DRIFT')), \
             patch.object(m, 'Collector') as collect, patch.object(m, 'deliver') as send:
            self.assertEqual(m.main(Namespace(scheduled=True, publish_test=False)), 1)
            collect.assert_not_called()
            send.assert_called_once()
            self.assertEqual(send.call_args.args[-1], 'failure-2026-12-03')
            receipt = m.load(Path(td) / '2026-12-03' / 'failure.json')
            self.assertTrue(receipt['resumable'])
            self.assertEqual(receipt['safe_code'], 'UNAPPROVED_CATALOG_DRIFT')

    def test_collection_can_prepare_before_22_without_changing_cutoff_or_early_post(self):
        at = datetime.fromisoformat('2026-12-04T21:59:25-05:00')
        gate = m.clock_slot(at, policy['publication_time'])
        self.assertEqual(gate.isoformat(), '2026-12-04T22:00:00-05:00')
        self.assertEqual(m.period(at, True)[1].isoformat(), '2026-12-04T18:08:00-05:00')
        with patch.object(m, 'now', side_effect=[at, gate]), patch.object(m.time, 'sleep') as sleep:
            m.await_publication(gate)
            sleep.assert_called_once_with(35)
        with patch.object(m, 'now', return_value=at), patch.object(m.time, 'sleep'):
            with self.assertRaisesRegex(AssertionError, 'PUBLICATION_BEFORE_SCHEDULE'):
                m.await_publication(gate)

    def test_historical_recovery_does_not_refresh_sheet_or_change_cutoff(self):
        from argparse import Namespace
        from types import SimpleNamespace
        at = datetime.fromisoformat('2026-12-03T21:00:00-05:00')
        args = Namespace(scheduled=False, publish_test=False, recover_date='2026-12-02')
        st, cut = m.period(datetime.fromisoformat('2026-12-02T18:00:00-05:00'), True)
        snap = dict(snapshot(), start=st.isoformat(), cutoff=cut.isoformat())
        with tempfile.TemporaryDirectory() as td, patch.object(m, 'STATE', Path(td)), \
             patch.object(m, 'now', return_value=at), patch.object(m, 'signal'), \
             patch.object(m, 'module', return_value=SimpleNamespace(Discord=object)), \
             patch.object(m, 'resolve', return_value=self.accounts), \
             patch.object(m, 'Collector') as collect, patch.object(m, 'deliver') as send, \
             patch.object(m, 'update_creation_sheet') as sheet:
            self.assertEqual(m.main(args), 1)
            collect.assert_not_called()
            root = Path(td) / '2026-12-02'
            root.mkdir()
            collect.return_value.collect.return_value = snap
            send.return_value = 'confirmed'
            self.assertEqual(m.main(args), 0)
            self.assertEqual(collect.call_args.args[-2:], (st, cut))
            self.assertEqual(send.call_args.args[-1], 'daily-2026-12-02')
            self.assertIn('Recuperado', send.call_args.args[-2])
            sheet.assert_not_called()

class CronWrapperTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('creation_wrapper', '/root/.hermes/profiles/ares/scripts/shein-campaign-creation-cron.py')
        assert spec is not None and spec.loader is not None
        self.wrapper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.wrapper)

    def test_uses_canonical_resolver_preserves_args_and_profile(self):
        from types import SimpleNamespace
        import sys
        resolver = SimpleNamespace(resolve=lambda launcher: {'python': sys.executable})
        with patch.object(self.wrapper.importlib.util, 'module_from_spec', return_value=resolver), \
             patch.object(self.wrapper.importlib.util, 'spec_from_file_location') as spec, \
             patch.object(self.wrapper.os, 'execv') as execute, \
             patch.object(self.wrapper.sys, 'argv', ['cron.py', '--scheduled']), \
             patch.dict(self.wrapper.os.environ, {}, clear=False):
            self.wrapper.main()
            spec.assert_called_once_with('shein_creation_runtime', self.wrapper.RESOLVER)
            self.assertEqual(execute.call_args.args, (sys.executable, [sys.executable, '/root/.hermes/profiles/ares/scripts/shein-campaign-creation-daily.py', '--scheduled']))
            self.assertEqual(self.wrapper.os.environ['HERMES_PROFILE'], 'ares')
            self.assertEqual(self.wrapper.os.environ['HERMES_HOME'], '/root/.hermes/profiles/ares')

    def test_shell_candidate_never_executes(self):
        from types import SimpleNamespace
        resolver = SimpleNamespace(resolve=lambda launcher: {'python': '/bin/sh'})
        with patch.object(self.wrapper.importlib.util, 'module_from_spec', return_value=resolver), \
             patch.object(self.wrapper.importlib.util, 'spec_from_file_location'), \
             patch.object(self.wrapper.os, 'execv') as execute:
            with self.assertRaises(AssertionError): self.wrapper.main()
            execute.assert_not_called()

    def test_resolution_failure_never_falls_back(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        resolver = SimpleNamespace(resolve=Mock(side_effect=ValueError('unavailable')))
        with patch.object(self.wrapper.importlib.util, 'module_from_spec', return_value=resolver), \
             patch.object(self.wrapper.importlib.util, 'spec_from_file_location'), \
             patch.object(self.wrapper.os, 'execv') as execute:
            with self.assertRaises(ValueError): self.wrapper.main()
            execute.assert_not_called()

    def test_actual_entrypoint_under_cron_environment(self):
        import subprocess
        result = subprocess.run(['/usr/bin/python3', '/root/.hermes/profiles/ares/scripts/shein-campaign-creation-cron.py', '--help'], env={'HOME': '/root', 'PATH': '/usr/bin:/bin'}, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--scheduled', result.stdout)
        self.assertIn('--validate-live', result.stdout)
        self.assertNotIn('from: not found', result.stderr)


if __name__=='__main__':unittest.main(verbosity=2)
