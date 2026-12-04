import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import ares_autonomous_intake as intake
import mgs_flat_maintenance as maintenance


class IsolationTests(unittest.TestCase):
    def test_old_intent_is_deferred_and_other_generation_moves(self):
        b = maintenance.b
        old, new = 'OldGeneration1', 'NewGeneration2'
        dest = 'OldDestination1'
        nodes = {key: {'id': key, 'name': 'SHEIN_US_EN', 'mimeType': b.FOLDER,
                       'parents': [b.SOURCE_ROOT], 'driveId': b.SOURCE_DRIVE,
                       'version': '1', 'trashed': False} for key in (old, new)}
        for key, parent in [('RawOld1', old), ('RawNew2', new)]:
            nodes[key] = {'id': key, 'parents': [parent], 'mimeType': 'video/mp4', 'sha256Checksum': 'a'*64}
        p = {'schema': 'mgs.flat.layout.move.plan.v1', 'access_confirmation':'1566825959645253764',
             'objects':{old:{'id':old,'source_parent':b.SOURCE_ROOT,'destination_parent':dest,'metadata_before':nodes[old]}}, 'allowed_destination_ids':[dest]}
        p['plan_sha256'] = maintenance.f.sha(p)
        intent = {'binding':{'source_parent':b.SOURCE_ROOT,'destination_parent':dest,'metadata_before':nodes[old], 'plan_sha256':p['plan_sha256']}, 'started_at':'2026-12-03T00:09:56+00:00'}
        proofs = [{'source_id':x,'raw_sha256':'a'*64,'clean_source_id':x+'x','clean_sha256':'b'*64} for x in ('RawOld1','RawNew2')]
        claims = {'claims':{'batch':{'status':'complete','proofs':proofs}}}
        def read(path, default=None):
            if Path(path).name=='plan.json': return p
            if Path(path).name=='maintenance-journal.json': return {'intents':{'move:'+old:intent}}
            return default
        with contextlib.ExitStack() as s:
            for mod, sym, kwargs in [(maintenance.f,'authority',{}),(maintenance.flat,'policy',{'return_value':True}),(maintenance.flat,'registered_operations',{'return_value':['SHEIN_US_EN']}),(maintenance.intake,'locked_state',{'return_value':contextlib.nullcontext(claims)}),(b,'queue_lock',{'return_value':contextlib.nullcontext(True)}),(b,'read_json',{'side_effect':read}),(b,'atomic_json',{}),(b,'Drive',{}),(maintenance.t,'OwnerDrive',{}),(maintenance.t,'Journal',{}),(maintenance.cut,'inventory',{'return_value':nodes})]:
                s.enter_context(patch.object(mod,sym,**kwargs))
            s.enter_context(patch('mgs_flat_consolidation.enabled',return_value=False))
            transfer = s.enter_context(patch.object(maintenance,'transfer_tree',return_value={'receipt_file_id':'receipt'}))
            result = maintenance.run(apply=True, creative_only=True)
        self.assertEqual(result['blocked_generations'], [{'root_id':old,'operation':'SHEIN_US_EN','reason':'AMBIGUOUS_MOVE_NO_REPLAY'}])
        self.assertEqual([x.args[2] for x in transfer.call_args_list], [new])

    def test_stage_cannot_adopt_foreign_or_unreserved_folder(self):
        import ares_intake_stage as stage
        entry = {'batch':{'batch_id':'a'*32,'flat_request_id':'b'*32,'operation':'SHEIN_US_EN'},'status':'claimed','staging_isolation':True}
        d = Mock()
        d.meta.return_value={'id':'NativeFolder1','name':'SHEIN_US_EN','mimeType':stage.b.FOLDER,'driveId':stage.b.SOURCE_DRIVE,'parents':[stage.b.SOURCE_ROOT],'trashed':False,'properties':{}}
        with self.assertRaisesRegex(stage.StageError,'STAGE_FOLDER_BINDING'):
            stage.verify_folder(d,'NativeFolder1',stage.b.SOURCE_ROOT,'SHEIN_US_EN','stage:'+entry['batch']['batch_id'],{})
        d.api.assert_not_called()

    def test_landed_folder_reused_after_timeout_without_repeating_post(self):
        from mgs_archive_owner_transport import Journal
        import ares_intake_stage as stage
        parent = stage.b.SOURCE_ROOT
        fid, name, key = 'ReservedNativeID', 'SHEIN_US_EN', 'stage:'+'a'*32
        row = {'id':fid,'name':name,'driveId':stage.b.SOURCE_DRIVE,'mimeType':stage.b.FOLDER,'parents':[parent],
               'trashed':False,'properties':{'mgsArchiveKey':key,'mgsArchiveType':'flat_intake_stage'}}
        d = Mock()
        d.meta.side_effect = [stage.b.ArchiveError('DRIVE_HTTP_404'), row, row]
        d.api.side_effect = [{'ids':[fid]}, TimeoutError('transport')]
        with tempfile.TemporaryDirectory() as tmp, patch.object(stage.f,'permissions',return_value=[]):
            path=Path(tmp)/'journal.json'
            self.assertEqual(stage.bound_folder(d, Journal(path), parent, name, key, {}),fid)
            self.assertEqual(stage.bound_folder(d, Journal(path), parent, name, key, {}),fid)
        self.assertEqual([x.args[0] for x in d.api.call_args_list], ['GET','POST'])
        self.assertEqual(d.api.call_args_list[-1].args[3]['id'],fid)

    def test_monitor_discovers_new_request_and_marks_same_operation(self):
        flat=maintenance.flat
        rid,bid='a'*32,'b'*32
        entry={'flat_request_id':rid,'operation':'SHEIN_US_EN','source_id':'NewSource1','created_at':'a', 'destination_mode':'common'}
        batch=dict(entry,batch_id=bid,pending_total=1)
        blocked={'root_id':'OldGeneration1','operation':'SHEIN_US_EN','reason':'AMBIGUOUS_MOVE_NO_REPLAY'}
        run=Mock(return_value=Mock(returncode=0,stdout=__import__('json').dumps({'blocked_generations':[blocked]})))
        def read(path, default=None):
            names={intake.CONFIG.name:{'enabled':True,'authority_message_id':'1562188030205362227','source_root_id':intake.bridge.SOURCE_ROOT,'live_treatment_enabled':True},'upload-context-layout.json':{'upload_root_id':'UploadRoot1'}}
            return names.get(Path(path).name,default)
        with contextlib.ExitStack() as s:
            for mod,sym,kwargs in [(flat,'policy',{'return_value':True}),(intake.bridge,'Drive',{}),(intake.bridge,'read_json',{'side_effect':read}),(intake.bridge,'config_load',{'return_value':{'effective_after':'date'}}),(intake.bridge,'atomic_json',{}),(intake.layout,'check_folder',{}),(intake,'locked_state',{'return_value':contextlib.nullcontext({'claims':{},'completed':{}})}),(intake,'discover',{'return_value':[entry]}),(intake,'observe',{'return_value':{'stable':True}}),(intake,'make_batch',{'return_value':batch})]:
                s.enter_context(patch.object(mod,sym,**kwargs))
            s.enter_context(patch('subprocess.run',run))
            s.enter_context(patch('ares_archive_locations.upload_parent',return_value='p'))
            result=intake.monitor(polls=1,interval=0)
        self.assertEqual(result['status'],'pending')
        self.assertEqual(result['batch_id'],bid)
        self.assertTrue(result['staging_isolation_required'])
        self.assertEqual(result['maintenance_blocked'],[blocked])

    def test_misrouted_raw_cannot_complete_even_if_path_names_match(self):
        import ares_intake_stage as stage
        with self.assertRaisesRegex(stage.StageError,'STAGE_MEDIA_PARENT'):
            stage.require_media_parents({'VID':{'99_LEGACY':'newRaw','01_READY':'newReady'}},'VID',{'parents':['oldRaw']},{'parents':['newReady']},False)
        stage.require_media_parents({'VID':{'99_LEGACY':'newRaw','01_READY':'newReady'}},'VID',{'parents':['newRaw']},{'parents':['archived']},True)


if __name__ == '__main__':
    unittest.main()
