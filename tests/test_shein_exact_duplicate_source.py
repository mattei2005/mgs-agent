import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ares_campaign_v3 import shein_single_clone as runner


class TestExactDuplicateSource(unittest.TestCase):
    request = {'mode': 'pure_clone', 'source_number': 69, 'selected_source_campaign_id': '1234'}
    inventory = [{'id': '3456', 'name': '069 - Other'}, {'id': '1234', 'name': '069 - Selected'},
                 {'id': '4567', 'name': '169 - Different number'}]

    def test_pick_exact_id_without_using_inventory_order(self):
        for inventory in (self.inventory, list(reversed(self.inventory))):
            self.assertEqual(runner._select_same_account_source(self.request, inventory), '1234')

    def test_default_keeps_ambiguity_and_unique_resolution(self):
        request = {'mode': 'pure_clone', 'source_number': 69}
        with self.assertRaisesRegex(runner.RouteBlocked, 'missing or ambiguous'):
            runner._select_same_account_source(request, self.inventory)
        self.assertEqual(runner._select_same_account_source(request, self.inventory[1:]), '1234')

    def test_absent_or_mismatched_id_never_falls_back_to_number(self):
        for cid in ('7890', '4567'):
            with self.subTest(cid=cid), self.assertRaisesRegex(runner.RouteBlocked, 'does not match'):
                runner._select_same_account_source(dict(self.request, selected_source_campaign_id=cid), self.inventory)

    def test_invalid_ids_and_modes_fail_before_any_network_call(self):
        for change in ({'selected_source_campaign_id': value} for value in (None, True, 1234, ' 1234', '01234', 'act_1234')):
            with self.subTest(change=change), patch.object(runner, '_batch') as batch:
                with self.assertRaises(runner.RouteBlocked):
                    runner._prepare(dict(self.request, **change), {}, None, None)
                batch.assert_not_called()
        for change in ({'mode': 'clone_prestaged'}, {'mode': 'from_zero_prestaged'}, {'source_account': '5432'},
                       {'source_campaign_id': '1234'}, {'website_url': 'https://example.org/'}):
            with self.subTest(change=change), patch.object(runner, '_batch') as batch:
                with self.assertRaises(runner.RouteBlocked):
                    runner._prepare(dict(self.request, **change), {}, None, None)
                batch.assert_not_called()

    def test_fresh_readback_rejects_id_account_number_or_terminal_status(self):
        account = runner.account_id()
        first = {'account': {'id': 'act_' + account, 'name': runner.account_alias(), 'currency': 'USD',
                            'timezone_name': str(runner.account_timezone()), 'account_status': 1,
                            'disable_reason': 0, 'user_tasks': ['ADVERTISE']},
                 'identity': {'id': runner.SYSTEM_USER_ID, 'client_business_id': runner.BUSINESS_ID},
                 'campaigns': {'data': self.inventory}}
        live = {'id': '1234', 'account_id': account, 'name': '069 - Selected', 'status': 'ACTIVE'}
        for change in ({'id': '3456'}, {'account_id': '9999'}, {'name': '070 - Renamed'},
                       {'status': 'DELETED'}, {'status': 'ARCHIVED'}):
            with self.subTest(change=change), patch.object(runner, '_batch', side_effect=[first, {'campaign': dict(live, **change)}]) as batch:
                with self.assertRaisesRegex(runner.RouteBlocked, 'binding mismatch|eligibility changed'):
                    runner._prepare(self.request, {}, None, None)
                self.assertEqual(batch.call_args.args[2][0]['path'], '1234')


if __name__ == '__main__':
    unittest.main()
