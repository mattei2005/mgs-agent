#!/usr/bin/env python3
"""Scoped adapter for the immutable SHEIN US EN intake of 70 native JPEG/PNG sources."""
import os,sys,json,re,fcntl,time,pathlib,hashlib,subprocess
sys.path.insert(0,'/root/mgs-agent/scripts')
import ares_archive_bridge as b, ares_archive_locations as loc, ares_flat_intake as flat, ares_autonomous_intake as ai
from mgs_flat_layout import identities,permissions
O=pathlib.Path(__file__).resolve().parent
THREAD='1582130946629574799'; OP='SHEIN_US_EN'; CH='1516887105543077949'; HUMAN='1291113428982693940'; COUNT=70
P=pathlib.Path('/root/.hermes/profiles/ares/cache/scratch')/('intake-'+THREAD)
INV=b.BASE/'data/ares/creative-ops/inventory/assets.jsonl'; SAN=b.BASE/'scripts/clean-creative-metadata.sh'
def load(p,default=None):return b.read_json(p,default)
def save(p,x):b.atomic_json(p,x)
def sha(data):return hashlib.sha256(data).hexdigest()
def rows():return [json.loads(x) for x in INV.read_text().splitlines() if x.strip()]
def cv(p):
 r=subprocess.run([str(SAN),'verify',str(p),'--json'],capture_output=True,timeout=100);assert r.returncode==0 and json.loads(r.stdout)['clean'] is True
 return True
def binding():
 r=load(O/'request.json'); assert r and re.fullmatch('[0-9a-f]{32}',r['request_id']);rid=r['request_id']; c=load(flat.REQUESTS)['requests'][rid];f=load(O/'frozen-discovery.json');
 assert c['request_id']==rid and c['operation']==OP and c['manager_name']=='Kelly' and c['destination_mode']=='common' and c['request_message_id']==THREAD and c['request_channel_id']==CH and c['requested_by_discord_id']==HUMAN
 assert {x['id'] for x in c['sources']}=={x['id'] for x in f['sources']} and len(c['sources'])==COUNT
 return c
def plan():
 c=binding(); a=load(O/'prepared.json')['items']; q=load(O/'reviews.json'); expected={x['id'] for x in c['sources']}
 assert len(a)==COUNT and set(q)=={x['id'] for x in a}==expected
 v=rows(); occupied={r['canonical_filename'] for r in v if r.get('canonical_filename')}; h={r[k] for r in v for k in ('clean_checksum','original_checksum') if r.get(k)}
 d=b.Drive(False); ready=loc.stock_folder_for_path(d,[OP,'IMG','01_READY']); occupied.update(x['name'] for x in d.listing(ready))
 assert loc.active() and len({x['clean_sha256'] for x in a})==COUNT
 for src in c['sources']:
  x=next(y for y in a if y['id']==src['id']); assert all(x[k]==src[k] for k in ('name','size','md5Checksum','mimeType','version')) and x['raw_sha256']==src['sha256Checksum']
 for x in a:
  s=q[x['id']];assert s['qa'] is True and s['language']=='EN' and s['person'] in (('PV','NV') if x['height']>x['width'] else ('PH','NH')) and re.fullmatch('[A-Z0-9]+(?:_[A-Z0-9]+)*',s['angle']) and x['metadata_clean'] is True
  assert not ({x['raw_sha256'],x['clean_sha256']}&h),'RECONCILE_DUPLICATE'
  assert x['raw_sha256']==sha(pathlib.Path(x['raw_path']).read_bytes()) and x['clean_sha256']==sha(pathlib.Path(x['clean_path']).read_bytes())
  x.update(s);group=f"{OP}_IMG_{s['angle']}_{s['person']}";variants=[int(m[1]) for n in occupied if (m:=re.fullmatch(re.escape(group)+r'_(\d{3})\.(?:jpg|jpeg|png)',n,re.I))];new=max(variants,default=0)+1;assert new<=999
  x['variant']=f'{new:03}';x['final_name']=f"{group}_{x['variant']}{pathlib.Path(x['name']).suffix}";x['asset_id']='asset_'+sha(f"{THREAD}:{x['id']}".encode())[:20];occupied.add(x['final_name'])
 p={'request_id':c['request_id'],'thread_id':THREAD,'operation':OP,'destination_mode':'common','expected_count':COUNT,'stock_ready':ready,'dry_run_remote_writes':0,'items':a}; target=O/'plan.json'
 if target.exists():assert load(target)==p
 else:save(target,p)
 print('PLAN',p['request_id'],len(a),flush=True)
def lane():
 cfg=load(ai.CONFIG); assert cfg['enabled'] is True and cfg['live_treatment_enabled'] is True and cfg['archive_pipeline_enabled'] is True
 j=load(pathlib.Path('/root/.hermes/profiles/ares/cron/jobs.json')); j=next(x for x in (j if isinstance(j,list) else j['jobs']) if x['id']==cfg['owner_job_id']); assert not j.get('fire_claim'),'CANONICAL_SCHEDULER_ACTIVE'
 lock=b.DATA/'.intake-state.lock'
 if lock.exists():
  st=lock.stat(); key=f'{os.major(st.st_dev):02x}:{os.minor(st.st_dev):02x}:{st.st_ino}'
  assert not any(key in line.split() for line in pathlib.Path('/proc/locks').read_text().splitlines()),'CANONICAL_LOCK_BUSY'
 return cfg['owner_job_id']
def working_batch(rid):
 state=load(ai.STATE); claims=state['claims']; reg=load(flat.REQUESTS)['requests'][rid]
 current=[x for x in claims.values() if x['status']!='complete' or (x['batch'].get('flat_request_id')==rid and x['batch']['batch_id'] not in reg.get('completed_batches',{}))]
 assert len(current)<=1,'ACTIVE_INTAKE_LANE_CONFLICT'
 if current:
  e=current[0]; assert e['batch'].get('flat_request_id')==rid,'FOREIGN_REQUEST_ACTIVE'
  return e['batch']['batch_id'],e['status']
 return None,None

def canonical(action,bid=None):
 owner=lane(); args=[sys.executable,str(b.BASE/'scripts/ares_autonomous_intake.py'),action]
 if bid:args+=['--batch-id',bid,'--owner',owner]
 r=subprocess.run(args,text=True,capture_output=True,timeout=1000)
 try: result=json.loads(r.stdout)
 except ValueError:raise RuntimeError(f'{action}: unavailable structured result ({r.returncode})')
 path=O/(f'{action}-{bid or "latest"}.json'); save(path,result)
 print(action,result.get('status'),result.get('batch_id',bid),result.get('reason',''),flush=True)
 assert not r.returncode,result.get('reason');return result
def folder(d,parent,name,acl):
 rows_=[x for x in d.listing(parent) if x['name']==name];assert len(rows_)<=1,'AMBIGUOUS_STAGE_PATH'
 if rows_:fid=rows_[0]['id']
 else:
  p=d.meta(parent);assert p['driveId']==b.SOURCE_DRIVE and p['capabilities']['canAddChildren'] is True and not p['trashed'];fid=d.api('POST','files',{'supportsAllDrives':'true','fields':'id'},{'name':name,'mimeType':b.FOLDER,'parents':[parent]})['id']
 m=d.meta(fid);assert m['id']==fid and m['name']==name and m['driveId']==b.SOURCE_DRIVE and m['parents']==[parent] and m['mimeType']==b.FOLDER and not m['trashed'];assert identities(permissions(d,fid))==acl
 return fid
def treatment(bid):
 assert re.fullmatch('[0-9a-f]{32}',bid); c=binding();plan=load(O/'plan.json');assert plan['request_id']==c['request_id'] and {x['id'] for x in plan['items']}=={r['id'] for r in c['sources']}
 batch=load(b.DATA/'intake-batches'/f'batch-{bid}.json');flat.validate_batch_identity(batch);assert batch['flat_request_id']==plan['request_id'] and batch['manager_name']=='Kelly' and batch['destination_mode']=='common' and batch['operation']==OP and 1<=len(batch['sources'])<=4
 sel={x['id']:x for x in plan['items']}; a=[]
 for src in batch['sources']:
  x=sel[src['source_id']];assert src['sha256']==x['raw_sha256']==sha(pathlib.Path(x['raw_path']).read_bytes()) and src['name']==x['name'] and sha(pathlib.Path(x['clean_path']).read_bytes())==x['clean_sha256'];cv(x['clean_path']);a.append(x)
 frozen={**{k:v for k,v in plan.items() if k!='items'},'batch_id':bid,'items':a}; p=b.DATA/'intake-batches'/f'batch-{bid}.plan.json'
 if p.exists():assert load(p)==frozen
 else:save(p,frozen)
 os.environ['ARES_INTAKE_BATCH_ID']=bid
 with (b.DATA/f'intake-operation-{OP}.lock').open('a+') as o,(O/'writer.lock').open('a+') as w:
  fcntl.flock(o,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(w,fcntl.LOCK_EX|fcntl.LOCK_NB)
  save(O/f'phase-{bid}.json',{'request_id':c['request_id'],'batch_id':bid,'phase':'treatment','pid':os.getpid(),'at':b.now_iso()})
  entry=load(ai.STATE)['claims'].get(bid)
  if entry is None:entry=canonical('claim',bid)
  if entry['status'] in ('complete','treated_waiting_archive'):return
  assert entry['status']=='claimed' and entry['owner']==lane()
  d=b.Drive(True); assert d.api('GET','drives/'+b.SOURCE_DRIVE,{'fields':'id,name'})=={'id':b.SOURCE_DRIVE,'name':'MGS-AGENTS'}
  acl=identities(permissions(d,flat.UPLOAD));assert acl==identities(permissions(d,b.SOURCE_ROOT))
  if entry.get('staging_isolation'):
   stage=entry.get('staging_folders') or canonical('stage',bid);assert stage['batch_id']==bid and stage['request_id']==c['request_id']; stage=stage['buckets']['IMG']; ready,legacy=stage['01_READY'],stage['99_LEGACY'];assert all(identities(permissions(d,i))==acl and d.meta(i)['driveId']==b.SOURCE_DRIVE for i in (ready,legacy))
  else:
   op=folder(d,b.SOURCE_ROOT,OP,acl);vid=folder(d,op,'IMG',acl);ready=folder(d,vid,'01_READY',acl);legacy=folder(d,vid,'99_LEGACY',acl)
  pairs=[]
  for x in a:
   sid=x['id']; proofpath=O/f"treated-{x['index']:02}.json";proof=load(proofpath,{})
   matches=[r for r in rows() if r.get('source_drive_id')==sid]
   if matches:
    assert len(matches)==1 and matches[0]['canonical_filename']==x['final_name'] and matches[0]['clean_checksum']==x['clean_sha256'];pairs.extend([sid,matches[0]['asset_drive_id']]);continue
   lane(); proj={'supportsAllDrives':'true','fields':'id,name,parents,driveId,size,md5Checksum,sha256Checksum,trashed,capabilities(canDownload,canEdit,canMoveItemWithinDrive)'};m=d.api('GET','files/'+sid,proj)
   assert m['id']==sid and m['name']==x['name'] and m['driveId']==b.SOURCE_DRIVE and not m['trashed'] and m['size']==x['size'] and m['md5Checksum']==x['md5Checksum'] and m['sha256Checksum']==x['raw_sha256'] and m['parents'] in ([flat.UPLOAD],[legacy]) and all(m['capabilities'].values())
   assert acl==identities(permissions(d,sid)); key='intake-'+c['request_id']+'-'+sid
   cleanid=proof.get('clean_id')
   if not cleanid:
    coll=[i for i in d.listing(ready) if i['name']==x['final_name']];assert not coll or (len(coll)==1 and coll[0].get('properties',{}).get('mgsArchiveKey')==key),'NAME_OCCUPIED'
    data=pathlib.Path(x['clean_path']).read_bytes();assert sha(data)==x['clean_sha256'];lane();cleanid=d.upload_once(ready,x['final_name'],data,x['mimeType'],key,'creative-clean'); proof.update(source_id=sid,clean_id=cleanid,uploaded_at=b.now_iso());save(proofpath,proof)
   cm=d.meta(cleanid); assert cm['id']==cleanid and cm['name']==x['final_name'] and cm['parents']==[ready] and cm['driveId']==b.SOURCE_DRIVE and not cm['trashed'] and cm['md5Checksum']==x['clean_md5'] and cm['sha256Checksum']==x['clean_sha256'] and acl==identities(permissions(d,cleanid))
   data=d.raw(cleanid);assert sha(data)==x['clean_sha256'] and len(data)==x['clean_size']; rp=P/(sid+'-readback'+pathlib.Path(x['name']).suffix);rp.write_bytes(data);cv(rp)
   proof.update(clean_verified=True,clean_sha256=x['clean_sha256']); save(proofpath,proof)
   if m['parents']==[flat.UPLOAD]:
    lane(); assert d.api('GET','files/'+sid,proj)==m; d.api('PATCH','files/'+sid,{'supportsAllDrives':'true','addParents':legacy,'removeParents':flat.UPLOAD,'fields':'id,parents'}, {})
   rm=d.meta(sid);assert rm['id']==sid and rm['parents']==[legacy] and rm['name']==x['name'] and rm['sha256Checksum']==x['raw_sha256'] and rm['size']==x['size'] and not rm['trashed'] and acl==identities(permissions(d,sid))
   row={'asset_id':x['asset_id'],'source_drive_id':sid,'asset_drive_id':cleanid,'original_filename':x['name'],'source_filename':x['name'],'canonical_filename':x['final_name'],'operation':OP,'vertical':'SHEIN','country':'US','language':'EN','format':'IMG','angle':x['angle'],'p_orient':x['person'],'variant':x['variant'],'width':x['width'],'height':x['height'],'original_checksum':x['raw_sha256'],'clean_checksum':x['clean_sha256'],'metadata_clean':True,'first_seen_at':b.now_iso(),'created_at':b.now_iso(),'source_manager':'Kelly','source_manager_code':batch['manager_code'],'reservation_status':'RESERVADO_PELO_GESTOR','ares_eligible':False,'used_by':[],'campaign_owner':None,'status':'01_READY','asset_path':f"MGS-AGENTS/CRIATIVOS/{OP}/IMG/01_READY/{x['final_name']}",'source_path':f"MGS-AGENTS/CRIATIVOS/{OP}/IMG/99_LEGACY/{x['name']}",'thread_id':THREAD,'request_message_id':THREAD,'request_channel_id':CH,'requested_by_discord_id':HUMAN,'requested_by':'pedido humano de '+HUMAN,'notes':x.get('content_notes',''),'visible_claim':x['claim'],'visual_qa':{'passed':True,'content_notes':x.get('content_notes',''),'person_evidence':x['person_evidence'],'provenance_reviewed':True},'webViewLink':'https://drive.google.com/file/d/'+cleanid+'/view'}
   with INV.with_suffix('.jsonl.lock').open('a+') as l:
    fcntl.flock(l,fcntl.LOCK_EX); old=rows(); assert not any(r.get('source_drive_id')==sid or r.get('asset_drive_id')==cleanid or r.get('canonical_filename')==x['final_name'] or x['clean_sha256'] in (r.get('clean_checksum'),r.get('original_checksum')) for r in old)
    with INV.open('a') as f:f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n');f.flush();os.fsync(f.fileno())
   assert [r for r in rows() if r.get('source_drive_id')==sid]==[row];proof.update(raw_parent_verified=True,inventory_verified=True,treated_at=b.now_iso());save(proofpath,proof);pairs.extend([sid,cleanid]);print('treated',x['index'],flush=True)
  p=O/f'stability-{bid}.json'; state=load(p,{'polls':[],'consecutive':0});deadline=time.monotonic()+180
  while time.monotonic()<deadline:
   snap=[{k:m.get(k) for k in ('id','parents','version','size','md5Checksum')} for m in map(d.meta,pairs)]
   state['consecutive']=state['consecutive']+1 if state['polls'] and state['polls'][-1]['metadata']==snap else 1; state['polls'].append({'at':b.now_iso(),'metadata':snap});save(p,state)
   if state['consecutive']>=3:break
   time.sleep(12)
  assert state['consecutive']>=3,'PAIR_STABILITY_PENDING'
 print('TREATMENT_VERIFIED',bid,len(a),flush=True)
def run(first_batch=None):
 c=binding(); rid=c['request_id']; p=load(O/'plan.json'); assert p['request_id']==rid and p['thread_id']==THREAD
 with (O/'coordinator.lock').open('a+') as lk:
  fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
  save(O/'run.json',{'pid':os.getpid(),'request_id':rid,'phase':'canonical-cron' if os.environ.get('HERMES_CRON_SESSION')=='1' else 'canonical-foreground','at':b.now_iso()})
  for _ in range(COUNT+4):
   lane(); c=binding(); bid,status=working_batch(rid)
   if first_batch:
    assert re.fullmatch('[a-f0-9]{32}',first_batch) and bid in (None,first_batch)
    known=load(b.DATA/'intake-batches'/f'batch-{first_batch}.json'); flat.validate_batch_identity(known); assert known['flat_request_id']==rid
    bid=first_batch; first_batch=None
   if not bid:
    r=canonical('monitor'); flag=r.get('status')
    if flag=='uploading': continue
    if flag=='idle':
     assert c['status']=='complete','MONITOR_IDLE_BEFORE_REQUEST_COMPLETE'
     print('REQUEST_COMPLETE_AFTER_MAINTENANCE',rid,flush=True);return
    assert flag in ('pending','resume','archive_ready') and r.get('manifest'),'CANONICAL_MANIFEST_REQUIRED'
    bid=r['batch_id']; m=load(pathlib.Path(r['manifest'])); assert m['flat_request_id']==rid,'FOREIGN_REQUEST_MANIFEST'
    status='treated_waiting_archive' if flag=='archive_ready' or r.get('mechanical_only') else None
   save(O/'run.json',{'pid':os.getpid(),'request_id':rid,'batch_id':bid,'status_before':status,'at':b.now_iso()})
   if status not in ('treated_waiting_archive','complete'):
    treatment(bid)
   r=canonical('complete',bid)
   if r.get('status')!='complete':
    print('CHECKPOINT',bid,r.get('status'),r.get('reason'),flush=True);return
  raise RuntimeError('SCOPED_CONTINUATION_LIMIT')

if __name__=='__main__':
 action=sys.argv[1]
 if action=='run':run()
 elif action=='plan':plan()
 elif action=='monitor':canonical('monitor')
 elif action=='treat':treatment(sys.argv[2])
 elif action=='complete':
  bid=sys.argv[2];c=binding();e=load(ai.STATE)['claims'][bid];assert e['batch']['flat_request_id']==c['request_id']; assert e['status'] in ('complete','treated_waiting_archive') or load(O/f'stability-{bid}.json',{}).get('consecutive',0)>=3
  canonical('complete',bid)
 else:raise SystemExit('unknown action')