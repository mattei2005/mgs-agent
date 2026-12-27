import copy
from importlib import import_module
import json
from pathlib import Path
import sys
import tempfile
import unittest
from datetime import datetime
from unittest.mock import patch

sys.path.insert(0, '/root/mgs-agent/scripts')
import mgs_finance_continuity as m


class ActiveTabRecoveryTests(unittest.TestCase):
    def test_dec25_morning_requires_exact_checkpoint_and_dedupes_by_slot(self):
        key = m.DEC25_MORNING_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        meta = {'kind':'native','profile':'zeus','job_id':m.JOB,'thread_id':m.THREAD,
                'origin_thread_id':m.THREAD,'contract_hash':digest,'scheduled_at':slot,
                'authority_message_id':'1579207862499155989',
                'checkpoint':str(m.BASE/m.DEC25_MORNING_NATIVE_RUN/'checkpoint-partial.json')}
        self.assertIn(key, m.SEPARATE_FINANCE_DELIVERY)
        self.assertTrue(m.active_source_matches(key, source, meta))
        for wrong in ({'scheduled_at':m.ACTIVE_OCCURRENCES[m.DEC25_AFTERNOON_KEY][2]},
                      {'checkpoint':str(m.BASE/m.DEC25_AFTERNOON_NATIVE_RUN/'checkpoint-partial.json')},
                      {'authority_message_id':'1575022093777637377'}):
            self.assertFalse(m.active_source_matches(key, source, meta | wrong))
        job = {'id':m.JOB,'enabled':True,'state':'scheduled','last_status':'ok',
               'origin':{'user_id':'344196393512075265','thread_id':m.THREAD},
               'last_dispatch':{'scheduled_at':m.DEC26_MORNING_SUCCESSOR}}
        with patch.object(m, 'native_contract_hash', return_value=digest):
            self.assertTrue(m.scope(job, key=key))
            self.assertFalse(m.scope(job | {'fire_claim':{'by':'native'}}, key=key))
            self.assertFalse(m.scope(job | {'enabled':False}, key=key))
        notice = {'id':mid,'channel_id':m.THREAD,'author':{'id':'1496296175014252634'},
                  'content':f'(job_id: {m.JOB})\n**Atualização parcial:** como o PC1 está inacessível, a conferência ficou na fila.'}
        text = 'Atualização de 25/12 às 08h02 recuperada e conferida na aba Contas com saldo.'
        own = notice | {'id':'101','content':text}
        neighbors = [notice | {'id':'102','content':text.replace('08h02','14h02')},
                     notice | {'id':'103','content':text.replace('25/12','26/12')}]

        def reconcile(messages, original=notice):
            return m.reconcile_evening_delivery({'content':text}, key=key,
                get=lambda _,url: original if url.endswith('/'+mid) else messages)

        self.assertIsNone(reconcile(neighbors))
        self.assertEqual(reconcile(neighbors + [own]), '101')
        for messages, original in (([own, own | {'id':'104'}], notice),
                                   ([own | {'content':text+' divergente'}], notice),
                                   ([], notice | {'content':f'(job_id: {m.JOB})\nAutentique a Meta'})):
            with self.assertRaises(ValueError):
                reconcile(messages, original)

    def test_dec25_afternoon_dedupes_against_its_own_offline_notice_only(self):
        key = m.DEC25_AFTERNOON_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        meta = {'kind':'native','profile':'zeus','job_id':m.JOB,'thread_id':m.THREAD,
                'origin_thread_id':m.THREAD,'contract_hash':digest,'scheduled_at':slot,
                'authority_message_id':'1579207862499155989',
                'checkpoint':str(m.BASE/m.DEC25_AFTERNOON_NATIVE_RUN/'checkpoint-partial.json')}
        self.assertIn(key, m.SEPARATE_FINANCE_DELIVERY)
        self.assertTrue(m.active_source_matches(key, source, meta))
        self.assertFalse(m.active_source_matches(key, source, meta | {'checkpoint':str(m.BASE/m.DEC25_EVENING_NATIVE_RUN/'checkpoint-partial.json')}))
        notice = {'id':mid,'channel_id':m.THREAD,'author':{'id':'1496296175014252634'},
                  'content':f'(job_id: {m.JOB})\n**Atualização parcial das 14h02 ET:** o PC1 não respondeu pela rede'}
        text = 'Atualização de 25/12 às 14h02 recuperada e conferida na aba Contas com saldo.'
        own = notice | {'id':'101','content':text}
        neighbors = [notice | {'id':'102','content':text.replace('14h02','21h02')},
                     notice | {'id':'103','content':text.replace('25/12','26/12')}]

        def reconcile(messages, orig=notice):
            return m.reconcile_evening_delivery({'content':text}, key=key,
                get=lambda _,url: orig if url.endswith('/'+mid) else messages)

        self.assertIsNone(reconcile(neighbors))
        self.assertEqual(reconcile(neighbors+[own]),'101')
        with self.assertRaises(ValueError):
            reconcile([own, own | {'id':'104'}])
        with self.assertRaises(ValueError):
            reconcile(neighbors, notice | {'content':notice['content'].replace('o PC1 não respondeu pela rede','autentique a Meta')})

    def test_dec24_evening_requires_its_transport_notice_and_exact_source(self):
        key = m.DEC24_EVENING_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        meta = {'kind':'native','profile':'zeus','job_id':m.JOB,'thread_id':m.THREAD,
                'origin_thread_id':m.THREAD,'contract_hash':digest,'scheduled_at':slot,
                'authority_message_id':'1579207862499155989',
                'checkpoint':str(m.BASE/m.DEC24_EVENING_NATIVE_RUN/'checkpoint-partial.json')}
        self.assertIn(key, m.SEPARATE_FINANCE_DELIVERY)
        self.assertTrue(m.active_source_matches(key, source, meta))
        self.assertFalse(m.active_source_matches(key, source, meta | {'scheduled_at':m.DEC26_MORNING_SUCCESSOR}))
        self.assertFalse(m.active_source_matches(key, source, meta | {'checkpoint':str(m.BASE/m.DEC24_MORNING_NATIVE_RUN/'checkpoint-partial.json')}))
        job = {'id':m.JOB,'enabled':True,'state':'scheduled','last_status':'ok',
               'origin':{'user_id':'344196393512075265','thread_id':m.THREAD},
               'last_dispatch':{'scheduled_at':m.DEC26_MORNING_SUCCESSOR}}
        with patch.object(m, 'native_contract_hash', return_value=digest):
            self.assertTrue(m.scope(job, key=key))
            self.assertFalse(m.scope(job | {'fire_claim':{'by':'native'}}, key=key))
            self.assertFalse(m.scope(job | {'last_dispatch':{'scheduled_at':slot}}, key=key))
        notice = {'id':mid,'channel_id':m.THREAD,'author':{'id':'1496296175014252634'},
                  'content':f'(job_id: {m.JOB})\no PC1 não respondeu pela rede e ficaram na fila de retomada'}
        text = 'Atualização de 24/12 às 21h02 recuperada e conferida na aba Contas com saldo.'
        report = notice | {'id':'123','content':text}
        other_slot = notice | {'id':'124','content':text.replace('24/12','26/12')}

        def reconcile(messages, original=notice):
            return m.reconcile_evening_delivery({'content':text}, key=key,
                get=lambda _,url: original if url.endswith('/'+mid) else messages)

        self.assertIsNone(reconcile([other_slot]))
        self.assertEqual(reconcile([report, other_slot]), '123')
        for messages, original in (([report | {'content':text+' divergente'}], notice),
                                   ([report, report | {'id':'125'}], notice),
                                   ([], notice | {'content':f'(job_id: {m.JOB})\nAutentique a Meta'})):
            with self.assertRaises(ValueError):
                reconcile(messages, original)

    def test_dec26_afternoon_reuses_only_verified_successor_and_dedupes_by_own_slot(self):
        key = m.DEC26_AFTERNOON_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        meta = {'kind':'native','profile':'zeus','job_id':m.JOB,'thread_id':m.THREAD,
                'origin_thread_id':m.THREAD,'contract_hash':digest,'scheduled_at':slot,
                'authority_message_id':'1579207862499155989',
                'checkpoint':str(m.BASE/m.DEC26_AFTERNOON_NATIVE_RUN/'checkpoint-partial.json')}
        self.assertIn(key, m.SEPARATE_FINANCE_DELIVERY)
        self.assertTrue(m.active_source_matches(key,source,meta))
        self.assertFalse(m.active_source_matches(key,source,meta | {'scheduled_at':m.DEC26_MORNING_SUCCESSOR}))
        self.assertFalse(m.active_source_matches(key,source,meta | {'checkpoint':str(m.BASE/m.DEC26_EVENING_NATIVE_RUN/'checkpoint-partial.json')}))
        self.assertFalse(m.active_source_matches(key,source,meta | {'authority_message_id':'other'}))
        origin = {'user_id':'344196393512075265','thread_id':m.THREAD}
        job = {'id':m.JOB,'enabled':True,'state':'scheduled','origin':origin,'last_status':'ok',
               'last_dispatch':{'scheduled_at':m.DEC26_MORNING_SUCCESSOR}}
        with patch.object(m,'native_contract_hash',return_value=digest):
            self.assertTrue(m.scope(job,key=key))
            self.assertFalse(m.scope(job | {'last_dispatch':{'scheduled_at':slot}},key=key))
            self.assertFalse(m.scope(job | {'fire_claim':{'by':'native'}},key=key))
            self.assertFalse(m.scope(job | {'enabled':False},key=key))
        notice = {'id':mid,'channel_id':m.THREAD,'author':{'id':'1496296175014252634'},
                  'content':f'(job_id: {m.JOB})\n**Atualização parcial:** o PC1 estava offline; dados da API conferidos.'}
        text = 'Atualização de 26/12 às 14h02 recuperada e conferida na aba Contas com saldo.'
        match = notice | {'id':'123','content':text}
        neighbors = [notice | {'id':str(i),'content':text.replace('14h02',h)} for i,h in ((124,'08h02'),(125,'21h02'))]
        def reconcile(messages, original=notice):
            return m.reconcile_evening_delivery({'content':text},key=key,get=lambda _,url: original if url.endswith('/'+mid) else messages)
        self.assertIsNone(reconcile(neighbors))
        self.assertEqual(reconcile(neighbors+[match]),'123')
        for messages, original in ((neighbors, notice | {'content':'Autentique a Meta'}),
                                   (neighbors+[match,match | {'id':'126'}], notice),
                                   (neighbors+[match | {'content':text+' divergente'}], notice)):
            with self.assertRaises(ValueError):
                reconcile(messages,original)

    def test_dec25_evening_reconciles_only_its_own_notice_and_report(self):
        key = m.DEC25_EVENING_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        meta = {'kind':'native','profile':'zeus','job_id':m.JOB,'thread_id':m.THREAD,
                'origin_thread_id':m.THREAD,'contract_hash':digest,'scheduled_at':slot,
                'authority_message_id':'1579207862499155989',
                'checkpoint':str(m.BASE/m.DEC25_EVENING_NATIVE_RUN/'checkpoint-partial.json')}
        self.assertTrue(m.active_source_matches(key, source, meta))
        self.assertFalse(m.active_source_matches(key, source, meta | {'checkpoint':str(m.BASE/m.DEC26_EVENING_NATIVE_RUN/'checkpoint-partial.json')}))
        notice = {'id':mid,'channel_id':m.THREAD,'author':{'id':'1496296175014252634'},
                  'content':f'(job_id: {m.JOB})\no PC1 estava offline, então a coleta ficou pendente.'}
        content = 'Atualização de 25/12 às 21h02 recuperada e conferida na aba Contas com saldo.'
        same = notice | {'id':'123','content':content}
        successor = notice | {'id':'124','content':content.replace('25/12','26/12')}
        def reconcile(messages):
            return m.reconcile_evening_delivery({'content':content}, key=key,
                get=lambda _,url: notice if url.endswith('/'+mid) else messages)
        self.assertIsNone(reconcile([successor]))
        self.assertEqual(reconcile([same,successor]), '123')
        with self.assertRaises(ValueError):
            reconcile([same | {'content':content+' divergente'}])

    def test_dec26_evening_does_not_accept_morning_delivery_or_another_checkpoint(self):
        key = m.DEC26_EVENING_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        spec = {'kind':'native','profile':'zeus','job_id':m.JOB,'thread_id':m.THREAD,
                'origin_thread_id':m.THREAD,'contract_hash':digest,'scheduled_at':slot,
                'authority_message_id':'1579207862499155989',
                'checkpoint':str(m.BASE/m.DEC26_EVENING_NATIVE_RUN/'checkpoint-partial.json')}
        self.assertTrue(m.active_source_matches(key, source, spec))
        self.assertFalse(m.active_source_matches(key, source, spec | {'checkpoint':str(m.DEC26_MORNING_NATIVE_RUN/'checkpoint-partial.json')}))
        notice = {'id':mid,'channel_id':m.THREAD,'author':{'id':'1496296175014252634'},
                  'content':f'(job_id: {m.JOB})\nmas o PC1 está offline: a rodada ficou na fila'}
        content = 'Atualização de 26/12 às 21h02 recuperada e conferida na aba Contas com saldo.'
        match = notice | {'id':'123','content':content}
        morning = notice | {'id':'124','content':content.replace('21h02','08h02')}
        def reconcile(messages):
            return m.reconcile_evening_delivery({'content':content}, key=key, get=lambda _,url: notice if url.endswith('/'+mid) else messages)
        self.assertIsNone(reconcile([morning]))
        self.assertEqual(reconcile([morning,match]),'123')
        with self.assertRaises(ValueError):
            reconcile([match,match | {'id':'125'}])
        with self.assertRaises(ValueError):
            reconcile([match | {'content':content+' divergente'}])

    def test_dec26_morning_uses_only_its_offline_notice_and_exact_scope(self):
        key = m.DEC26_MORNING_KEY
        source, digest, slot, mid = m.ACTIVE_OCCURRENCES[key]
        origin = {'user_id': '344196393512075265', 'thread_id': m.THREAD}
        job = {'id': m.JOB, 'enabled': True, 'state': 'scheduled', 'last_status': 'ok',
               'origin': origin, 'last_dispatch': {'scheduled_at': m.DEC26_MORNING_SUCCESSOR}}
        metadata = {'kind': 'native', 'profile': 'zeus', 'job_id': m.JOB, 'thread_id': m.THREAD,
                    'origin_thread_id': m.THREAD, 'contract_hash': digest, 'scheduled_at': slot,
                    'authority_message_id': '1579207862499155989',
                    'checkpoint': str(m.BASE / m.DEC26_MORNING_NATIVE_RUN / 'checkpoint-partial.json')}
        self.assertTrue(m.active_source_matches(key, source, metadata))
        self.assertFalse(m.active_source_matches(key, source, metadata | {'checkpoint': '/wrong'}))
        with patch.object(m, 'native_contract_hash', return_value=digest):
            self.assertTrue(m.scope(job, key=key))
            self.assertFalse(m.scope(job | {'fire_claim': {'by': 'native'}}, key=key))
            self.assertFalse(m.scope(job | {'last_dispatch': {'scheduled_at': slot}}, key=key))
        notice = {'id': mid, 'channel_id': m.THREAD, 'author': {'id': '1496296175014252634'},
                  'content': f'(job_id: {m.JOB})\no PC1 está sem conexão'}
        report = 'Atualização de 26/12 às 08h02 recuperada e conferida na aba Contas com saldo.'
        match = notice | {'id': '123', 'content': report}
        later = notice | {'id': '124', 'content': report.replace('08h02', '21h02')}

        def check(messages, orig=notice):
            return m.reconcile_evening_delivery({'content': report}, key=key, get=lambda _, url: (
                orig if url.endswith('/' + mid) else messages))

        self.assertIsNone(check([later]))
        self.assertEqual(check([later, match]), '123')
        with self.assertRaises(ValueError):
            check([match | {'content': report + ' divergente'}])
        with self.assertRaises(ValueError):
            check([], notice | {'content': f'(job_id: {m.JOB})\nAutentique a Meta'})

    def test_historical_afternoon_cannot_reuse_same_dates_other_notices_or_reports(self):
        key = m.DEC22_AFTERNOON_KEY
        source, job_hash, slot, notice_id = m.ACTIVE_OCCURRENCES[key]
        notice = {'id': notice_id, 'channel_id': m.THREAD, 'author': {'id': '1496296175014252634'},
                  'content': f'(job_id: {m.JOB})\nVocê precisa autenticar a Meta no Chrome do PC1.'}
        text = 'Atualização de 22/12 às 14h02 recuperada e conferida na aba Contas com saldo.'
        exact = notice | {'id': '123', 'content': text}
        evening = notice | {'id': '124', 'content': text.replace('14h02', '21h02')}

        def reconcile(messages, original=notice):
            return m.reconcile_evening_delivery({'content': text}, key=key, get=lambda _, url: (
                original if url.endswith('/' + notice_id) else messages))

        self.assertIsNone(reconcile([evening]))
        self.assertEqual(reconcile([evening, exact]), '123')
        with self.assertRaises(ValueError):
            reconcile([], notice | {'id': m.DEC22_MORNING_NOTICE})
        with self.assertRaises(ValueError):
            reconcile([exact | {'content': 'Outro relatório de 2026-12-22 às 14:02'}])
        self.assertIn(key, m.HISTORICAL_FINANCE)
        self.assertTrue(m.active_source_matches(key, source, {'contract_hash': job_hash, 'scheduled_at': slot,
                                                             'origin_thread_id': m.THREAD}))
        self.assertFalse(m.active_source_matches(key, m.DEC22_MORNING_SOURCE, {'contract_hash': job_hash,
                                                                              'scheduled_at': slot, 'origin_thread_id': m.THREAD}))

    def test_historical_event_join_rejects_duplicates_and_new_or_misclassified_events(self):
        matches_events = import_module('mgs_finance_historical_d').matches_events
        times = tuple(map(datetime.fromisoformat, ('2026-12-20T00:00:00Z', '2026-12-22T19:04:00Z',
                                                   '2026-12-24T14:37:00Z', '2026-12-24T14:49:00Z')))
        the_event = {'time': '2026-12-22T11:58:45+0000', 'local_date': '2026-12-22', 'amount_minor': 1,
                     'window': 'original', 'type': 'ad_account_billing_charge', 'currency': 'USD', 'references': ['exact']}
        expected = {'exact': (the_event['time'], the_event['local_date'], 1, 'original')}
        check = lambda rows: matches_events(rows, *times, expected, 'America/New_York')
        self.assertTrue(check([the_event]))
        for rows in ([], [the_event, the_event], [the_event | {'references': ['other']}],
                     [the_event | {'currency': 'BRL'}], [the_event | {'local_date': '2026-12-21'}],
                     [the_event | {'window': 'later'}], [the_event | {'time': '2026-12-24T14:45:00Z'}]):
            self.assertFalse(check(rows))

    def test_dec24_morning_rate_limit_notice_stays_bound_to_its_slot(self):
        key = m.DEC24_MORNING_KEY
        source = {'job_id': m.JOB, 'contract_hash': m.DEC22_HASH, 'scheduled_at': m.DEC24_MORNING_SLOT,
                  'origin_thread_id': m.THREAD}
        notice = {'id': m.DEC24_MORNING_NOTICE, 'channel_id': m.THREAD, 'author': {'id': '1496296175014252634'},
                  'content': f'(job_id: {m.JOB})\nA atualização das 08h02 ET não foi concluída porque a API da Meta atingiu o limite de chamadas'}
        text = 'Atualização de 24/12 às 08h02 recuperada e conferida na aba Contas com saldo.'
        exact = notice | {'id': '123', 'content': text}
        later = notice | {'id': '124', 'content': text.replace('08h02', '14h02')}

        def reconcile(messages, orig=notice):
            return m.reconcile_evening_delivery({'content': text}, key=key, get=lambda _, url: (
                orig if url.endswith('/' + m.DEC24_MORNING_NOTICE) else messages))

        self.assertIsNone(reconcile([later]))
        self.assertEqual(reconcile([later, exact]), '123')
        for messages, original in (([exact | {'content': text + ' diferente'}], notice),
                                   ([exact, exact | {'id': '125'}], notice),
                                   ([], notice | {'content': f'(job_id: {m.JOB})\nVocê precisa autenticar a Meta no Chrome do PC1.'})):
            with self.assertRaises(ValueError):
                reconcile(messages, original)
        self.assertTrue(m.active_source_matches(key, m.DEC24_MORNING_SOURCE, source))
        self.assertFalse(m.active_source_matches(key, m.DEC24_MORNING_SOURCE, source | {'scheduled_at': m.DEC23_EVENING_SLOT}))
        job = {'id': m.JOB, 'enabled': True, 'state': 'scheduled',
               'origin': {'user_id': '344196393512075265', 'thread_id': m.THREAD},
               'last_dispatch': {'scheduled_at': m.DEC24_MORNING_SLOT}}
        with patch.object(m, 'native_contract_hash', return_value=m.DEC22_HASH):
            self.assertTrue(m.scope(job, key=key))
            self.assertFalse(m.scope(job | {'last_dispatch': {'scheduled_at': '2026-12-24T14:02:00-05:00'}}, key=key))
            self.assertFalse(m.scope(job | {'fire_claim': {'by': 'native'}}, key=key))

    def test_dec22_morning_delivery_uses_its_own_notice_time_and_observer(self):
        supervisor = import_module('mgs_automation_supervisor')
        key = m.DEC22_MORNING_KEY
        source = {'job_id': m.JOB, 'contract_hash': m.DEC22_HASH, 'scheduled_at': m.DEC22_MORNING_SLOT,
                  'origin_thread_id': m.THREAD, 'thread_id': m.THREAD}
        notice = {'id': m.DEC22_MORNING_NOTICE, 'channel_id': m.THREAD, 'author': {'id': '1496296175014252634'},
                  'content': f'Você precisa autenticar a Meta no Chrome do PC1.\n(job_id: {m.JOB})'}
        text = 'Atualização de 22/12 às 08h02 recuperada\nrelatório exato'
        exact = notice | {'id': '123', 'content': text}
        evening = notice | {'id': '124', 'content': text.replace('08h02', '21h02')}

        def reconcile(messages, orig=notice):
            return m.reconcile_evening_delivery({'content': text}, key=key, get=lambda _, url: (
                orig if url.endswith('/' + m.DEC22_MORNING_NOTICE) else messages))

        self.assertIsNone(reconcile([evening]))
        self.assertEqual(reconcile([evening, exact]), '123')
        for messages in ([exact | {'content': 'Outro relatório de 2026-12-22 às 08:02'}],
                         [exact, exact | {'id': '125'}]):
            with self.assertRaises(ValueError):
                reconcile(messages)
        with self.assertRaises(ValueError):
            reconcile([], notice | {'id': m.DEC22_NOTICE})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'financial-delivery.json').write_text('{}')
            (root / 'recovery-financial-validation.json').write_text('{"validated_metrics_at":"2026-12-24T01:24:32-05:00"}')
            evidence = {'status': 'OK', 'verified': True, 'source': source, 'target': m.DEC22_MORNING_SOURCE,
                        'operation': key, 'slot': m.DEC22_MORNING_SLOT, 'original_notice_id': m.DEC22_MORNING_NOTICE,
                        'message_id': '123', 'receipt': 'fixture'}
            with patch.object(m, 'RECOVERIES', {key: (root, 'snapshot.json')}), patch.object(m, 'scope', return_value=True), patch.object(m, 'resume', return_value=evidence) as resume:
                job = {'last_run_at': '2026-12-23T21:05:00-05:00'}
                self.assertIsNone(m.observation(job))
                self.assertEqual(m.observation(job, only_key=key), evidence)
                self.assertTrue(resume.call_args.kwargs['verify_only'])
            self.assertTrue(supervisor.completion_scope_matches(source, evidence, operation=key))
            self.assertFalse(supervisor.completion_scope_matches(source, evidence | {'target': m.DEC22_SOURCE}, operation=key))
            with patch.object(supervisor, 'completion_scope_matches', wraps=supervisor.completion_scope_matches) as match:
                supervisor.notify_result(None, {'key': key, 'state': 'completed_validated', 'source': json.dumps(source),
                                                 'evidence': json.dumps(evidence)}, 'no duplicate', None)
                match.assert_called_once()

    def test_historical_credit_rejects_a_different_event_or_wrong_slot(self):
        start, cutoff, end = '2026-12-20T14:47:15-05:00', '2026-12-22T08:04:14-05:00', '2026-12-24T02:16:20-05:00'
        credit = {'event_time': '2026-12-22T11:58:45+0000', 'date_range': ['2026-12-01', '2026-12-23'],
                  'ref': '123456789012-456789012345', 'amount_usd': '0.01'}
        event = {'event_time': credit['event_time'], 'event_type': 'ad_account_billing_charge', 'local_date': '2026-12-22',
                 'currency': 'USD', 'minor_units': 1, 'ref': credit['ref']}
        window = {'pages': 1, 'original_from': start, 'original_through': cutoff, 'through': end, 'timezone': 'America/New_York',
                  'original_unresolved': [], 'new_unresolved': [], 'matched_credit': [event]}
        self.assertTrue(m.historical_credit_matches(window, credit, start, cutoff, end))
        for delta in ({'matched_credit': [event, event]}, {'new_unresolved': [event]},
                      {'matched_credit': [event | {'minor_units': 2}]}, {'matched_credit': [event | {'ref': 'different'}]},
                      {'matched_credit': [event | {'local_date': '2026-12-23'}]}):
            self.assertFalse(m.historical_credit_matches(window | delta, credit, start, cutoff, end))
        other_slot = '2026-12-21T21:04:13-05:00'
        self.assertFalse(m.historical_credit_matches(window | {'original_through': other_slot}, credit, start, other_slot, end))

    def test_dec21_recovery_uses_exact_notice_and_separate_observer(self):
        from unittest.mock import Mock
        supervisor = import_module('mgs_automation_supervisor')
        key, slot = m.DEC21_KEY, m.DEC21_SLOT
        notice = {'id': m.DEC21_NOTICE, 'channel_id': m.THREAD, 'author': {'id': '1496296175014252634'},
                  'content': f'Você precisa autenticar a Meta no Chrome do PC1.\n(job_id: {m.JOB})'}
        text = 'Atualização de 21/12 às 21h02 recuperada\nrelatório exato'
        own = notice | {'id': '123', 'content': text}
        newer = notice | {'id': '124', 'content': text.replace('21/12', '23/12')}

        def reconcile(items):
            return m.reconcile_evening_delivery({'content': text}, key=key, get=lambda _, url: (
                notice if url.endswith('/' + m.DEC21_NOTICE) else items))

        self.assertIsNone(reconcile([newer]))
        self.assertEqual(reconcile([newer, own]), '123')
        with self.assertRaises(ValueError):
            reconcile([own | {'content': text + ' divergente'}])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(m, 'RECOVERIES', {key: (root, 'snapshot.json')}), patch.object(m, 'scope', return_value=True):
                (root / 'financial-delivery.json').write_text('{}')
                (root / 'recovery-financial-validation.json').write_text(json.dumps({'validated_metrics_at': '2026-12-24T01:24:32-05:00'}))
                source = {'scheduled_at': slot, 'origin_thread_id': m.THREAD, 'thread_id': m.THREAD, 'contract_hash': m.DEC22_HASH}
                evidence = {'status': 'OK', 'verified': True, 'source': source, 'target': m.DEC21_SOURCE, 'operation': key,
                            'slot': slot, 'original_notice_id': m.DEC21_NOTICE, 'message_id': '123', 'receipt': 'fixture'}
                job = {'last_run_at': '2026-12-23T21:05:00-05:00'}
                with patch.object(m, 'resume', return_value=evidence) as resume:
                    self.assertIsNone(m.observation(job))
                    self.assertEqual(m.observation(job, only_key=key), evidence)
                    self.assertEqual(resume.call_args.kwargs['verify_only'], True)
                self.assertTrue(supervisor.completion_scope_matches(source, evidence, operation=key))
                self.assertFalse(supervisor.completion_scope_matches(source, evidence | {'target': m.DEC23_EVENING_SOURCE}, operation=key))
                transport = Mock()
                supervisor.notify_result(None, {'key': key, 'state': 'completed_validated', 'source': json.dumps(source),
                                                'evidence': json.dumps(evidence)}, 'no duplicate', transport)
                transport.assert_not_called()

    def test_evening_reconciles_deferred_notice_but_never_accepts_another_slot(self):
        notice = {'id': m.DEC23_EVENING_NOTICE, 'channel_id': m.THREAD,
                  'author': {'id': '1496296175014252634'},
                  'content': f'(job_id: {m.JOB})\nA atualização das 21h02 ficou na fila'}
        report = 'Atualização de 23/12 às 21h02 recuperada\nrelatório exato'
        previous = notice | {'id': '123', 'content': report.replace('23/12', '22/12')}
        exact = notice | {'id': '456', 'content': report}

        def reconcile(items):
            return m.reconcile_evening_delivery({'content': report}, get=lambda method, url: (
                notice if url.endswith('/' + m.DEC23_EVENING_NOTICE) else items))

        self.assertIsNone(reconcile([previous]))
        self.assertEqual(reconcile([previous, exact]), '456')  # Discord GET can omit nonce
        for items in ([exact | {'content': report.replace('exato', 'diferente')}],
                      [exact, exact | {'id': '789'}], [previous] * 100):
            with self.assertRaises(ValueError):
                reconcile(items)

    def test_evening_independent_closure_suppresses_only_duplicate_success_notice(self):
        supervisor = import_module('mgs_automation_supervisor')
        from unittest.mock import Mock
        key, slot = m.DEC23_EVENING_KEY, m.DEC23_EVENING_SLOT
        source = {'scheduled_at': slot, 'contract_hash': m.DEC23_HASH, 'origin_thread_id': m.THREAD, 'thread_id': m.THREAD}
        obs = {'status': 'OK', 'verified': True, 'source': {'contract_hash': m.DEC23_HASH}, 'operation': key,
               'slot': slot, 'target': m.DEC23_EVENING_SOURCE, 'original_notice_id': m.DEC23_EVENING_NOTICE,
               'message_id': '123', 'receipt': '/fixture/financial-delivery.json'}
        self.assertTrue(supervisor.completion_scope_matches(source, obs, operation=key))
        for update in ({'target': m.DEC23_SOURCE}, {'slot': m.DEC23_SLOT}, {'message_id': m.DEC23_EVENING_NOTICE}):
            self.assertFalse(supervisor.completion_scope_matches(source, obs | update, operation=key))
        transport = Mock()
        supervisor.notify_result(None, {'state': 'completed_validated', 'key': key, 'source': json.dumps(source),
                                        'evidence': json.dumps(obs)}, 'no second message', transport)
        transport.assert_not_called()

    def test_morning_requires_a_unique_event_in_its_original_window(self):
        event = {'time': '2026-12-22T13:53:01+0000', 'local_date': '2026-12-22', 'currency': 'USD',
                 'amount_minor': 200000, 'references': ['123456789012-456789012345']}
        proof = {'original_event': {'time': event['time'], 'local_date': event['local_date'], 'currency': 'USD',
                                    'new_value_scalar': 200000, 'transaction_reference': event['references'][0]}}
        self.assertTrue(m.morning_event_matches([event], proof))
        for events in ([], [event, event], [event | {'amount_minor': 200001}], [event | {'currency': 'EUR'}],
                       [event | {'references': ['999999999999-456789012345']}], [event | {'local_date': '2026-12-23'}]):
            with self.subTest(events=events):
                self.assertFalse(m.morning_event_matches(events, proof))

    def test_morning_closure_cannot_use_afternoon_source_or_notice(self):
        completion_scope_matches = import_module('mgs_automation_supervisor').completion_scope_matches
        key = m.DEC23_MORNING_KEY
        source = {'scheduled_at': m.DEC23_MORNING_SLOT, 'contract_hash': m.DEC23_HASH, 'origin_thread_id': m.THREAD}
        obs = {'status': 'OK', 'verified': True, 'source': {'contract_hash': m.DEC23_HASH}, 'operation': key,
               'slot': m.DEC23_MORNING_SLOT, 'target': m.DEC23_MORNING_SOURCE,
               'original_notice_id': m.DEC23_MORNING_NOTICE, 'message_id': '123'}
        self.assertTrue(completion_scope_matches(source, obs, operation=key))
        for change in ({'target': m.DEC23_SOURCE}, {'slot': m.DEC23_SLOT}, {'operation': m.DEC23_KEY},
                       {'original_notice_id': m.DEC23_NOTICE}, {'message_id': m.DEC23_MORNING_NOTICE}):
            with self.subTest(change=change):
                self.assertFalse(completion_scope_matches(source, obs | change, operation=key))

    def test_only_exact_proven_credit_is_excluded(self):
        proof = {'business_id': 'bm', 'account_id': 'account', 'event_time': '2026-12-22T11:58:45+0000',
                 'ref': '123456789012-456789012345', 'amount_usd': '0.01'}
        fields = {'new_value': 1, 'currency': 'USD', 'transaction': proof['ref']}
        event = {'event_type': 'ad_account_billing_charge', 'event_time': proof['event_time'], 'extra_data': json.dumps(fields)}
        self.assertTrue(m.matches_non_card_event(proof, 'bm', 'account', event))
        self.assertFalse(m.matches_non_card_event(proof, 'another-bm', 'account', event))
        self.assertFalse(m.matches_non_card_event(proof, 'bm', 'another-account', event))
        self.assertFalse(m.matches_non_card_event(proof, 'bm', 'account', event | {'event_time': '2026-12-22T11:58:46+0000'}))
        for change in ({'new_value': 2}, {'currency': 'EUR'}, {'transaction': '123456789012-4567890123450'},
                       {'another_reference': '555555555555-999999999999'}):
            with self.subTest(change=change):
                self.assertFalse(m.matches_non_card_event(proof, 'bm', 'account', event | {'extra_data': json.dumps(fields | change)}))

    def test_observer_rejects_native_alias_wrong_slot_and_original_notice(self):
        from mgs_automation_supervisor import completion_scope_matches
        source = {'scheduled_at': m.DEC22_SLOT, 'contract_hash': m.DEC22_HASH, 'origin_thread_id': m.THREAD}
        obs = {'status': 'OK', 'verified': True, 'source': {'contract_hash': m.DEC22_HASH}, 'operation': m.DEC22_KEY,
               'slot': m.DEC22_SLOT, 'target': m.DEC22_SOURCE, 'original_notice_id': m.DEC22_NOTICE, 'message_id': '123'}
        self.assertTrue(completion_scope_matches(source, obs, operation=m.DEC22_KEY))
        for change in ({'target': m.SOURCE}, {'slot': '2026-12-23T21:02:00-05:00'}, {'operation': m.CURRENT_KEY}, {'message_id': m.DEC22_NOTICE}):
            with self.subTest(change=change):
                self.assertFalse(completion_scope_matches(source, obs | change, operation=m.DEC22_KEY))

    def test_successor_requires_its_own_source_slot_and_notice(self):
        from mgs_automation_supervisor import completion_scope_matches
        source = {'scheduled_at': m.DEC23_SLOT, 'contract_hash': m.DEC23_HASH, 'origin_thread_id': m.THREAD}
        obs = {'status': 'OK', 'verified': True, 'source': {'contract_hash': m.DEC23_HASH}, 'operation': m.DEC23_KEY,
               'slot': m.DEC23_SLOT, 'target': m.DEC23_SOURCE, 'original_notice_id': m.DEC23_NOTICE, 'message_id': '123'}
        self.assertTrue(completion_scope_matches(source, obs, operation=m.DEC23_KEY))
        for change in ({'target': m.SOURCE}, {'target': m.DEC22_SOURCE}, {'slot': m.DEC22_SLOT},
                       {'operation': m.DEC22_KEY}, {'original_notice_id': m.DEC22_NOTICE}, {'message_id': m.DEC23_NOTICE}):
            with self.subTest(change=change):
                self.assertFalse(completion_scope_matches(source, obs | change, operation=m.DEC23_KEY))

    def test_successor_routes_own_receipt_and_preserves_verify_only(self):
        import mgs_automation_supervisor as supervisor
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            run = base / m.DEC23_RUN
            run.mkdir(parents=True)
            (run / 'recovery-financial-validation.json').write_text('{}')
            profiles = base / 'profiles'
            jobs = profiles / 'zeus/cron'
            jobs.mkdir(parents=True)
            (jobs / 'jobs.json').write_text(json.dumps({'jobs': [{'id': m.JOB}]}))
            source = {'job_id': m.JOB, 'contract_hash': m.DEC23_HASH, 'scheduled_at': m.DEC23_SLOT, 'origin_thread_id': m.THREAD}
            row = {'key': m.DEC23_KEY, 'source_key': m.DEC23_SOURCE, 'source': json.dumps(source)}
            with patch.object(supervisor, 'PROFILES', profiles), patch.object(m, 'resume', return_value={'receipt': 'fixture'}) as resume:
                supervisor.run_worker(row, 'verify_only', base=base)
                self.assertEqual(resume.call_args.kwargs, {'base': base, 'verify_only': True, 'key': m.DEC23_KEY})
                with self.assertRaises(supervisor.ScopeBlocked):
                    supervisor.run_worker(row | {'source_key': m.DEC22_SOURCE}, 'resume_safe', base=base)
                self.assertEqual(resume.call_count, 1)


class FinanceDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / m.RUN
        self.root.mkdir(parents=True)
        self.snapshot = {'sheets': []}
        (self.root / 'recovery-final-workbook-0114.json').write_text(json.dumps(self.snapshot))
        self.receipt = {'h_read_times': {'1': '2026-11-08T23:50:00-05:00', '2': '2026-11-09T00:28:00-05:00'}}
        self.contract = {'spreadsheet_id': 'fixture', 'sheet_id': 1}
        self.sent = []
        self.job = {'id': m.JOB, 'enabled': True, 'state': 'scheduled'}
        self.patches = [patch.object(m, 'validate', return_value=(self.receipt, self.contract)),
                        patch.object(m, 'native_contract_hash', return_value=m.HASH)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def transport(self, payload, **kwargs):
        self.sent.append(kwargs['prior_id'])
        self.assertEqual(kwargs['channel'], m.THREAD)
        self.assertEqual(payload['allowed_mentions']['parse'], [])
        if kwargs['prior_id'] is None:
            kwargs['on_created']('123')
        return '123'

    def test_delivery_then_retry_only_gets_exact_registered_id(self):
        a = m.resume(self.job, base=self.base, transport=self.transport)
        b = m.resume(self.job, base=self.base, transport=self.transport, verify_only=True)
        self.assertEqual(self.sent, [None, '123'])
        self.assertEqual(a['message_id'], b['message_id'])

    def test_failed_get_keeps_accepted_id_and_frozen_payload(self):
        def failed(payload, **kwargs):
            kwargs['on_created']('456')
            raise RuntimeError('fixture GET failure')
        with self.assertRaises(RuntimeError):
            m.resume(self.job, base=self.base, transport=failed)
        state = m.load(self.root / 'financial-delivery.json')
        self.assertEqual(state['message_id'], '456')
        m.resume(self.job, base=self.base, transport=self.transport)
        self.assertEqual(self.sent, ['456'])

    def test_verify_only_never_starts_post(self):
        with self.assertRaises(ValueError):
            m.resume(self.job, base=self.base, transport=self.transport, verify_only=True)
        self.assertEqual(self.sent, [])
        self.assertFalse((self.root / 'financial-delivery.json').exists())

    def test_current_occurrence_has_distinct_snapshot_and_nonce(self):
        key = '6a8f887c7ddb0077beeeb05b'
        run, snapshot = m.RECOVERIES[key]
        root = self.base / run
        root.mkdir(parents=True)
        (root / snapshot).write_text(json.dumps(self.snapshot))
        self.receipt.update(scheduled_at='2026-11-09T08:02:00-05:00',
                            validated_metrics_at='2026-11-09T10:42:48-05:00')
        m.resume(self.job, base=self.base, transport=self.transport, key=key)
        state = m.load(root / 'financial-delivery.json')
        self.assertEqual(state['continuity_key'], key)
        self.assertEqual(state['payload']['nonce'], key)
        self.assertIn('09/11 às 08h02', state['payload']['content'])
        self.assertIn('09/11 às 10h42', state['payload']['content'])
        self.assertFalse((self.root / 'financial-delivery.json').exists())
        m.resume(self.job, base=self.base, transport=self.transport,
                 key=key, verify_only=True)
        self.assertEqual(self.sent, [None, '123'])

    def test_paused_active_and_changed_contract_do_not_deliver(self):
        for edits in ({'enabled': False}, {'state': 'paused'}, {'fire_claim': 'active'}):
            with self.assertRaises(ValueError):
                m.resume(self.job | edits, base=self.base, transport=self.transport)
        with patch.object(m, 'native_contract_hash', return_value='changed'):
            with self.assertRaises(ValueError):
                m.resume(self.job, base=self.base, transport=self.transport)
        self.assertEqual(self.sent, [])

    def test_snapshot_drift_denies_replay(self):
        m.resume(self.job, base=self.base, transport=self.transport)
        (self.root / 'recovery-final-workbook-0114.json').write_text('{}')
        with self.assertRaises(ValueError):
            m.resume(self.job, base=self.base, transport=self.transport)
        self.assertEqual(self.sent, [None])

    def test_authored_comparison_preserves_notes_and_formulas(self):
        sheet = {'properties': {'sheetId': 1}, 'data': [{'rowData': [{'values': [
            {'userEnteredValue': {'formulaValue': '=ROUND(SUM(A1),2)'}, 'note': 'source'}]}]}]}
        changed = copy.deepcopy(sheet)
        changed['data'][0]['rowData'][0]['values'][0]['note'] = 'other'
        self.assertNotEqual(m.authored(sheet), m.authored(changed))

    def test_newer_scheduled_slot_not_certified_by_old_delivery(self):
        (self.root / 'financial-delivery.json').write_text('{}')
        (self.root / 'recovery-financial-validation.json').write_text(json.dumps(
            {'validated_metrics_at': '2026-11-09T01:14:29-05:00'}))
        job = self.job | {'last_run_at': '2026-11-09T08:02:00-05:00'}
        self.assertIsNone(m.observation(job, base=self.base))

    def test_concurrent_sort_preserves_complete_rows_and_rejects_data_change(self):
        a = {'basicFilter': {'range': {'startRowIndex': 0, 'endRowIndex': 2,
                                      'endColumnIndex': 10},
                             'sortSpecs': [{'dimensionIndex': 7, 'sortOrder': 'ASCENDING'}]},
             'data': [{'rowData': [{'values': [{'note': 'ID da conta: 2',
                                               'userEnteredValue': {'numberValue': 20}}]},
                                  {'values': [{'note': 'ID da conta: 1',
                                               'userEnteredValue': {'numberValue': 10}}]}]}]}
        b = copy.deepcopy(a)
        b['data'][0]['rowData'].reverse()
        b['basicFilter']['sortSpecs'][0]['dimensionIndex'] = 8
        self.assertEqual(m.sorted_view(a), m.sorted_view(b))
        b['data'][0]['rowData'][0]['values'][0]['note'] += ' modified'
        self.assertNotEqual(m.sorted_view(a), m.sorted_view(b))


class CurrentFinanceOccurrenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / m.RECOVERIES[m.CURRENT_KEY][0]
        self.root.mkdir(parents=True)
        self.ids = [str(i) for i in range(55)]
        self.book = {
            'sheets': [{'properties': {'sheetId': 271321738}, 'data': [{'rowData': [
                {'values': [{'note': 'ID da conta: ' + aid}]} for aid in self.ids]}]}]}
        self.contract = {'thread_id': m.THREAD, 'business_id': '155263197283282',
                         'spreadsheet_id': '1PrKBawAGgRxx1LPcjcf8U6QH4ZcJfJTn-niJ2SzCdyU',
                         'sheet_id': 271321738, 'account_ids': self.ids,
                         'pay_now_account_ids': self.ids[:40],
                         'h_source': 'accounts_list_outstanding_balance'}
        self.receipt = {'continuity_key': m.CURRENT_KEY, 'accounts': 55,
                        'fresh_metrics_count': 55, 'fresh_h_count': 40, 'pending_ui': [],
                        'scheduled_at': m.CURRENT_SLOT, 'native_contract_hash': m.CURRENT_HASH,
                        'source_key': m.SOURCE + ':20261118T0802', 'business_refresh_complete': True,
                        'groups': {'Cartão de crédito': 15, 'Linha de crédito': 40},
                        'h_read_times': {aid: '2026-11-18T10:00:00-05:00' for aid in self.ids[:40]},
                        'validated_metrics_at': '2026-11-18T11:09:16-05:00',
                        'average_periods': [['2026-11-15', '2026-11-17']],
                        'month_periods': [['2026-11-01', '2026-11-18']],
                        'invoices': {'period': '2026-10-01', 'pending': 30, 'due_usd': '417864.11'},
                        'D_verified_published_ids': self.ids[:8], 'historical_blank_d': []}
        for name in ('source_to_live_sheet_cgij_exact', 'invoice_source_to_live_sheet_ef_exact',
                     'h_source_to_live_sheet_and_note_exact', 'd_ledger_to_live_sheet_exact',
                     'h_original_collection_times_preserved', 'other_sheet_data_unchanged'):
            self.receipt[name] = True
        for name in ('payments_executed', 'billing_changes', 'meta_writes', 'cron_changes'):
            self.receipt[name] = 0
        cp = self.base / 'data/meta-manual-payments/digital-trust-workbook-contract.json'
        cp.parent.mkdir(parents=True)
        cp.write_text(json.dumps(self.contract))
        (self.root / 'recovery-final-workbook.json').write_text(json.dumps(self.book))
        self.save_receipt()
        self.job = {'id': m.JOB, 'enabled': True, 'state': 'scheduled',
                    'last_dispatch': {'scheduled_at': m.CURRENT_SLOT},
                    'last_run_at': '2026-11-18T08:09:08-05:00'}

    def save_receipt(self):
        (self.root / 'recovery-financial-validation.json').write_text(json.dumps(self.receipt))

    def test_actual_validator_accepts_55_and_rejects_missing_proof(self):
        m.validate(self.base, lambda _: self.book, key=m.CURRENT_KEY)
        self.receipt['h_read_times'].pop('0')
        self.save_receipt()
        with self.assertRaises(ValueError):
            m.validate(self.base, lambda _: self.book, key=m.CURRENT_KEY)

    def test_no_cross_slot_or_old_contract_authority(self):
        with patch.object(m, 'native_contract_hash', return_value=m.CURRENT_HASH):
            self.assertTrue(m.scope(self.job, key=m.CURRENT_KEY))
            for edit in ({'enabled': False}, {'fire_claim': {'by': 'other'}},
                         {'last_dispatch': {'scheduled_at': '2026-11-18T14:02:00-05:00'}}):
                self.assertFalse(m.scope(self.job | edit, key=m.CURRENT_KEY))
            self.assertFalse(m.scope(self.job, key=m.KEY))

    def test_current_delivery_idempotency_and_occurrence_target(self):
        calls = []
        def transport(payload, **kwargs):
            calls.append(kwargs['prior_id'])
            self.assertEqual(payload['nonce'], m.CURRENT_KEY)
            self.assertEqual(payload['content'].count('• '), 6)
            self.assertIn('55/55', payload['content'])
            if kwargs['prior_id'] is None:
                kwargs['on_created']('789')
            return '789'
        with patch.object(m, 'native_contract_hash', return_value=m.CURRENT_HASH):
            result = m.resume(self.job, base=self.base, reader=lambda _: self.book,
                              transport=transport, key=m.CURRENT_KEY)
            m.resume(self.job, base=self.base, reader=lambda _: self.book,
                     transport=transport, key=m.CURRENT_KEY, verify_only=True)
        self.assertEqual(calls, [None, '789'])
        self.assertEqual(result['target'], m.SOURCE + ':20261118T0802')

    def test_wrong_period_and_changed_workbook_fail_closed(self):
        changed = copy.deepcopy(self.book)
        changed['sheets'][0]['data'][0]['rowData'][0]['values'][0]['note'] += 'changed'
        with self.assertRaises(ValueError):
            m.validate(self.base, lambda _: changed, key=m.CURRENT_KEY)
        self.receipt['month_periods'] = [['2026-11-01', '2026-11-19']]
        self.save_receipt()
        with self.assertRaises(ValueError):
            m.validate(self.base, lambda _: self.book, key=m.CURRENT_KEY)

    def test_supervisor_routes_same_occurrence_to_adapter_without_agent(self):
        import mgs_automation_supervisor as supervisor
        jobs = self.base / 'profiles/zeus/cron'
        jobs.mkdir(parents=True)
        (jobs / 'jobs.json').write_text(json.dumps({'jobs': [self.job]}))
        row = {'key': m.CURRENT_KEY, 'source': json.dumps({'job_id': m.JOB})}
        with patch.object(supervisor, 'PROFILES', self.base / 'profiles'), \
                patch.object(m, 'resume', return_value={'receipt': 'verified'} ) as resume:
            result = supervisor.run_worker(row, 'verify_only', base=self.base)
        self.assertTrue(result.startswith('Resolvido:'))
        self.assertEqual(resume.call_args.kwargs['key'], m.CURRENT_KEY)
        self.assertTrue(resume.call_args.kwargs['verify_only'])


if __name__ == '__main__':
    unittest.main()
