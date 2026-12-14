#!/usr/bin/env python3
"""Independent permanent readback for this exact flat request; only remote reads."""
import sys,json,pathlib,concurrent.futures,os
from intake_task import b,OP,binding,O,P,sha,cv,rows
import ares_archive_storage as st, ares_archive_locations as loc, ares_autonomous_intake as ai, mgs_flat_source_compat as compat
c=binding(); rid=c['request_id'];plan=b.read_json(O/'plan.json'); items={x['id']:x for x in plan['items']}; assert plan['request_id']==rid and set(items)=={x['id'] for x in c['sources']}
state=b.read_json(ai.STATE); claims=sorted((x for x in state['claims'].values() if x['batch'].get('flat_request_id')==rid and x['status']=='complete'),key=lambda c:c['claimed_at']); eligible={s['source_id']:x for x in claims for s in x['batch']['sources']}; assert set(eligible)<=items.keys(); inv=rows(); mappings=b.read_json(b.DATA/'archive-index.json')['mappings'];d=b.Drive(False); ready=loc.stock_folder_for_path(d,[OP,'IMG','01_READY']);legacy=loc.stock_folder_for_path(d,[OP,'IMG','99_LEGACY'])
from mgs_flat_layout import permissions,identities
from mgs_private_stock_transport import check_ack
cfg=b.config_load(); archive_index=b.read_json(b.DATA/'archive-index.json')

def audit(sid):
 x=items[sid]; d_=st.drive(d.token); claim=eligible[sid];found=[r for r in inv if r.get('source_drive_id')==sid or sid in (r.get('duplicate_source_drive_ids') or [])];assert len(found)==1; r=found[0]; assert r['operation']==OP and r['canonical_filename']==x['final_name'] and r['original_filename']==x['name'] and r['metadata_clean'] is True and ai.verify_reservation(r,claim['inventory_before'],claim['batch']);assert r['source_manager']=='Kelly' and r['ares_eligible'] is False and r['reservation_status']=='RESERVADO_PELO_GESTOR' and not r['used_by']
 m=mappings[sid];job=b.read_json(b.DATA/'jobs'/('job-'+m['jobId']+'.json'));a,=[z for z in job['assets'] if z['sourceId']==sid]; native=d_.meta(sid);assert native['id']==sid and not native['trashed'] and native['name']==x['name']; h={'size':x['size'],'sha256':x['raw_sha256'],'md5':x['md5Checksum']};assert d_.hashes(sid)==h and d_.meta(sid)==native
 preserved=compat.verify(d_,native,a,job)
 if not preserved:
  expected=claim.get('staging_folders',{}).get('buckets',{}).get('IMG',{}).get('99_LEGACY')
  assert native['driveId']==b.SOURCE_DRIVE and len(native['parents'])==1 and (native['parents']==[expected] if expected else d_.relative_parent(native['parents'][0],b.SOURCE_ROOT)==[OP,'IMG','99_LEGACY']) and not any(y.get('type') in ('anyone','domain') for y in permissions(d_,sid))
 records={}
 for role,logical,checksum,parent,name in [('raw',sid,x['raw_sha256'],legacy,x['name']),('clean',r['asset_drive_id'],x['clean_sha256'],ready,x['final_name'])]:
  m=mappings[logical];assert m['verified'] is True and m['stockTransferredToArchive'] is True
  check_ack(d_,cfg,m,archive_index)
  cat=st.resolve_media(logical,token=d.token); assert cat['name']==name and cat['parents']==[parent] and cat['storage_backend']=='gmail_archive' and cat['sha256Checksum']==checksum and not cat['provider_metadata']['trashed'] and not cat['stock_metadata']['trashed']
  data=d_.raw(cat['provider_id']);assert sha(data)==checksum and str(len(data))==cat['size'] and st.meta(d_,cat['provider_id'])==cat['provider_metadata'] and st.meta(d_,cat['stock_file_id'])==cat['stock_metadata']
  if role=='clean':
   f=P/(sid+f'-audit-{os.getpid()}'+pathlib.Path(x['name']).suffix);f.write_bytes(data);assert cv(f)
  records[role]={'logical_id':logical,'provider_id':cat['provider_id'],'stock_id':cat['stock_file_id'],'parent':parent,'sha256':checksum,'native_ack_verified':True}
 return {'source_id':sid,'native_original_verified':preserved,'permanent_verified':preserved,'status':'verified' if preserved else 'raw_preserved_staging_pending_maintenance','metadata_clean_verified':True,'reservation_preserved':True,'original_filename':x['name'],'canonical_filename':x['final_name'],'content_notes':x['content_notes'],'raw_media':records['raw'],'clean_media':records['clean']}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: result=list(pool.map(audit,eligible))
checked=[r for r in result if r['permanent_verified']]; staged=[r['source_id'] for r in result if not r['permanent_verified']];ids={r['source_id'] for r in checked}; pending=set(items)-ids
assert len(checked)==len(ids) and all(r['metadata_clean_verified'] is True for r in checked) and not (ids&pending) and ids|pending==set(items)
status='complete' if not pending and c['status']=='complete' else 'partial';doc={'request_id':rid,'status':status,'received':len(items),'verified':len(checked),'pending':len(pending),'staging_pending':staged,'pending_ids':sorted(pending),'locations':{'IMG':{'stock_ready':ready,'stock_legacy':legacy}},'proofs':checked,'stock_verified_while_pending':[r for r in result if not r['permanent_verified']],'at':b.now_iso()};name='final-audit.json' if status=='complete' else f'partial-audit-{len(ids)}-{os.getpid()}.json'
target=O/name; assert not target.exists();b.atomic_json(target,doc)
print(json.dumps({'status':status,'received':len(items),'verified':len(checked),'pending':len(pending),'staging_pending':len(staged),'audit':str(target),'ready_link':'https://drive.google.com/drive/folders/'+ready},ensure_ascii=False))