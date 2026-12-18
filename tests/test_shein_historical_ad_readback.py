"""Offline regression for scoped verification of already-deleted historic ads."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ares_campaign_v3 import shein_manual_takeover as m, shein_single_clone as d


class HistoricalAdReadback(unittest.TestCase):
    def setUp(self):
        self.base = Path('/fixture')
        self.rid = 'shein-1234567890123456789'
        self.req = dict(request_id='shein-1234567890123456790', account='act0', source_channel_id='parent0', source_thread_id='thread0')
        self.policy = dict(policy_id='policy0', historical_ad_readback={'enabled': True}, scope=dict(account_id='act0', parent_channel_id='parent0', thread_id='thread0'))
        self.ad = dict(id='a0', account_id='act0', campaign_id='c0', adset_id='s0', status='DELETED', effective_status='DELETED', creative={'id':'cr0', 'object_story_spec':{'video_data':{'video_id':'v0'}}})
        self.results = {'c0_campaign': dict(id='c0', account_id='act0', name='001', status='PAUSED', effective_status='PAUSED', daily_budget='500', bid_strategy='COST_CAP', start_time='clock0'),
                        'c0_adsets': {'data':[dict(id='s0', account_id='act0', campaign_id='c0', status='PAUSED', effective_status='PAUSED', bid_amount=9, start_time='clock0')]},
                        'c0_ads': {'data':[]}}
        with patch.object(d, '_batch', return_value={**self.results, 'c0_ads':{'data':[dict(self.ad, status='PAUSED', effective_status='WITH_ISSUES')]}}):
            self.pinned = m.capture_live(self.base, {'campaign_ids':['c0']}, None, None, account='act0')
        self.receipt = dict(policy_id='policy0', account_id='act0', campaigns=self.pinned, pins={'state.json':'state-hash','checkpoints/cp.json':'cp-hash'})

    def run_case(self, second, request=None):
        with patch.object(m,'validate',return_value=self.receipt), patch.object(m,'sha',return_value='receipt-hash'), \
             patch('ares_campaign_v3.shein_activation_coordination.policy',return_value=self.policy), \
             patch.object(d,'_batch',side_effect=[self.results,second]) as batch:
            result = m.verify_live(self.base,self.rid,None,None,resume_request=request or self.req)
            self.assertEqual(batch.call_args.args[2][0]['path'],'a0')
            return result

    def test_deleted_readback_fills_edge_without_changing_receipt(self):
        baseline = copy.deepcopy(self.receipt)
        for edge in ([], [self.ad]):
            self.results['c0_ads']['data'] = edge
            result = self.run_case({'a0':self.ad})
            self.assertEqual(result['verified_deleted_ad_ids'],['a0'])
            self.assertEqual(result['identities'],[('identity','v0')])
            self.assertEqual(result['record_sha256'],'receipt-hash')
        self.assertEqual(self.receipt,baseline)

    def test_identity_status_or_readback_failure_never_admits(self):
        for fields in ({'account_id':'other'}, {'campaign_id':'other'}, {'adset_id':'other'}, {'id':'other'},
                       {'status':'ARCHIVED'}, {'effective_status':'PAUSED'}, {'creative':None},
                       {'creative':{'id':'other','object_story_spec':{'video_data':{'video_id':'v0'}}}},
                       {'creative':{'id':'cr0','object_story_spec':{'video_data':{'video_id':'other'}}}}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.run_case({'a0':dict(self.ad, **fields)})
        with self.assertRaises(KeyError):
            self.run_case({})

    def test_missing_policy_other_lane_or_replay_does_not_try_direct_read(self):
        original = self.policy['historical_ad_readback']
        for req, enabled in (({**self.req, 'source_thread_id':'other'}, True), (self.req, False),
                             ({**self.req, 'request_id':self.rid}, True)):
            self.policy['historical_ad_readback'] = {'enabled':enabled}
            with patch.object(m,'validate',return_value=self.receipt), \
                 patch('ares_campaign_v3.shein_activation_coordination.policy',return_value=self.policy), \
                 patch.object(d,'_batch',return_value=self.results) as batch:
                with self.assertRaises(ValueError): m.verify_live(self.base,self.rid,None,None,resume_request=req)
                self.assertEqual(batch.call_count,1)
        self.policy['historical_ad_readback'] = original

    def test_extra_ad_terminal_parent_or_commercial_drift_stays_blocked(self):
        for change in ('extra', 'parent', 'adset', 'budget'):
            with self.subTest(change=change):
                before = copy.deepcopy(self.results)
                if change == 'extra': self.results['c0_ads']['data'] = [dict(self.ad,id='extra')]
                if change == 'parent': self.results['c0_campaign']['status'] = 'DELETED'
                if change == 'adset': self.results['c0_adsets']['data'][0]['effective_status'] = 'ARCHIVED'
                if change == 'budget': self.results['c0_campaign']['daily_budget'] = '501'
                with self.assertRaises(ValueError): self.run_case({'a0':self.ad})
                self.results = before

if __name__ == '__main__':
    unittest.main()
