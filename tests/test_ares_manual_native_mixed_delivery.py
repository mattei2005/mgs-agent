"""Offline tests for the two registered destinations in one native manual request."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import ares_manual_intake_completion as close  # pyright: ignore[reportMissingImports]


class MixedNativeManualDelivery(unittest.TestCase):
    def setUp(self):
        self.targets = {'IMG': 'correctImg01', 'VID': 'correctVid01'}
        self.plan = {
            'operation': 'SHEIN_US_EN', 'manager': 'Nicolas',
            'requested_manager_final_parents_by_format': self.targets,
            'native_origin': {'schema': 'mgs.manual.native.discord.batch.v1'},
        }
        self.batch = {
            'requested_by_discord_id': 'human', 'thread_id': 'thread',
            'request_message_id': 'request', 'sources': [
                {'mime_type': 'image/jpeg', 'clean_source_id': 'cleanImg'},
                {'mime_type': 'video/mp4', 'clean_source_id': 'cleanVid'},
            ],
        }
        p = patch('ares_manager_storage_standard.destination', side_effect=self.destination)
        p.start()
        self.addCleanup(p.stop)

    def destination(self, operation, fmt, manager, state):
        self.assertEqual((operation, manager, state), ('SHEIN_US_EN', 'Nicolas', 'exclusive'))
        return self.targets[fmt]

    def test_exact_registered_pair_accepted(self):
        self.assertEqual(close.mixed_native_targets(self.plan, self.batch), self.targets)

    def test_swapped_missing_arbitrary_or_legacy_targets_denied(self):
        for bad in ({'IMG': self.targets['VID'], 'VID': self.targets['IMG']},
                    {'VID': self.targets['VID']}, {**self.targets, 'VID': 'randomNew90'}):
            with self.subTest(bad=bad), self.assertRaises(close.CompletionError):
                close.mixed_native_targets({**self.plan, 'requested_manager_final_parents_by_format': bad}, self.batch)
        for bad in ({'native_origin': {}}, {'requested_manager_final_parent': self.targets['VID']}):
            with self.subTest(bad=bad), self.assertRaises(close.CompletionError):
                close.mixed_native_targets({**self.plan, **bad}, self.batch)

    def test_individual_receipt_stays_bound_to_format_destination_and_request(self):
        row = {'format': 'IMG', 'request_message_id': 'request', 'source_manager': 'Nicolas'}
        receipt = {'status': 'verified', 'destination_parent_id': self.targets['IMG'],
                   'request': {'requester_id': 'human', 'thread_id': 'thread', 'message_id': 'request'}}
        with patch.object(close.b, 'read_json', return_value=receipt):
            close.verify_native_batch_inventory(self.plan, self.batch, row, self.batch['sources'][0])
            with self.assertRaises(close.CompletionError):
                close.verify_native_batch_inventory(self.plan, self.batch, row, self.batch['sources'][1])
            with self.assertRaises(close.CompletionError):
                close.verify_native_batch_inventory(self.plan, self.batch, {**row, 'request_message_id': 'other'}, self.batch['sources'][0])

    def test_non_media_denied(self):
        bad = {**self.batch, 'sources': self.batch['sources'] + [{'mime_type': 'application/pdf'}]}
        with self.assertRaises(close.CompletionError):
            close.mixed_native_targets(self.plan, bad)

    def test_same_manual_batch_keeps_each_original_staging_parent(self):
        thread, user = '1582792518280417400', '1055570806945620030'
        parents = {'IMG': 'imgLegacy01', 'VID': 'vidLegacy01'}
        items = [dict(id='original' + fmt, name='original' + fmt, mimeType=mime,
                      parents=[parents[fmt]], raw_sha256='a' * 64, clean_sha256='b' * 64,
                      md5Checksum='c' * 32, size='22', createdTime='2026-12-19T00:00:00Z')
                 for fmt, mime in [('IMG', 'image/jpeg'), ('VID', 'video/mp4')]]
        plan = {**self.plan, 'schema': 'mgs.manual.intake.plan.v1', 'thread_id': thread,
                'expected_count': 2, 'source_parents_by_format': parents, 'items': items}
        execution = {'phase': 'complete', 'items': {x['id']: {
            'dest_id': f"clean{x['id']}", 'destination_verified': True,
            'inventory_verified': True, 'legacy_verified': True} for x in items}}
        audit = {'status': 'complete', 'received_sources': 2, 'pending_scoped': 0,
                 'all_metadata_clean': True, 'all_reservations_preserved': True,
                 'proofs': [{'source_id': x['id'], 'dest_id': f"clean{x['id']}"} for x in items]}
        batch = close.make_manual_batch(plan, items, execution, audit, user)
        self.assertEqual({close.manual_media_format(x['mime_type']): x['source_parent_id']
                          for x in batch['sources']}, parents)
        with self.assertRaisesRegex(close.CompletionError, 'MANUAL_NATIVE_MIXED_SOURCE_PARENT'):
            close.make_manual_batch({**plan, 'source_parents_by_format': {**parents, 'IMG': parents['VID']}},
                                    items, execution, audit, user)
