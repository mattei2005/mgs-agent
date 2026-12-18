"""Offline manual-intake closure tests; no Google, scheduler or production writes."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import ares_autonomous_intake as intake

class ManualCompletionTests(unittest.TestCase):
 def setUp(self):
  import ares_manual_intake_completion as m
  self.m=m
  self.thread='1565379383017873569'
  self.item={'id':'rawOffline001','name':'original.jpg','raw_sha256':'a'*64,'md5Checksum':'c'*32,'size':'101','mimeType':'image/jpeg','createdTime':'2026-10-29T14:00:00Z','parents':['uploadOffline001'],'final_name':'SHEIN_US_EN_IMG_TEST_NV_001.jpg','asset_id':'asset_offline','clean_sha256':'b'*64,'clean_size':99}
  self.plan={'schema':'mgs.manual.intake.plan.v1','thread_id':self.thread,'operation':'SHEIN_US_EN','manager':'Kelly','source_parent':'uploadOffline001','expected_count':1,'items':[self.item]}
  self.execution={'phase':'complete','items':{'rawOffline001':{'dest_id':'cleanOffline001','destination_verified':True,'inventory_verified':True,'legacy_verified':True}}}
  self.audit={'status':'complete','received_sources':1,'new_ready_assets':1,'pending_scoped':0,'all_metadata_clean':True,'all_reservations_preserved':True,'proofs':[{'source_id':'rawOffline001','dest_id':'cleanOffline001'}]}
  self.source=copy.deepcopy(self.item)
  self.proofs=[{'source_id':'rawOffline001','clean_source_id':'cleanOffline001','raw_sha256':'a'*64,'clean_sha256':'b'*64,'source_parent_verified':True,'clean_verified':True,'inventory_verified':True,'reservation_preserved':True}]
 def batch(self):return self.m.make_manual_batch(self.plan,[self.source],self.execution,self.audit,'1291113428982693940')
 def test_build_exact_stable_manual_batch(self):
  b=self.batch();self.assertEqual(b,self.batch());self.assertEqual(b['scope_type'],'explicit_manual_request');self.assertEqual(b['sources'][0]['source_id'],self.item['id']);self.assertEqual(b['manager_code'],'g005')
 def test_missing_audit_rejected(self):
  self.audit['status']='pending'
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_waiting_archive_not_completed(self):
  self.execution['phase']='treated_waiting_archive'
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_missing_final_audit_source_rejected(self):
  self.audit['proofs']=[]
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_changed_source_hash_rejected(self):
  self.source['raw_sha256']='d'*64
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_source_set_cannot_shrink(self):
  with self.assertRaises(self.m.CompletionError):self.m.make_manual_batch(self.plan,[],self.execution,self.audit,'1291113428982693940')
 def test_duplicate_sources_rejected(self):
  self.plan['items'].append(copy.deepcopy(self.item));self.plan['expected_count']=2
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_unknown_manager_rejected(self):
  self.plan['manager']='Unknown'
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_malformed_requester_rejected(self):
  with self.assertRaises(self.m.CompletionError):self.m.make_manual_batch(self.plan,[self.source],self.execution,self.audit,'bad')
 def test_incomplete_item_state_rejected(self):
  self.execution['items']['rawOffline001']['legacy_verified']=False
  with self.assertRaises(self.m.CompletionError):self.batch()
 def test_commit_records_real_completion_and_all_binary_ids(self):
  state={'claims':{},'completed':{}};batch=self.batch()
  entry=self.m.record_completion(state,batch,self.proofs,'evidence-sha','data/execution/final-audit.json')
  self.assertEqual(entry['status'],'complete');self.assertEqual(state['completed']['rawOffline001'],batch['batch_id']);self.assertEqual(entry['archive_source_ids'],['rawOffline001','cleanOffline001'])
 def test_replay_preserves_original_timestamps(self):
  s={'claims':{},'completed':{}};b=self.batch();first=copy.deepcopy(self.m.record_completion(s,b,self.proofs,'same','audit.json'))
  again=self.m.record_completion(s,b,self.proofs,'same','audit.json');self.assertEqual(first,again);self.assertEqual(len(s['claims']),1)
 def test_replay_changed_evidence_rejected(self):
  s={'claims':{},'completed':{}};b=self.batch();self.m.record_completion(s,b,self.proofs,'one','audit.json')
  with self.assertRaises(self.m.CompletionError):self.m.record_completion(s,b,self.proofs,'two','audit.json')
 def test_conflicting_active_claim_rejected(self):
  s={'claims':{'other':{'owner':'cron','status':'claimed','batch':{'batch_id':'other','sources':[{'source_id':'rawOffline001'}]}}},'completed':{}}
  with self.assertRaises(self.m.CompletionError):self.m.record_completion(s,self.batch(),self.proofs,'same','audit.json')
 def test_second_completed_claim_rejected(self):
  s={'claims':{'other':{'owner':'other','status':'complete','batch':{'batch_id':'other','sources':[{'source_id':'rawOffline001'}]}}},'completed':{}}
  with self.assertRaises(self.m.CompletionError):self.m.record_completion(s,self.batch(),self.proofs,'same','audit.json')
 def test_incomplete_proofs_do_not_mutate_state(self):
  s={'claims':{},'completed':{}};before=copy.deepcopy(s)
  with self.assertRaises((self.m.CompletionError,intake.IntakeError)):self.m.record_completion(s,self.batch(),[],'same','audit.json')
  self.assertEqual(s,before)
 def test_duplicate_or_mismatched_clean_proof_rejected(self):
  s={'claims':{},'completed':{}};self.proofs[0]['clean_source_id']='rawOffline001'
  with self.assertRaises(self.m.CompletionError):self.m.record_completion(s,self.batch(),self.proofs,'same','audit.json')
 def test_failed_proof_flag_does_not_mutate_state(self):
  s={'claims':{},'completed':{}};self.proofs[0]['clean_verified']=False
  with self.assertRaises((self.m.CompletionError,intake.IntakeError)):self.m.record_completion(s,self.batch(),self.proofs,'same','audit.json')
  self.assertEqual(s,{'claims':{},'completed':{}})
 def test_local_manifest_path_cannot_escape_execution_root(self):
  with self.assertRaises(self.m.CompletionError):self.m.resolve_execution('/etc')
 def test_release_does_not_change_cleanup_policy(self):
  s={'claims':{},'completed':{}};b=self.batch()
  with patch.object(intake.bridge,'atomic_json',side_effect=AssertionError('production write forbidden')):
   self.m.record_completion(s,b,self.proofs,'same','audit.json')
  self.assertNotIn('delete_source',s)
class ManualCompletionIntegrationTests(unittest.TestCase):
 def setUp(self):
  fixture=ManualCompletionTests();fixture.setUp()
  self.m=fixture.m;self.thread=fixture.thread;self.item=fixture.item;self.plan=fixture.plan;self.execution=fixture.execution;self.audit=fixture.audit;self.source=fixture.source;self.proofs=fixture.proofs
  import contextlib
  self.tmp=tempfile.TemporaryDirectory(prefix='manual-completion-offline-');self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.execroot=self.root/'data/ares/creative-ops/executions';self.execution_dir=self.execroot/('intake-'+self.thread);self.execution_dir.mkdir(parents=True)
  self.data=self.root/'archive';self.data.mkdir();(self.data/'jobs').mkdir()
  self.inventory=self.root/'data/ares/creative-ops/inventory/assets.jsonl';self.inventory.parent.mkdir(parents=True);self.inventory.write_text('{}\n')
  self.statepath=self.data/'intake-state.json';self.statepath.write_text(json.dumps({'schema':'mgs.intake.state.v1','claims':{},'completed':{}}))
  for name,value in [('plan.json',self.plan),('sources.json',[self.source]),('state.json',self.execution),('final-audit.json',self.audit)]: (self.execution_dir/name).write_text(json.dumps(value))
  (self.data/'archive-index.json').write_text(json.dumps({'mappings':{'rawOffline001':{'jobId':'offlinejob'}},'verified_jobs':{}}));(self.data/'jobs/job-offlinejob.json').write_text('{}')
  self.patches=[patch.object(self.m,'EXECUTIONS',self.execroot),patch.object(self.m.b,'BASE',self.root),patch.object(self.m.b,'DATA',self.data),patch.object(intake,'DATA',self.data),patch.object(intake,'STATE',self.statepath),patch.object(self.m.b,'queue_lock',side_effect=lambda:contextlib.nullcontext()),patch.object(self.m.b,'config_load',return_value={}),patch.object(self.m.b,'Drive'),patch.object(self.m,'verify_delivery',return_value=self.proofs),patch('ares_archive_retirement.candidate_ready',return_value=True)]
  self.patches.append(patch('ares_flat_intake.policy',return_value=None))
  for p in self.patches:p.start();self.addCleanup(p.stop)
 def revision(self):
  thread=int(self.thread); request=str(thread+3); user='1291113428982693940'; target='validTarget0123'
  revision={'number':2,'prior_asset_id':'knownParent','original_drive_id':'originalRaw0123','original_sha256':'a'*64,'v1_clean_drive_id':'originalClean0123'}
  p={**self.plan,'requested_manager_final_parent':target,'native_origin':{'revision':revision,'thread_id':self.thread,'requester_id':user,'source_message_id':str(thread+1),'destination_offer':str(thread+2),'destination_confirmed':request}}
  b=self.m.make_manual_batch(p,[self.source],self.execution,self.audit,user)
  shared={'operation':p['operation'],'format':'VID','source_manager':p['manager'],'requested_by_discord_id':user,'thread_id':self.thread,'manager_media_folder_id':target}
  parent={**shared,'asset_id':'knownParent','source_drive_id':revision['original_drive_id'],'asset_drive_id':revision['v1_clean_drive_id'],'original_checksum':revision['original_sha256']}
  child={**shared,'source':'ARES_GENERATED_REVISION','independent_candidate':False,'request_message_id':request,'revision_of_asset_id':'knownParent','creative_family_id':'knownParent','revision_number':2,'canonical_original_drive_id':parent['source_drive_id'],'canonical_original_sha256':parent['original_checksum']}
  receipt={'status':'verified','destination_parent_id':target,'request':{'message_id':request,'thread_id':self.thread,'requester_id':user}}
  return p,b,request,parent,child,receipt
 def test_revision_binds_only_to_explicit_message_slot(self):
  p,b,request,*_=self.revision(); baseline=b['batch_id']
  with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_REVISION_EXECUTION_BINDING'):
   self.m.bind_execution(self.execution_dir,p,b)
  self.m.bind_execution(self.execroot/('intake-'+request),p,b)
  self.assertEqual(b['request_message_id'],request);self.assertEqual(b['thread_id'],self.thread);self.assertNotEqual(b['batch_id'],baseline)
  with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_REVISION_EXECUTION_BINDING'):
   self.m.bind_execution(self.execroot/('intake-'+request),{**p,'native_origin':{**p['native_origin'],'requester_id':'344196393512075265'}},b)
 def test_revision_requires_same_canonical_original_and_verified_manager_receipt(self):
  p,b,request,parent,child,r=self.revision(); self.m.bind_execution(self.execroot/('intake-'+request),p,b)
  source=b['sources'][0]
  with patch.object(self.m.b,'read_json',return_value=r):
   self.m.verify_revision_inventory(p,b,[parent,child],child,source)
   for update in ({'canonical_original_drive_id':'wrongOriginal0123'},{'independent_candidate':True},{'manager_media_folder_id':'wrongTarget0123'},{'request_message_id':self.thread}):
    with self.subTest(update=update),self.assertRaisesRegex(self.m.CompletionError,'MANUAL_REVISION_INVENTORY_BINDING'):
     self.m.verify_revision_inventory(p,b,[parent,child],{**child,**update},source)
   with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_REVISION_INVENTORY_BINDING'):
    self.m.verify_revision_inventory(p,b,[parent,child],child,{**source,'source_id':parent['source_drive_id']})
  with patch.object(self.m.b,'read_json',return_value={**r,'request':{**r['request'],'message_id':self.thread}}):
   with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_REVISION_INVENTORY_BINDING'):
    self.m.verify_revision_inventory(p,b,[parent,child],child,source)
 def test_revision_completion_keeps_prior_receipt_untouched(self):
  p,b,request,*_=self.revision(); rev=self.execroot/('intake-'+request);rev.mkdir()
  previous=self.execution_dir/'intake-completion.json';previous.write_bytes(b'unrelated immutable receipt')
  for name,value in [('plan.json',p),('sources.json',[self.source]),('state.json',self.execution),('final-audit.json',self.audit)]: (rev/name).write_text(json.dumps(value))
  self.assertEqual(self.m.run(rev,b['requested_by_discord_id'],True)['status'],'complete')
  self.assertEqual(previous.read_bytes(),b'unrelated immutable receipt');self.assertTrue((rev/'intake-completion.json').is_file())
 def test_native_batch_exact_confirmation_and_verified_receipt(self):
  import hashlib
  p,b,request,*_=self.revision(); origin=p['native_origin']; origin.pop('revision'); origin.update(schema='mgs.manual.native.discord.batch.v1',body_sha256=hashlib.sha256(b'pode').hexdigest()); root=self.execroot/('intake-'+request)
  b['sources'].append({**b['sources'][0],'source_id':'rawOffline002','clean_source_id':'cleanOffline002'})
  with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_NATIVE_BATCH_EXECUTION_BINDING'): self.m.bind_execution(self.execution_dir,p,b)
  self.m.bind_execution(root,p,b); self.assertEqual(b['request_message_id'],request)
  row={'request_message_id':request,'source_manager':p['manager']}; receipt={'status':'verified','destination_parent_id':p['requested_manager_final_parent'],'request':{'message_id':request,'thread_id':self.thread,'requester_id':b['requested_by_discord_id']}}
  with patch.object(self.m.b,'read_json',return_value=receipt):self.m.verify_native_batch_inventory(p,b,row,b['sources'][1])
  with patch.object(self.m.b,'read_json',return_value={**receipt,'destination_parent_id':'wrongParent'}),self.assertRaisesRegex(self.m.CompletionError,'MANUAL_NATIVE_BATCH_INVENTORY_BINDING'): self.m.verify_native_batch_inventory(p,b,row,b['sources'][1])
  authorized={'agents':{'ares':{'authorized_user_discord_ids':[b['requested_by_discord_id']]}}}
  ch={'id':self.thread,'guild_id':'1185714635991679006','parent_id':'1549404457157140601'}
  def native(path):
   if '/messages/' not in path:return ch
   mid=path.split('/')[-1]; bot=mid==origin['destination_offer']
   return {'id':mid,'channel_id':self.thread,'author':{'bot':bot,'id':'1508864261504630925' if bot else b['requested_by_discord_id']},'content':p['manager']+' - Exclusivos' if bot else 'pode'}
  with patch.object(self.m.b,'read_json',return_value=authorized),patch('ares_flat_intake.discord_get',side_effect=native):
   self.m.verify_native_batch_origin(p,b)
   with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_NATIVE_BATCH_PROOF_CHANGED'):self.m.verify_native_batch_origin({**p,'native_origin':{**origin,'body_sha256':'a'*64}},b)
   ch['parent_id']='1548149087206121613'
   with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_NATIVE_BATCH_ORIGIN'):self.m.verify_native_batch_origin(p,b)
 def test_active_flat_releases_only_verified_pairs_without_delete_gate(self):
  before=self.statepath.read_bytes(); binding={'phase':'active','same_id_source_preservation':True}; cfg={'delete_source':False,'queue_enabled':True,'prefer_archive_reads':True,'include_historical':False}
  with patch('ares_flat_intake.policy',return_value=binding),patch.object(self.m.b,'config_load',return_value=cfg),patch('ares_archive_retirement.candidate_ready',side_effect=AssertionError('destructive readiness is unrelated')):
   self.assertEqual(self.m.run(self.execution_dir,'1291113428982693940',False)['status'],'verified_dry_run')
   self.assertEqual(self.statepath.read_bytes(),before)
   self.assertEqual(self.m.run(self.execution_dir,'1291113428982693940',True)['status'],'complete')
   self.assertNotIn('delete_source',json.loads(self.statepath.read_text()))
 def test_flat_release_fails_closed_if_binding_or_cfg_is_inconsistent(self):
  before=self.statepath.read_bytes(); valid={'delete_source':False,'queue_enabled':True,'prefer_archive_reads':True,'include_historical':False}
  cases=[({'phase':'active','same_id_source_preservation':True},{**valid,'delete_source':True}),({'phase':'active','same_id_source_preservation':False},valid),({'phase':'prepared','same_id_source_preservation':True},valid),({'phase':'active','same_id_source_preservation':True},{**valid,'queue_enabled':False})]
  for binding,cfg in cases:
   with self.subTest(binding=binding,cfg=cfg),patch('ares_flat_intake.policy',return_value=binding),patch.object(self.m.b,'config_load',return_value=cfg):
    with self.assertRaisesRegex(self.m.CompletionError,'MANUAL_FLAT_PRESERVATION_POLICY_NOT_PINNED'):
     self.m.run(self.execution_dir,'1291113428982693940',True)
    self.assertEqual(self.statepath.read_bytes(),before);self.assertFalse((self.execution_dir/'intake-completion.json').exists())
 def test_active_flat_never_releases_unverified_delivery(self):
  before=self.statepath.read_bytes(); binding={'phase':'active','same_id_source_preservation':True}
  with patch('ares_flat_intake.policy',return_value=binding),patch.object(self.m,'verify_delivery',side_effect=self.m.CompletionError('native integrity failure')):
   with self.assertRaisesRegex(self.m.CompletionError,'native integrity failure'):
    self.m.run(self.execution_dir,'1291113428982693940',True)
  self.assertEqual(self.statepath.read_bytes(),before);self.assertFalse((self.execution_dir/'intake-completion.json').exists())
 def test_dry_run_preserves_all_state_and_creates_no_receipt(self):
  before=self.statepath.read_bytes();out=self.m.run(self.execution_dir,'1291113428982693940',False)
  self.assertEqual(out['status'],'verified_dry_run');self.assertEqual(self.statepath.read_bytes(),before);self.assertFalse((self.execution_dir/'intake-completion.json').exists())
 def test_apply_and_replay_preserve_receipt_bytes_and_completion(self):
  self.m.run(self.execution_dir,'1291113428982693940',True);receipt=self.execution_dir/'intake-completion.json';before=receipt.read_bytes();state=self.statepath.read_bytes()
  with patch.object(self.m,'verify_delivery',side_effect=AssertionError('no reprocessing on replay')):
   out=self.m.run(self.execution_dir,'1291113428982693940',True)
  self.assertEqual(out['status'],'already_complete');self.assertEqual(receipt.read_bytes(),before);self.assertEqual(self.statepath.read_bytes(),state)
 def test_native_verification_failure_never_releases_sources(self):
  before=self.statepath.read_bytes()
  with patch.object(self.m,'verify_delivery',side_effect=self.m.CompletionError('native integrity failure')):
   with self.assertRaises(self.m.CompletionError):self.m.run(self.execution_dir,'1291113428982693940',True)
  self.assertEqual(self.statepath.read_bytes(),before);self.assertFalse((self.execution_dir/'intake-completion.json').exists())
if __name__=='__main__':unittest.main()
