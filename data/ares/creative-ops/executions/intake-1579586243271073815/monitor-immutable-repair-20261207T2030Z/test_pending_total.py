import copy, hashlib, importlib.util, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

root=Path('/root/mgs-agent')
sys.path.insert(0,str(root/'scripts'))
spec=importlib.util.spec_from_file_location('intake_under_test',sys.argv.pop(1))
ai=importlib.util.module_from_spec(spec); spec.loader.exec_module(ai)
import ares_flat_intake as flat

fixture=ai.DATA/'intake-batches/batch-297119cdabb18fc7c033f78e3288ecfe.json'
batch=json.loads(fixture.read_bytes())

def run_monitor(saved, legacy=False, tamper_live=False):
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp); d=base/'archive'; p=d/'intake-batches'; p.mkdir(parents=True)
        descriptors=copy.deepcopy(batch['sources'])
        if legacy: descriptors=[{k:v for k,v in x.items() if k!='flat_request_id'} for x in descriptors]
        first=descriptors[0]
        descriptors.extend({**first,'source_id':f'outside{i}','flat_request_id':'other','created_at':'2099-01-01T00:00:00Z'} for i in range(101) if not legacy)
        if legacy: descriptors.append({**first,'source_id':'legacyNeighbor','operation':'CAR_BR_BR','created_at':'2099-01-01T00:00:00Z'})
        fresh=ai.make_batch(descriptors,set())
        if tamper_live:
            fresh['sources'][0]['sha256']='f'*64
            fresh['batch_id']=batch['batch_id']
        dest=p/('batch-'+fresh['batch_id']+'.json'); dest.write_bytes(json.dumps(saved,indent=1).encode())
        before=dest.stat().st_ino,hashlib.sha256(dest.read_bytes()).hexdigest()
        inv=base/'data/ares/creative-ops/inventory/assets.jsonl'; inv.parent.mkdir(parents=True); inv.touch()
        cfg=d/'intake-config.json'; cfg.write_text(json.dumps({'enabled':True,'authority_message_id':'1562188030205362227','source_root_id':ai.bridge.SOURCE_ROOT,'live_treatment_enabled':True,'batch_limit':4}))
        (d/'upload-context-layout.json').write_text('{"upload_root_id":"offline"}')
        with patch.multiple(ai,DATA=d,CONFIG=cfg,STATE=d/'intake-state.json'), patch.object(ai.bridge,'BASE',base), patch.object(ai.bridge,'Drive',return_value=object()), patch.object(ai.bridge,'config_load',return_value={'effective_after':'offline'}), patch.object(ai.layout,'check_folder'), patch('ares_archive_locations.upload_parent',return_value='offline'), patch.object(flat,'policy',return_value={} if not legacy else None), patch.object(ai,'discover',return_value=descriptors), patch.object(ai,'make_batch',return_value=fresh), patch.object(ai,'observe',return_value={'stable':True}), patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,stdout='{}',stderr='')):
            try: return ai.monitor(polls=1,interval=0)
            finally: assert before==(dest.stat().st_ino,hashlib.sha256(dest.read_bytes()).hexdigest())

class Regression(unittest.TestCase):
    def test_real_shape_reopens_with_live_total_without_mutating_manifest(self):
        actual=run_monitor(batch)
        self.assertEqual((actual['status'],actual['batch_id'],actual['pending']),('pending',batch['batch_id'],105))
    def test_old_manifest_not_accepted_on_identity_changes(self):
        for key in ('flat_request_id','requested_by_discord_id','destination_mode','operation','batch_id'):
            with self.subTest(key=key),self.assertRaises(ai.IntakeError):run_monitor({**batch,key:'changed'})
        for key in ('source_id','version','sha256','source_parent_id'):
            x=copy.deepcopy(batch);x['sources'][0][key]='changed'
            with self.subTest(key=key),self.assertRaises(ai.IntakeError):run_monitor(x)
        with self.assertRaises(ai.IntakeError):run_monitor(batch,tamper_live=True)
    def test_invalid_telemetry_and_corrupt_manifests_reject(self):
        for value in (None, False, '107', 3):
            with self.subTest(value=value),self.assertRaises(ai.IntakeError):run_monitor({**batch,'pending_total':value})
        with self.assertRaises(ai.IntakeError):run_monitor(None)
    def test_legacy_keeps_exact_matching(self):
        descriptors=[{k:v for k,v in x.items() if k!='flat_request_id'} for x in batch['sources']]
        legacy=ai.make_batch(descriptors,set())
        with self.assertRaises(ai.IntakeError):run_monitor(legacy,legacy=True)
        self.assertEqual(run_monitor({**legacy,'pending_total':5},legacy=True)['status'],'pending')

if __name__=='__main__':unittest.main()
