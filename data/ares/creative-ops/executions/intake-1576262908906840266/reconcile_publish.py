#!/usr/bin/env python3
"""Request-local recovery of proven native queue writes, never new publication."""
import sys,json,time,hashlib,importlib.util
from pathlib import Path
sys.path.insert(0,'/root/mgs-agent/scripts')
import ares_archive_bridge as b
import ares_archive_automation as auto
import ares_intake_archive_pipeline as pipe
P=Path(__file__).parent;RID='0989bc1893d15c9e639d92e704475f36'
spec=importlib.util.spec_from_file_location('task',P/'intake_task.py');task=importlib.util.module_from_spec(spec);spec.loader.exec_module(task)
bid=sys.argv[1];task.assert_no_other_executor()
entry=b.read_json(b.DATA/'intake-state.json')['claims'][bid];assert entry['batch']['flat_request_id']==RID
rows=pipe.scoped_rows(entry);d=b.Drive(False);cfg=b.config_load();polls=[]
for i in range(3):
 snap=[]
 for r in rows:
  for key,checksum in [('source_drive_id',r['original_checksum']),('asset_drive_id',r['clean_checksum'])]:
   m=d.meta(r[key]);h=d.hashes(r[key]);after=d.meta(r[key]);assert m==after and h['sha256']==checksum and h['md5']==m['md5Checksum'] and h['size']==m['size']
   assert m['driveId']==b.SOURCE_DRIVE and not m['trashed'] and not any(x['type'] in ['anyone','domain'] for x in m.get('permissions',[]))
   snap.append({k:m.get(k) for k in ['id','parents','version','size','md5Checksum']})
 polls.append({'at':b.now_iso(),'metadata':snap});b.atomic_json(P/f'recovery-stability-{bid}.json',polls)
 if i:assert polls[i]['metadata']==polls[i-1]['metadata'],'PAIR_NOT_STABLE'
 if i<2:time.sleep(12)
with b.queue_lock():
 state=b.read_json(b.DATA/'automation-state.json');before=b.canonical(state);proofs=[]
 for r in rows:
  jobs=[]
  for p in (b.DATA/'jobs').glob('job-*.json'):
   j=b.read_json(p)
   if j.get('lineageId')==r['asset_id']:jobs.append(j)
  assert len(jobs)<=1,'AMBIGUOUS_EXISTING_JOBS'
  if not jobs:continue
  job=jobs[0];assert {a['sourceId'] for a in job['assets']}=={r['source_drive_id'],r['asset_drive_id']}
  native=d.one(cfg['requests_folder_id'],'request:'+job['jobId']);assert native is not None
  meta=d.meta(native['id']);b.require_publisher(meta,b.CANONICAL_SA,'RECOVERY_REQUEST_AUTHOR')
  remote=json.loads(d.raw(native['id']));assert b.canonical(remote)==b.canonical(job)
  for a in job['assets']:
   m=d.meta(a['sourceId']);h=d.hashes(a['sourceId']);assert m['parents']==[a['sourceParentId']] and m['name']==a['name'] and h=={k:a[k] for k in ['size','md5','sha256']}
  value={'fingerprint':auto.lineage_fingerprint(r),'job_id':job['jobId'],'request_file_id':native['id']}
  old=state['enqueued'].get(r['asset_id']);assert old is None or old==value
  if old is None:state['enqueued'][r['asset_id']]=value
  proofs.append({'asset_id':r['asset_id'],'job_id':job['jobId'],'native_request_id':native['id'],'native_bytes_equal':True,'metadata_and_full_stream_verified':True,'local_record_added':old is None})
 backup=P/f'automation-before-reconcile-{bid}.json'
 if not backup.exists():b.atomic_json(backup,json.loads(before))
 b.atomic_json(b.DATA/'automation-state.json',state)
 assert b.read_json(b.DATA/'automation-state.json')==state
 b.atomic_json(P/f'reconcile-publish-{bid}.json',{'request_id':RID,'batch_id':bid,'at':b.now_iso(),'before_sha256':hashlib.sha256(before).hexdigest(),'proofs':proofs,'new_remote_writes':0})
 print(json.dumps({'status':'native_effects_reconciled','records':len(proofs),'added':sum(x['local_record_added'] for x in proofs),'new_remote_writes':0}))
