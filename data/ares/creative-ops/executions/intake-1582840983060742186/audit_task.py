#!/usr/bin/env python3
"""Independent read-only proof for exact native originals plus logical RAW/clean stock."""
import json,os,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import intake_task as t
from intake_task import b,load,save,OP,O,P,sha,ai,flat,loc,storage
import mgs_flat_source_compat as compat, mgs_flat_consolidation as cons
from mgs_flat_layout import permissions
from mgs_private_stock_transport import check_ack

def run():
 expected={x['id']:x for x in load(O/'frozen-discovery.json')['sources']}; assert len(expected)==183
 all_plans={x['request_id']:x for p in (O/'new-plan.json',O/'reuploads-plan.json') if p.exists() and (x:=load(p))}
 reg=load(flat.REQUESTS)['requests']; state=load(ai.STATE); ix=load(b.DATA/'archive-index.json'); cfg=b.config_load(); inv=t.rows();
 for r,plan in all_plans.items():t.context(reg[r],[x['id'] for x in plan['items']])
 work={}
 for e in sorted(state['claims'].values(),key=lambda n:n['claimed_at']):
  r=e['batch'].get('flat_request_id')
  if r in all_plans and e['status']=='complete' and e['batch']['batch_id'] in reg[r].get('completed_batches',{}):
   lookup={x['id']:x for x in all_plans[r]['items']}
   for item in e['batch']['sources']:
    i=item['source_id'];assert i in expected and i not in work and i in state['completed'];work[i]=(e,lookup[i])
 d=b.Drive(False); dest={k:{status:loc.stock_folder_for_path(d,[OP,k,status]) for status in ('01_READY','99_LEGACY')} for k in ('IMG','VID')};policy=load(cons.BINDING,{})
 def audit(q):
  i,(e,x)=q; bd=e['batch']; r,=t.matches(inv,i); assert r['operation']==OP and r['canonical_filename']==x['final_name'] and r['metadata_clean'] is True and ai.verify_reservation(r,e['inventory_before'],bd)
  k=r['format']; native=d.meta(i); h={'size':x['size'],'sha256':x['sha256Checksum'],'md5':x['md5Checksum']};assert native['id']==i and native['name']==x['name'] and native['trashed'] is False and d.hashes(i)==h and d.meta(i)==native
  assert not any(y.get('type') in ('anyone','domain') for y in permissions(d,i))
  primary=r['source_drive_id']; rawmap=ix['mappings'][primary]; job=load(b.DATA/'jobs'/f"job-{rawmap['jobId']}.json"); a,=[j for j in job['assets'] if j['sourceId']==primary]
  if primary==i:
   assert r['original_filename']==x['name'] and r['original_checksum']==h['sha256']; permanent=compat.verify(d,native,a,job)
  else:
   link,=[z for z in r['duplicate_sources'] if z['source_drive_id']==i];assert link['original_filename']==x['name'] and link['canonical_filename']==r['canonical_filename'] and link['original_checksum']==h['sha256']==r['original_checksum'] and link['clean_checksum']==r['clean_checksum']
   permanent=compat.retained(i)
   if permanent:
    snap,receipt=compat.evidence(d,i);before=snap['objects'][i]['metadata'];assert before['name']==x['name'] and before['sha256Checksum']==h['sha256'] and before['md5Checksum']==h['md5'] and before['size']==h['size'] and snap['full_hashes'][i]==h
    if native['parents']!=receipt['objects'][i]['metadata_after']['parents']:
     binding,=[g for g in policy.get('proofs',[]) if i in g['source_ids']]; out=cons.read_proof(d,binding)['records'][i]; assert cons.sha(snap)==out['snapshot_sha256'] and out['hashes']==h and out['full_streams_verified'] is True
     cons.metadata_equal(out['metadata_after'],native,out['destination_parent']); chain=native['parents'][0]
     for n in out['chain']:
      assert chain==n['id'];cur=d.meta(chain);cons.owned(cur);assert all(cur[u]==n[u] for u in ('id','name','parents'));chain=cur['parents'][0]
     assert chain==cons.ROOT and [n['name'] for n in out['chain']][::-1]==[OP,k,'99_LEGACY']
    else:
     a2=receipt['objects'][i]['metadata_after']; assert native['parents']==a2['parents'] and not native.get('driveId') and any(y.get('emailAddress')==b.ACCOUNT for y in native.get('owners',[])) and d.relative_parent(native['parents'][0],snap['processing_destination_id'])==[OP,k,'99_LEGACY']
  if not permanent:
   expected_stage=e.get('staging_folders',{}).get('buckets',{}).get(k,{}).get('99_LEGACY');assert native['driveId']==b.SOURCE_DRIVE and len(native['parents'])==1 and (native['parents']==[expected_stage] if expected_stage else d.relative_parent(native['parents'][0],b.SOURCE_ROOT)==[OP,k,'99_LEGACY'])
  media={}
  for role,logical,hsh,name in [('raw',primary,r['original_checksum'],r['original_filename']),('clean',r['asset_drive_id'],r['clean_checksum'],r['canonical_filename'])]:
   binding=ix['mappings'][logical];assert binding['verified'] is True and binding['stockTransferredToArchive'] is True and binding.get('stockTransferReceiptId'); check_ack(d,cfg,binding,ix)
   rec=storage.resolve_media(logical,token=d.token);assert rec and rec['logical_source_id']==logical and rec['name']==name and rec['sha256Checksum']==hsh
   path=[OP,k,'99_LEGACY'] if role=='raw' else r['asset_path'].split('/')[2:-1]; assert path[:2]==[OP,k] and len(path)==3
   target=dest[k].get(path[2]) or loc.stock_folder_for_path(d,path); assert rec['parents']==[target]
   data=d.raw(rec['provider_id']);assert sha(data)==hsh and str(len(data))==rec['size'] and storage.meta(d,rec['provider_id'])==rec['provider_metadata'] and storage.meta(d,rec['stock_file_id'])==rec['stock_metadata']
   if role=='clean':
    fp=P/(i+f'-audit-{os.getpid()}'+Path(name).suffix); fp.write_bytes(data);t.checked_clean(fp)
   media[role]={'logical_id':logical,'provider_id':rec['provider_id'],'stock_id':rec['stock_file_id'],'parent':target,'sha256':hsh,'ack_verified':True,'transfer_receipt_id':binding['stockTransferReceiptId']}
  return {'source_id':i,'original_filename':x['name'],'canonical_filename':r['canonical_filename'],'kind':k,'request_id':bd['flat_request_id'],'batch_id':bd['batch_id'],'duplicate':primary!=i,'permanent_verified':permanent,'status':'verified' if permanent else 'raw_preserved_staging_pending_maintenance','metadata_clean_verified':True,'reservation_preserved':True,'content_notes':x['qa'].get('content_notes',''),'clean_media':media['clean'],'raw_media':media['raw']}
 with ThreadPoolExecutor(max_workers=4) as pool:
  out=list(pool.map(audit,work.items()))
 proven=[x for x in out if x['permanent_verified']]; ids={x['source_id'] for x in proven}; staged=[x for x in out if not x['permanent_verified']]; left=set(expected)-ids;assert len(proven)==len(ids) and ids.isdisjoint(left) and ids|left==set(expected)
 st='complete' if not left and len(all_plans)==2 and all(reg[r]['status']=='complete' for r in all_plans) else 'partial'
 doc={'status':st,'at':b.now_iso(),'received':len(expected),'verified':len(ids),'pending':len(left),'pending_ids':sorted(left),'locations':dest,'proofs':proven,'stock_verified_while_pending':staged}
 f=O/('final-audit.json' if st=='complete' else f'partial-audit-{len(ids)}-{os.getpid()}.json');assert not f.exists();save(f,doc)
 print(json.dumps({k:doc[k] for k in ('status','locations','received','verified','pending')},ensure_ascii=False), 'stock_waiting_raw',len(staged),flush=True)

if __name__=='__main__':run()
