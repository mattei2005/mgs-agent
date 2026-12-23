"""Exact archived children can prove a report quiz independently of parent status."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

SCRIPT = Path(os.environ.get('MGS_TEST_SHEIN_DAILY_SCRIPT',
                             '/root/.hermes/profiles/ares/scripts/shein-daily-report.py'))
spec = importlib.util.spec_from_file_location('shein_daily_archived_tests', SCRIPT)
assert spec is not None and spec.loader is not None
daily = importlib.util.module_from_spec(spec)
spec.loader.exec_module(daily)


class ArchivedAds(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.account = self.root / '11'
        self.runner = daily.Runner.__new__(daily.Runner)
        self.runner.root = self.root
        self.runner.domains = {'11': 'yolokfx.com'}
        self.runner.policy, self.runner.bindings, self.runner.day = {}, [], '2026-12-21'
        self.parents = {'21': {'id': '21', 'account_id': '11', 'status': 'PAUSED'},
                        '22': {'id': '22', 'account_id': '11', 'status': 'ACTIVE'},
                        '23': {'id': '23', 'account_id': '11', 'status': 'DELETED'}}
        self.ad = {'id': '31', 'account_id': '11', 'campaign_id': '21', 'effective_status': 'ARCHIVED',
                   'creative': {'link_url': 'https://yolokfx.com/quiz/us/sh2-g002/'}}
        for file, value in [('selected', ['21', '22', '23']), ('campaigns', list(self.parents.values())),
                            ('adsets', []), ('ads', [])]:
            daily.save(self.account / (file + '.json'), value)
        self.runner.graph = Mock(return_value={'data': [self.ad]})

    def test_paused_parent_uses_exact_archived_ads_not_adsets_or_deleted_parent(self):
        self.runner.recover_archived_configuration(self.account, '11', ['21', '23'], self.parents)
        self.runner.graph.assert_called_once()
        path, params = self.runner.graph.call_args.args
        self.assertEqual(path, '21/ads')
        self.assertEqual(json.loads(params['effective_status']), ['ARCHIVED'])
        self.assertEqual(daily.load(self.account / 'ads.json'), [self.ad])
        self.assertEqual(daily.reporting_quiz([self.ad], '11', 'yolokfx.com'), 'v2')
        self.runner.recover_archived_configuration(self.account, '11', ['21'], self.parents)
        self.runner.graph.assert_called_once()

    def test_active_parent_with_no_ads_uses_only_the_exact_archived_ads_edge(self):
        archived = dict(self.ad, campaign_id='22')
        self.runner.graph.return_value = {'data': [archived]}
        self.runner.recover_archived_configuration(self.account, '11', ['22'], self.parents)
        path, params = self.runner.graph.call_args.args
        self.assertEqual(path, '22/ads')
        self.assertEqual(json.loads(params['effective_status']), ['ARCHIVED'])
        self.assertEqual(daily.load(self.account / 'ads.json'), [archived])
        self.assertEqual(daily.load(self.account / 'adsets.json'), [])
        self.assertEqual(daily.reporting_quiz([archived], '11', 'yolokfx.com'), 'v2')
        self.runner.recover_archived_configuration(self.account, '11', ['22'], self.parents)
        self.runner.graph.assert_called_once()

    def test_cross_campaign_account_duplicate_or_unarchived_result_does_not_write(self):
        bad = [[dict(self.ad, campaign_id='22')], [dict(self.ad, account_id='12')],
               [dict(self.ad, effective_status='ACTIVE')], [self.ad, self.ad]]
        for rows in bad:
            with self.subTest(rows=rows):
                self.runner.graph.return_value = {'data': rows}
                with self.assertRaises(AssertionError):
                    self.runner.recover_archived_configuration(self.account, '11', ['21'], self.parents)
                self.assertEqual(daily.load(self.account / 'ads.json'), [])
                self.assertFalse((self.account / 'ads-archived-recovery.json').exists())

    def test_campaign_edge_paginates_without_touching_account_cursor(self):
        daily.save(self.account / 'ads-pagination.json', {'keep': True})
        self.runner.graph.side_effect = [
            {'data': [self.ad], 'paging': {'next': 'page', 'cursors': {'after': 'cursor'}}},
            {'data': [dict(self.ad, id='32')]},
        ]
        self.runner.recover_archived_configuration(self.account, '11', ['21'], self.parents)
        self.assertEqual([r['id'] for r in daily.load(self.account / 'ads.json')], ['31', '32'])
        self.assertEqual(daily.load(self.account / 'ads-pagination.json'), {'keep': True})
        self.assertFalse((self.root / '21').exists())

    def test_cached_repair_only_uses_frozen_binding_and_selection(self):
        with patch.object(daily, 'Runner', return_value=self.runner) as factory:
            for invalid in ('11:99', '12:21', '11:23', 'act_11:21'):
                with self.subTest(target=invalid), self.assertRaises(AssertionError):
                    self.runner.recover_cached_archived_ads(invalid)
            factory.assert_not_called()
            self.runner.recover_cached_archived_ads('11:21')
            self.runner.recover_cached_archived_ads('11:21')
            factory.assert_called_once()
            self.runner.graph.assert_called_once()

    def test_cached_repair_active_parent_checks_quiz_without_repeating_get(self):
        self.runner.graph.return_value = {'data': [dict(self.ad, campaign_id='22')]}
        with patch.object(daily, 'Runner', return_value=self.runner) as factory:
            self.runner.recover_cached_archived_ads('11:22')
            self.runner.recover_cached_archived_ads('11:22')
        factory.assert_called_once()
        self.runner.graph.assert_called_once()
        self.assertEqual(self.runner.graph.call_args.args[0], '22/ads')

    def test_cached_repair_empty_edge_preserves_unknown(self):
        self.runner.graph.return_value = {'data': []}
        with patch.object(daily, 'Runner', return_value=self.runner), self.assertRaisesRegex(AssertionError, 'unavailable'):
            self.runner.recover_cached_archived_ads('11:21')
        self.assertEqual(daily.load(self.account / 'ads.json'), [])


class DeletedAds(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        state = Path(td.name)
        self.binding = {'account_id': '11', 'thread_id': '61'}
        self.runner = daily.Runner.__new__(daily.Runner)
        self.runner.root = state / '2026-12-22'
        self.runner.day = '2026-12-22'
        self.runner.policy, self.runner.bindings, self.runner.domains = {}, [self.binding], {'11': 'yolokfx.com'}
        self.account = self.runner.root / '11'
        old = state / '2026-12-21'
        self.completion = old / 'completion.json'
        daily.save(self.completion, {'date': old.name, 'status': 'COMPLETE_GET_VERIFIED', 'deliveries': [self.binding]})
        self.ads = [{'id': i, 'account_id': '11', 'campaign_id': '21', 'effective_status': 'DELETED',
                     'creative': {'link_url': 'https://yolokfx.com/quiz/us/sh2-g002/'}} for i in ('31', '32')]
        daily.save(old / '11' / 'ads.json', [dict(a, creative={'link_url': 'https://yolokfx.com/quiz/us/sh3-g002/'}) for a in self.ads])
        daily.save(old / '11' / 'selected.json', ['21'])
        daily.save(self.account / 'ads.json', [])
        daily.save(self.account / 'selected.json', ['21', '22'])
        self.runner.graph = Mock(side_effect=lambda adid, _: {a['id']: a for a in self.ads}[adid])

    def test_uses_exact_live_deleted_ad_identity_and_quiz_not_stale_cta(self):
        with patch.object(daily, 'Runner', return_value=self.runner) as factory:
            self.runner.recover_cached_deleted_ads('11:21')
            self.runner.recover_cached_deleted_ads('11:21')
        factory.assert_called_once()
        self.assertEqual([c.args[0] for c in self.runner.graph.call_args_list], ['31', '32'])
        self.assertEqual(daily.load(self.account / 'ads.json'), self.ads)
        receipt = daily.load(self.account / 'ads-deleted-recovery.json')
        self.assertEqual(receipt['source'], 'exact_ad_ids_live_GET_DELETED')
        self.assertEqual(daily.reporting_quiz(self.ads, '11', 'yolokfx.com'), 'v2')

    def test_wrong_thread_or_incomplete_previous_journal_cannot_trigger_reads(self):
        for status, thread in [('INCOMPLETE', '61'), ('COMPLETE_GET_VERIFIED', '62')]:
            daily.save(self.completion, {'date': '2026-12-21', 'status': status,
                                        'deliveries': [dict(self.binding, thread_id=thread)]})
            self.assertEqual(self.runner.recover_deleted_configuration(self.binding), set())
        self.runner.graph.assert_not_called()

    def test_ambiguous_quiz_or_unverified_status_preserves_missing_ads(self):
        for ad in [dict(self.ads[1], effective_status='ACTIVE'),
                   dict(self.ads[1], creative={'link_url': 'https://yolokfx.com/quiz/us/sh1-g002/'}),
                   dict(self.ads[1], creative={})]:
            with self.subTest(ad=ad):
                self.runner.graph.side_effect = [self.ads[0], ad]
                self.assertEqual(self.runner.recover_deleted_configuration(self.binding), set())
                self.assertEqual(daily.load(self.account / 'ads.json'), [])

    def test_cross_campaign_live_ad_fails_closed_before_writing(self):
        self.runner.graph.side_effect = [self.ads[0], dict(self.ads[1], campaign_id='22')]
        with self.assertRaisesRegex(AssertionError, 'identity mismatch'):
            self.runner.recover_deleted_configuration(self.binding)
        self.assertEqual(daily.load(self.account / 'ads.json'), [])
