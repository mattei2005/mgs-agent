"""Offline acceptance checks for the deployed Creative Ops destination guard."""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[6]/'scripts'))
intake=importlib.import_module('ares_autonomous_intake')
standard=importlib.import_module('ares_manager_storage_standard')

BATCH={'scope_type':'flat_request','operation':'SHEIN_US_EN'}
ROW={'asset_path':'MGS-ARQUIVO/CRIATIVOS/SHEIN_US_EN/VID/NICOLAS - Usados/fixture.mp4','canonical_filename':'fixture.mp4','asset_id':'fixture-lineage','asset_drive_id':'fixture-logical','format':'VID','manager_media_folder_id':'fixture-used','manager_storage_code':'g006','manager_use_request_id':'fixture-use-request','manager_storage_state':'used','clean_checksum':'fixture-sha256','used_by':'1','meta_ad_id':'2','meta_creative_id':'3'}
ARCHIVE={'parents':['fixture-used'],'logical_source_id':'fixture-logical','lineage_id':'fixture-lineage','name':'fixture.mp4','stock_file_id':'fixture-stock','sha256Checksum':'fixture-sha256'}
RECEIPT={'schema':'mgs.manager.standard.use.v1','authority_message_id':standard.AUTHORITY,'status':'verified','request_id':'fixture-use-request','asset_id':'fixture-lineage','logical_id':'fixture-logical','stock_file_id':'fixture-stock','folder_id':'fixture-used','source_id':'fixture-exclusive','manager_code':'g006','sha256':'fixture-sha256','assignment':{'campaign_id':'1','ad_id':'2','creative_id':'3','adset_id':'4'}}
SLOT={'operation':'SHEIN_US_EN','format':'VID','manager_name':'Nicolas','exclusive_id':'fixture-exclusive'}

class ArchivedReuploadTests(unittest.TestCase):
    def test_exact_used_binding_and_prior_staging_contract(self):
        d=Mock()
        with patch('socket.socket.connect',side_effect=AssertionError('Offline test made a network call')), patch.object(intake.bridge,'read_json',return_value=RECEIPT), patch.object(standard,'find_slot',return_value=(SLOT,'used')), patch.object(standard,'validate_folder') as native:
            self.assertEqual(intake.existing_destination(d,BATCH,ROW,ARCHIVE),['SHEIN_US_EN','VID','NICOLAS - Usados'])
            native.assert_called_once_with(d,'fixture-used',operation='SHEIN_US_EN',fmt='VID',manager='g006',state='used')
            legacy=dict(ROW,asset_path='MGS-AGENTS/CRIATIVOS/OLD/01_READY/fixture.mp4')
            self.assertEqual(intake.existing_destination(d,{},legacy,None),['OLD','01_READY'])
            self.assertEqual(native.call_count,1)
            d.api.assert_not_called()

    def test_wrong_request_archive_or_use_fails_closed(self):
        d=Mock()
        cases=[({},ROW,ARCHIVE),(BATCH,ROW,None),(BATCH,ROW,dict(ARCHIVE,parents=['wrong'])),(BATCH,ROW,dict(ARCHIVE,lineage_id='wrong')),(BATCH,dict(ROW,asset_path=ROW['asset_path'].replace('NICOLAS','WRONG')),ARCHIVE),(BATCH,dict(ROW,used_by='9'),ARCHIVE),(BATCH,dict(ROW,asset_path=ROW['asset_path'].replace('fixture.mp4','other.mp4')),ARCHIVE),(BATCH,ROW,dict(ARCHIVE,stock_file_id='wrong')),(BATCH,ROW,dict(ARCHIVE,sha256Checksum='wrong'))]
        with patch('socket.socket.connect',side_effect=AssertionError('Offline test made a network call')), patch.object(intake.bridge,'read_json',return_value=RECEIPT), patch.object(standard,'find_slot',return_value=(SLOT,'used')), patch.object(standard,'validate_folder') as native:
            for idx,args in enumerate(cases):
                with self.subTest(case=idx),self.assertRaises(intake.IntakeError):
                    intake.existing_destination(d,*args)
            native.assert_not_called()
            d.api.assert_not_called()

if __name__=='__main__':unittest.main()
