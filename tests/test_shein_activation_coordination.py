import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from ares_campaign_v3 import shein_activation_coordination as flow, shein_manual_takeover as manual
from ares_campaign_v3.coordination import AccountWriterLeaseStore, WriterLeaseConflict


class TestActivationCoordination(unittest.TestCase):
    def test_exact_and_future_scoped_approval(self):
        p = flow.policy(ROOT)
        a = p['authority']; scope = p['scope']; initial = p['initial_exact_approval']; thread = scope['thread_id']
        delegation = dict(id=a['message_id'], thread_id=thread, author_id=a['author_id'], content=a['content'])
        prompt = dict(id=initial['prompt_id'], thread_id=thread, author_id='1508864261504630925', content='206–215: pendência operacional sem alterar as campanhas nem os anúncios?')
        answer = dict(id=initial['message_id'], thread_id=thread, author_id=scope['manager_id'], content=initial['content'])
        flow.check_authority(p, initial['request_id'], answer, prompt, delegation)
        for invalid in (dict(answer,author_id='1'),dict(answer,content='ative tudo'),dict(answer,thread_id='2')):
            with self.assertRaises(ValueError): flow.check_authority(p,initial['request_id'],invalid,prompt,delegation)
        rid = 'shein-1999999999999999999'
        prompt = dict(prompt, id='2000000000000000000',content=rid+': pendência operacional sem alterar as campanhas nem os anúncios?')
        answer = dict(answer,id='2000000000000000001',reply_id=prompt['id'],content='Sim.')
        flow.check_authority(p,rid,answer,prompt,delegation)
        with self.assertRaises(ValueError): flow.check_authority(p,rid,dict(answer,reply_id=None),prompt,delegation)

    def test_receipt_fences_replay_and_cas_rejects_foreign_and_corrupt_lease(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as work:
            base=Path(work); p=flow.policy(ROOT); sc=p['scope']; f=p['initial_exact_approval']; a=p['authority']
            rid=f['request_id']; acct=sc['account_id']; thread=sc['thread_id']
            def save(path,value):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value));return path
            save(base/flow.POLICY,p)
            engine=base/'data/ares/meta-ads/engine-v3'; root=engine/'state'
            save(engine/'config.json',{'state_root':str(root)})
            d=base/'data/ares/meta-ads/state/shein-campaigns/single-clone'/rid
            req=dict(request_id=rid,account=acct,source_thread_id=thread,source_channel_id=sc['parent_channel_id'],authorized_by=sc['manager_id'])
            states=dict(request=req,engine_result=dict(status='COMPLETE_PAUSED',request_id=rid,campaign_ids=['1']),phase='ACTIVATION_PENDING',media_postprocess_complete=True,qa_proof={'verified':True},media_qa={'1':{}})
            statefile=save(d/'state.json',states); save(d/'manifest-sealed.json',{})
            save(root/'checkpoints'/f'{rid}-{acct}.json',dict(account_id=acct,status='COMPLETE',manual_reconciliation_required=False,campaign_ids=['1'],bundles=[dict(status='COMPLETE',campaign_ids=['1'],adset_ids=['2'],ad_ids=['3'])]))
            save(root/'activation'/f'{rid}-{acct}.json',dict(request_id=rid,phase='ACTIVATION_PENDING',stage='children_status_in_flight',campaign_ids=['1']))
            save(engine/'audit'/f'{rid}.json',dict(status='COMPLETE_PAUSED',request_id=rid))
            _,_,pins,expected=flow.facts(base,rid)
            ad=dict(id='3',adset_id='2',creative_id='4',primary_media=[['video','5']],status='PAUSED',effective_status='DISAPPROVED')
            items=[dict(id='1',status='ACTIVE',adsets=[dict(id='2',status='ACTIVE')],ads=[ad])]
            for altered in ([], [dict(items[0],ads=[dict(ad,adset_id='6')])], [dict(items[0],ads=[dict(ad,effective_status='ACTIVE')])]):
                with self.assertRaises(ValueError): flow.check_objects(altered,expected)
            store=AccountWriterLeaseStore(root); lease=store.claim(acct,rid,status='ACTIVATION_PENDING'); before=manual.sha(store.path(acct))
            def msg(mid,author,content):return dict(id=mid,thread_id=thread,author_id=author,content=content)
            record=dict(schema_version=1,classification=manual.STATUS,request_id=rid,account_id=acct,policy_id=p['policy_id'],pins=pins,campaigns=items,qa_certified=False,reservation_release=False,campaign_writes=0,drive_writes=0,recorded_at='now',approval=msg(f['message_id'],sc['manager_id'],f['content']),prompt=msg(f['prompt_id'],'1508864261504630925','206–215 sem alterar as campanhas nem os anúncios'),delegation=msg(a['message_id'],a['author_id'],a['content']))
            save(manual.path(base,rid),record)
            with self.assertRaises(ValueError): manual.deny_engine_replay(root,rid)
            with self.assertRaises(WriterLeaseConflict): store.retire_manual(acct,rid,expected_sha256='not-current')
            self.assertEqual(manual.sha(store.path(acct)),before)
            after=store.retire_manual(acct,rid,expected_sha256=before)
            self.assertTrue(manual.lease_idle(root,after)); self.assertNotEqual(after['status'],'COMPLETE')
            self.assertFalse(after['qa_certified']); self.assertEqual(after,store.retire_manual(acct,rid,expected_sha256=before))
            candidate='shein-status-2000000000000000001'
            statefile.write_text('{}')
            with self.assertRaises(WriterLeaseConflict): store.claim(acct,candidate)
            save(statefile,states)
            self.assertEqual(store.claim(acct,candidate)['request_id'],candidate)
            with self.assertRaises(ValueError): store.claim(acct,rid)

if __name__ == '__main__': unittest.main()
