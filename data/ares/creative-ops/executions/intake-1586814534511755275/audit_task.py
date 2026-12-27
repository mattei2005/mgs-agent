#!/usr/bin/env python3
"""Independent, read-only native/archive checks for the exact frozen request."""
import json, os, concurrent.futures as cf
from intake_task import b, OP, binding, O, P, sha, cv, rows
import ares_archive_storage as st, ares_archive_locations as loc, ares_autonomous_intake as ai, mgs_flat_source_compat as compat
from mgs_flat_layout import permissions
import mgs_private_stock_transport as transport
import ares_manager_delivery as md, ares_manager_storage_standard as std

def run():
 c=binding(); rid=c['request_id']; plan=b.read_json(O/'plan.json'); items={x['id']:x for x in plan['items']}; assert plan['request_id']==rid and set(items)=={x['id'] for x in c['sources']}
 state=b.read_json(ai.STATE); claims=sorted((x for x in state['claims'].values() if x['batch'].get('flat_request_id')==rid and x['status']=='complete' and x['batch']['batch_id'] in c.get('completed_batches',{})),key=lambda x:x['claimed_at']); pairs=[(s['source_id'],x) for x in claims for s in x['batch']['sources']]; eligible=dict(pairs); assert len(eligible)==len(pairs) and set(eligible)<=items.keys(); inv=rows(); index=b.read_json(b.DATA/'archive-index.json'); mappings=index['mappings'];cfg=b.config_load(); d=b.Drive(False); ready=loc.stock_folder_for_path(d,[OP,'VID','01_READY']);legacy=loc.stock_folder_for_path(d,[OP,'VID','99_LEGACY']); destination=std.destination(OP,'VID','Nicolas','exclusive'); assert destination==plan['destination_id']
 def audit(sid):
  x=items[sid]; d_=st.drive(d.token); claim=eligible[sid]; bid=claim['batch']['batch_id']; assert state['completed'][sid]==bid
  found=[r for r in inv if r.get('source_drive_id')==sid or sid in (r.get('duplicate_source_drive_ids') or [])];assert len(found)==1; r=found[0]; assert r['source_drive_id']==sid and r['operation']==OP and r['canonical_filename']==x['final_name'] and r['original_filename']==x['name'] and r['metadata_clean'] is True; ai.verify_reservation(r,claim['inventory_before'],claim['batch']); assert r['asset_id'] not in claim['inventory_before'] and r['source_manager']=='Nicolas' and r['ares_eligible'] is False and r['reservation_status']=='RESERVADO_PELO_GESTOR' and not r['used_by']
  receipt=[k for k in c['completed_batches'][bid]['deliveries'] if k['asset_id']==r['asset_id']];assert len(receipt)==1 and receipt[0]['status']=='delivered' and receipt[0]['destination']==destination and receipt[0]['same_ids'] is True; cleanlogical=r['asset_drive_id']; manager=b.read_json(md.RECEIPTS/('delivery-'+cleanlogical+'.json')); assert manager['request']=={'requester_id':c['requested_by_discord_id'],'thread_id':c['request_channel_id'],'message_id':c['request_message_id']} and manager['status']=='verified' and manager['destination_parent_id']==destination; checked_manager=md.verify_delivered(d_,{'role':'clean','sourceId':cleanlogical},mappings[cleanlogical]); assert checked_manager['parents']==[destination] and checked_manager['stock_file_id']==receipt[0]['stock_file_id']
  m=mappings[sid];job=b.read_json(b.DATA/'jobs'/('job-'+m['jobId']+'.json'));a,=[z for z in job['assets'] if z['sourceId']==sid]; native=d_.meta(sid);assert native['id']==sid and not native['trashed'] and native['name']==x['name']; h={'size':x['size'],'sha256':x['raw_sha256'],'md5':x['md5Checksum']};assert d_.hashes(sid)==h and d_.meta(sid)==native
  if not compat.verify(d_,native,a,job):
   bound=claim.get('staging_folders',{}).get('buckets',{}).get('VID',{}).get('99_LEGACY'); assert native['driveId']==b.SOURCE_DRIVE and (native['parents']==[bound] if bound else d_.relative_parent(native['parents'][0],b.SOURCE_ROOT)==[OP,'VID','99_LEGACY']) and not any(y.get('type') in ('anyone','domain') for y in permissions(d_,sid))
   return {'source_id':sid,'status':'raw_preserved_staging_pending_maintenance','permanent_verified':False}
  records={}
  for role,logical,checksum,parent,name in [('raw',sid,x['raw_sha256'],legacy,x['name']),('clean',r['asset_drive_id'],x['clean_sha256'],destination,x['final_name'])]:
   m=mappings[logical];assert m['verified'] is True and m['stockTransferredToArchive'] is True;ack=transport.check_ack(d_,cfg,m,index)
   cat=st.resolve_media(logical,token=d.token); assert cat['logical_source_id']==logical and cat['name']==name and cat['parents']==[parent] and cat['storage_backend']=='gmail_archive' and cat['sha256Checksum']==checksum and not cat['provider_metadata']['trashed'] and not cat['stock_metadata']['trashed']
   receipt_id=m['stockTransferReceiptId']; rm=d_.meta(receipt_id); raw_receipt=d_.raw(receipt_id);b.require_publisher(rm,b.ACCOUNT); assert b.control_object_scope(rm,cfg['receipts_folder_id']) and rm['properties']['mgsArchiveType']=='stock_transfer_receipt' and rm['properties']['mgsArchiveKey']=='stock-transfer:'+logical and sha(raw_receipt)==rm['sha256Checksum'] and len(raw_receipt)==int(rm['size'])
   doc=json.loads(raw_receipt); expected={'schema':'mgs.archive.stock.transfer.receipt.v1','source_id':logical,'stock_shortcut_id':cat['stock_file_id'],'archive_id':cat['provider_id'],'stock_parent_id':ready if role=='clean' else parent,'media_ack_id':ack,'sha256':checksum,'same_id':True,'copied':False,'deleted':False};assert all(doc.get(k)==v for k,v in expected.items())
   data=d_.raw(cat['provider_id']);assert sha(data)==checksum and str(len(data))==cat['size'] and st.meta(d_,cat['provider_id'])==cat['provider_metadata'] and st.meta(d_,cat['stock_file_id'])==cat['stock_metadata']
   if role=='clean':
    f=P/(sid+f'-audit-{os.getpid()}.mp4');f.write_bytes(data);assert cv(f)
   records[role]={'logical_id':logical,'provider_id':cat['provider_id'],'stock_id':cat['stock_file_id'],'parent':parent,'sha256':checksum,'native_ack_and_receipt_verified':True}
  return {'source_id':sid,'batch_id':bid,'native_original_verified':True,'native_original_parent':native['parents'][0],'permanent_verified':True,'metadata_clean_verified':True,'reservation_preserved':True,'original_filename':x['name'],'canonical_filename':x['final_name'],'content_notes':x['content_notes'],'provenance_reviewed':x['provenance_reviewed'],'raw_media':records['raw'],'clean_media':records['clean']}
 with cf.ThreadPoolExecutor(max_workers=4) as pool: result=list(pool.map(audit,eligible))
 checked=[r for r in result if r['permanent_verified'] is True]; staged=[r['source_id'] for r in result if r['permanent_verified'] is False];ids={r['source_id'] for r in checked}; pending=set(items)-ids
 assert len(checked)==len(ids) and all(r['metadata_clean_verified'] is True for r in checked) and not (ids&pending) and ids|pending==set(items)
 status='complete' if not pending and c['status']=='complete' else 'partial';doc={'request_id':rid,'status':status,'received':len(items),'verified':len(checked),'unique':len({r['clean_media']['stock_id'] for r in checked}),'pending':len(pending),'staging_pending':staged,'pending_ids':sorted(pending),'locations':{'VID':{'stock_ready':ready,'stock_legacy':legacy,'exclusive':destination}},'proofs':checked,'at':b.now_iso()};name='final-audit.json' if status=='complete' else f'partial-audit-{len(ids)}-{os.getpid()}.json'
 target=O/name; assert not target.exists();b.atomic_json(target,doc)
 print(json.dumps({'status':status,'received':len(items),'verified':len(checked),'pending':len(pending),'staging_pending':len(staged),'audit':str(target),'destination_link':'https://drive.google.com/drive/folders/'+destination},ensure_ascii=False))

if __name__=='__main__':run()