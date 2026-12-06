"""Offline regression for distinct RAW IDs sharing one new clean lineage."""
import copy
import hashlib
import json
import unittest
from contextlib import nullcontext
from unittest.mock import Mock, patch
from pathlib import Path

import ares_archive_bridge as bridge
import ares_autonomous_intake as intake
import ares_flat_intake as flat
import ares_intake_archive_pipeline as pipeline
import ares_manager_delivery as delivery
import ares_manager_storage_standard as standard
import mgs_flat_maintenance as maintenance


def hashes(content):
    return dict(size=str(len(content)), md5=hashlib.md5(content).hexdigest(),
                sha256=hashlib.sha256(content).hexdigest())


class SameBatchRawDedupTests(unittest.TestCase):
    def setUp(self):
        self.op = 'SHEIN_US_EN'
        self.request_id = 'a' * 32
        self.content = {f'raw{i}': val for i, val in enumerate((b'same', b'unique-one', b'same', b'unique-two'))}
        self.rows = []
        for i in (0, 1, 3):
            clean = f'clean{i}'
            self.content[clean] = (f'clean fixture {i}').encode()
            self.rows.append(dict(asset_id=f'asset{i}', source_drive_id=f'raw{i}', asset_drive_id=clean,
                                  canonical_filename=clean + '.mp4', format='VID', operation=self.op,
                                  original_checksum=hashes(self.content[f'raw{i}'])['sha256'],
                                  clean_checksum=hashes(self.content[clean])['sha256'],
                                  duplicate_source_drive_ids=['raw2'] if i == 0 else [],
                                  source_manager='Nicolas', reservation_status='RESERVADO_PELO_GESTOR',
                                  ares_eligible=False, metadata_clean=True))
        self.batch = {'schema': 'mgs.intake.batch.v1', 'scope_type': 'flat_request',
                      'operation': self.op, 'manager_name': 'Nicolas', 'flat_request_id': self.request_id,
                      'sources': [dict(source_id=i, name=i + '.mp4', **hashes(self.content[i]))
                                  for i in ('raw2', 'raw1', 'raw0', 'raw3')]}
        self.seal(self.batch)
        self.entry = {'batch': self.batch, 'status': 'treated_waiting_archive', 'owner': 'only-writer',
                      'inventory_before': {}, 'archive_source_ids': [f'{key}{i}' for i in (0, 1, 3)
                                                                     for key in ('raw', 'clean')]}
        self.fake = Mock()
        self.fake.hashes.side_effect = lambda fid: hashes(self.content[fid])
        self.fake.meta.side_effect = lambda fid: dict(id=fid, name=fid + '.mp4',
            parents=['raw-bin' if fid.startswith('raw') else 'ready-bin'],
            driveId=bridge.SOURCE_DRIVE, trashed=False, size=hashes(self.content[fid])['size'],
            md5Checksum=hashes(self.content[fid])['md5'])
        self.fake.relative_parent.side_effect = lambda parent, root: [self.op, 'VID',
            '99_LEGACY' if parent == 'raw-bin' else '01_READY']

    @staticmethod
    def seal(batch):
        batch['batch_id'] = flat.digest({k: v for k, v in batch.items() if k != 'batch_id'})[:32]

    def inventory(self):
        return patch.object(Path, 'read_text', return_value='\n'.join(map(json.dumps, self.rows)))

    def test_archive_uses_three_pairs_with_alias_first(self):
        with self.inventory():
            self.assertEqual({r['asset_id'] for r in pipeline.scoped_rows(self.entry)}, {'asset0', 'asset1', 'asset3'})

    def test_each_raw_requires_its_own_native_bytes_before_completion(self):
        with self.inventory():
            proofs = intake.verify_completed(self.fake, self.batch, {})
        self.assertEqual({p['source_id'] for p in proofs}, {'raw0', 'raw1', 'raw2', 'raw3'})
        by_source = {p['source_id']: p for p in proofs}
        self.assertEqual(by_source['raw0']['clean_source_id'], by_source['raw2']['clean_source_id'])
        self.assertEqual({call.args[0] for call in self.fake.hashes.call_args_list if call.args[0].startswith('raw')},
                         {'raw0', 'raw1', 'raw2', 'raw3'})
        state = {'claims': {self.batch['batch_id']: copy.deepcopy(self.entry)}}
        with self.assertRaisesRegex(intake.IntakeError, 'INCOMPLETE_BATCH_PROOF'):
            intake.complete(state, self.batch['batch_id'], 'only-writer', [p for p in proofs if p['source_id'] != 'raw2'])
        self.assertNotIn('completed', state)
        intake.complete(state, self.batch['batch_id'], 'only-writer', proofs)
        self.assertEqual(set(state['completed']), set(by_source))
        released = {p['source_id']: p['raw_sha256'] for p in proofs}
        for fid in ('raw0', 'raw2'):
            self.assertTrue(maintenance.eligible_file({'id': fid, 'sha256Checksum': released[fid]}, {}, released))
        self.content['raw2'] = b'unverified alternate bytes'
        with self.inventory(), self.assertRaisesRegex(intake.IntakeError, 'FINAL_BINARY_PROOF'):
            intake.verify_completed(self.fake, self.batch, {})

    def test_pair_membership_is_exact_before_archive(self):
        original = self.entry['archive_source_ids']
        with self.inventory():
            for ids in (original[1:], original + ['outsider'], original + [original[0]], original + ['raw2']):
                with self.subTest(ids=ids), self.assertRaisesRegex(bridge.ArchiveError, 'EXACT_PAIR_MEMBERSHIP'):
                    pipeline.scoped_rows({**self.entry, 'archive_source_ids': ids})

    def test_outside_primary_ambiguous_lineage_collision_and_reservation_are_denied(self):
        primary = self.rows[0]
        for mutation, reason in (
            ({'source_drive_id': 'foreign', 'duplicate_source_drive_ids': ['raw0', 'raw2']}, 'NEW_PRIMARY_OUTSIDE_BATCH'),
            ({'asset_id': 'asset1'}, 'NEW_LINEAGE_COLLISION'),
            ({'duplicate_source_drive_ids': ['raw1', 'raw2']}, 'UNIQUE_LINEAGE'),
            ({'operation': 'OTHER'}, 'PIPELINE_OPERATION'),
            ({'ares_eligible': True}, 'NEW_LINEAGE_MANAGER_OR_RESERVATION'),
        ):
            with self.subTest(reason=reason), patch.dict(primary, mutation), self.inventory():
                with self.assertRaisesRegex((bridge.ArchiveError, intake.IntakeError), reason):
                    pipeline.scoped_rows(self.entry)

    def test_alias_must_match_primary_and_inventory_in_frozen_manifest(self):
        for sid, key, value in (('raw2', 'sha256', '0' * 64), ('raw0', 'sha256', '0' * 64),
                                ('raw2', 'md5', '0' * 32), ('raw2', 'size', '42'), ('raw2', 'sha256', None)):
            batch = copy.deepcopy(self.batch)
            next(x for x in batch['sources'] if x['source_id'] == sid)[key] = value
            self.seal(batch)
            with self.subTest(sid=sid, key=key), self.inventory():
                with self.assertRaisesRegex(bridge.ArchiveError, 'NEW_ALIAS_RAW_MISMATCH'):
                    pipeline.scoped_rows({**self.entry, 'batch': batch})
        batch = copy.deepcopy(self.batch)
        batch['sources'][0]['sha256'] = '0' * 64  # changing a sealed source is a separate denial
        with self.inventory(), self.assertRaisesRegex(flat.FlatIntakeError, 'FLAT_BATCH_DIGEST'):
            pipeline.scoped_rows({**self.entry, 'batch': batch})

    def test_historical_alias_preserves_reservation_without_a_new_pair(self):
        row = self.rows[0]
        batch = copy.deepcopy(self.batch)
        batch['sources'] = [x for x in batch['sources'] if x['source_id'] == 'raw2']
        self.seal(batch)
        entry = {**self.entry, 'batch': batch, 'archive_source_ids': [],
                 'inventory_before': {row['asset_id']: [intake.protected_fingerprint(row)]}}
        with self.inventory():
            self.assertEqual(pipeline.scoped_rows(entry), [])
        with patch.dict(row, {'reservation_status': 'changed'}), self.inventory():
            with self.assertRaisesRegex(intake.IntakeError, 'EXISTING_RESERVATION_CHANGED'):
                pipeline.scoped_rows(entry)

    def test_deliver_three_once_keep_four_source_results_and_replay_no_writes(self):
        bid = self.batch['batch_id']
        earlier = {'deliveries': [{'asset_id': 'historic', 'status': 'delivered'}], 'verified_at': 'first'}
        request = {'operation': self.op, 'manager_name': 'Nicolas', 'destination_mode': 'exclusive',
                   'requested_by_discord_id': 'synthetic-human', 'request_channel_id': 'synthetic-channel',
                   'request_message_id': 'synthetic-message', 'completed_batches': {'earlier': copy.deepcopy(earlier)},
                   'sources': [{'id': s['source_id']} for s in self.batch['sources']]}
        registry = {'requests': {self.request_id: request}}
        state = {'claims': {bid: {**self.entry, 'status': 'complete'}},
                 'completed': {s['source_id']: bid for s in self.batch['sources']}}
        with (self.inventory(), patch.object(bridge, 'read_json',
                side_effect=lambda p, default=None: registry if p == flat.REQUESTS else state),
                patch.object(intake, 'locked_state', return_value=nullcontext(state)),
                patch.object(bridge, 'atomic_json') as save,
                patch.object(standard, 'destination', return_value='same-target'),
                patch.object(delivery, 'deliver', side_effect=lambda aid, *a, **kw:
                    {'asset_id': aid, 'status': 'delivered', 'logical_id': 'one-stock-' + aid}) as deliver):
            result = flat.finalize_batch(self.batch)
            self.assertEqual([c.args[0] for c in deliver.call_args_list], ['asset0', 'asset1', 'asset3'])
            self.assertEqual([r['asset_id'] for r in result['deliveries']], ['asset0', 'asset1', 'asset0', 'asset3'])
            self.assertEqual(result['deliveries'][0], result['deliveries'][2])
            self.assertEqual(request['completed_batches']['earlier'], earlier)
            deliver.reset_mock()
            save.reset_mock()
            replay = flat.finalize_batch(self.batch)
            self.assertTrue(replay['replay'])
            self.assertEqual(replay['deliveries'], result['deliveries'])
            deliver.assert_not_called()
            save.assert_not_called()


if __name__ == '__main__':
    unittest.main()
