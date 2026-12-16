#!/usr/bin/env python3
"""Single-writer adapter for exact Kelly SHEIN US EN request; uses canonical gates/executor."""
import sys, json, os, fcntl, subprocess, re, hashlib, time, collections
from pathlib import Path
sys.path.insert(0,'/root/mgs-agent/scripts')
import ares_archive_bridge as b, ares_archive_locations as loc, ares_archive_storage as storage, ares_flat_intake as flat, ares_autonomous_intake as ai
from mgs_flat_layout import identities,permissions
T='1582840983060742186'; CH='1516887105543077949'; HUMAN='1291113428982693940'; OP='SHEIN_US_EN'
P=Path('/root/.hermes/profiles/ares/cache/scratch')/('kelly-'+T); O=b.BASE/'data/ares/creative-ops/executions'/('intake-'+T)
INV=b.BASE/'data/ares/creative-ops/inventory/assets.jsonl'; SAN=b.BASE/'scripts/clean-creative-metadata.sh'
load=b.read_json; save=b.atomic_json

def sha(x):return hashlib.sha256(x).hexdigest()
def rows():return [json.loads(x) for x in INV.read_text().splitlines() if x.strip()]
def matches(v,sid):return [r for r in v if r.get('source_drive_id')==sid or sid in (r.get('duplicate_source_drive_ids') or [])]
def checked_clean(p):
 r=subprocess.run([str(SAN),'verify',str(p),'--json'],capture_output=True,text=True,timeout=120);assert r.returncode==0 and json.loads(r.stdout)['clean'] is True,'SANITIZER_VERIFY'

def lane():
 c=load(ai.CONFIG); assert all(c[k] is True for k in ('enabled','live_treatment_enabled','archive_pipeline_enabled'))
 j=next(x for x in load(Path('/root/.hermes/profiles/ares/cron/jobs.json'))['jobs'] if x['id']==c['owner_job_id']); assert not j.get('fire_claim'),'CANONICAL_SCHEDULER_ACTIVE'
 lk=b.DATA/'.intake-state.lock'
 if lk.is_file():
  st=lk.stat(); z=f'{os.major(st.st_dev):02x}:{os.minor(st.st_dev):02x}:{st.st_ino}'
  assert not any(z in l.split() for l in Path('/proc/locks').read_text().splitlines()),'CANONICAL_LOCK_BUSY'
 return c['owner_job_id']

def shell(script,*args):
 r=subprocess.run([sys.executable,str(b.BASE/'scripts'/script),*args],capture_output=True,text=True,timeout=570)
 assert r.stdout.strip(),f'{script}: no structured result ({r.returncode})'
 return r.returncode,json.loads(r.stdout)

def canonical(action,bid=None):
 owner=lane(); rc,result=shell('ares_autonomous_intake.py',action,*(['--batch-id',bid,'--owner',owner] if bid else [])); save(O/(f'{action}-{bid or "latest"}.json'),result)
 print(action,result.get('status'),result.get('batch_id',bid),result.get('reason',''),flush=True);assert rc==0,result.get('reason');return result

def index(group):
 f=load(P/'frozen-discovery.json'); assert f['thread_id']==T and len(f['sources'])==183
 prep=load(P/'prepared-preflight.json')['items']; assert {x['id'] for x in prep}=={x['id'] for x in f['sources']}
 p={x['id']:x for x in prep}
 return [{**r,**p[r['id']]} for r in f['sources'] if bool(r['duplicate'])==(group=='reuploads')]

def context(c, ids):
 assert all(c[k]==v for k,v in {'operation':OP,'manager_name':'Kelly','destination_mode':'common','request_message_id':T,'request_channel_id':CH,'requested_by_discord_id':HUMAN}.items())
 assert {n['id'] for n in c['sources']}==set(ids) and len(ids)==len(c['sources'])

def resolve_duplicate(d,x,old):
 row=[r for r in old if r['asset_id']==x['duplicate']['asset_id']];assert len(row)==1;row=row[0]
 assert row['operation']==OP and row['metadata_clean'] is True and row['original_checksum']==x['sha256Checksum'] and all(row[k]==x['duplicate'][k] for k in ('source_drive_id','asset_drive_id','canonical_filename','clean_checksum','format'))
 m=storage.resolve_media(row['asset_drive_id'],token=d.token);assert m and m['logical_source_id']==row['asset_drive_id'] and m['name']==row['canonical_filename'] and m['sha256Checksum']==row['clean_checksum'] and m['capabilities']['canDownload'] is True
 data=d.raw(m['provider_id']);assert sha(data)==row['clean_checksum'] and len(data)==int(m['size']) and hashlib.md5(data).hexdigest()==m['md5Checksum']; p=P/('existing-clean-'+str(x['index'])+Path(row['canonical_filename']).suffix);p.write_bytes(data);checked_clean(p)
 return row,m

def register(group,apply):
 O.mkdir(exist_ok=True); assert group in ('new','reuploads'); src=index(group); assert 1<=len(src)<=100
 review=load(P/(f'qa-{group}.json'),{})
 assert set(review)=={x['id'] for x in src} and all(x.get('qa') is True and x.get('provenance_reviewed') is True for x in review.values()),'VISUAL_QA_MISSING'
 old=rows(); hashes={v for r in old for v in (r.get('original_checksum'),r.get('clean_checksum')) if v}
 assert group=='reuploads' or (len({x['clean_sha256'] for x in src})==len(src) and not {x['clean_sha256'] for x in src}&hashes),'CLEAN_CONVERGENCE'
 args=['register','--operation',OP,'--manager','Kelly','--destination','common','--requester-id',HUMAN,'--channel-id',CH,'--message-id',T]
 for x in src:args+=['--source-id',x['id']]
 ident={'operation':OP,'manager_code':next(k for k,v in flat.layout.MANAGERS.items() if v=='Kelly'),'manager_name':'Kelly','destination_mode':'common','requested_by_discord_id':HUMAN,'request_message_id':T,'request_channel_id':CH,'source_ids':sorted(x['id'] for x in src)}
 expect_rid=flat.digest(ident)[:32]; prior=O/f'{group}-dry-plan.json'; result=load(prior,{})
 if not result:
  lane();rc,result=shell('ares_flat_intake.py',*args);assert rc==0;save(prior,result)
 assert result['request_id']==expect_rid and result['status'] in ('verified_plan','registered') and result['sources']==len(src);print('registration_plan',group,result,flush=True)
 if not apply:return
 c=load(flat.REQUESTS)['requests'].get(expect_rid)
 if c is None:
  lane();rc,result=shell('ares_flat_intake.py',*args,'--apply');assert rc==0 and result['status']=='registered' and result['request_id']==expect_rid
 rid=expect_rid;c=load(flat.REQUESTS)['requests'][rid]; context(c,[x['id'] for x in src]);
 save(O/f'{group}-request.json',{'request_id':rid,'sources':len(src),'status':c['status']})
 d=b.Drive(False); ready={k:loc.stock_folder_for_path(d,[OP,k,'01_READY']) for k in ('IMG','VID')};occupied={r['canonical_filename'] for r in old if r.get('canonical_filename')};occupied.update(y['name'] for fid in ready.values() for y in d.listing(fid));
 native={n['id']:n for n in c['sources']}
 for x in src:
  assert all(x[k]==native[x['id']][k] for k in ('name','size','mimeType','parents','sha256Checksum','md5Checksum','version'))
  x['qa']=review[x['id']]; x['kind']='VID' if x['mimeType'].startswith('video/') else 'IMG'
  if x['duplicate']:
   x['asset_id']=x['duplicate']['asset_id'];x['final_name']=x['duplicate']['canonical_filename'];continue
  q=x['qa']; assert q['language']=='EN' and q['person'] in (('PV','NV') if x['height']>x['width'] else ('PH','NH')) and re.fullmatch('[A-Z0-9]+(?:_[A-Z0-9]+)*',q['angle'])
  pref=f"{OP}_{x['kind']}_{q['angle']}_{q['person']}"; nv=max((int(m[1]) for n in occupied if (m:=re.fullmatch(re.escape(pref)+r'_(\d{3})\.[^.]+',n,re.I))),default=0)+1;assert nv<=999
  x['variant']=f'{nv:03}'; x['final_name']=f"{pref}_{x['variant']}{Path(x['name']).suffix.lower()}"; occupied.add(x['final_name']);x['asset_id']='asset_'+sha(f"{T}:{x['id']}".encode())[:20]
 plan={'thread_id':T,'request_id':rid,'group':group,'operation':OP,'items':src,'stock_ready':ready,'expected_count':len(src)}
 target=O/f'{group}-plan.json'; assert not target.exists() or load(target)==plan;save(target,plan); print('registered',group,rid,len(src),flush=True)

def folder(d,parent,name,acl):
 v=[r for r in d.listing(parent) if r['name']==name];assert len(v)<=1,'AMBIGUOUS_STAGE_PATH'
 if v:fid=v[0]['id']
 else:
  p=d.meta(parent);assert p['driveId']==b.SOURCE_DRIVE and p['capabilities']['canAddChildren'] is True and p['trashed'] is False
  lane();fid=d.api('POST','files',{'supportsAllDrives':'true','fields':'id'},{'name':name,'mimeType':b.FOLDER,'parents':[parent]})['id']
 p=d.meta(fid);assert p['name']==name and p['driveId']==b.SOURCE_DRIVE and p['parents']==[parent] and p['mimeType']==b.FOLDER and p['trashed'] is False and identities(permissions(d,fid))==acl
 return fid

def inventory(sid,x,entry,computed=None):
 with INV.with_suffix('.jsonl.lock').open('a+') as l:
  fcntl.flock(l,fcntl.LOCK_EX);old=rows();existing=matches(old,sid)
  if existing:
   assert len(existing)==1 and existing[0]['asset_id']==x['asset_id'] and existing[0]['canonical_filename']==x['final_name'];return
  if x['duplicate']:
   hit=[r for r in old if r['asset_id']==x['asset_id']];assert len(hit)==1;r=hit[0];before=ai.protected_fingerprint(r)
   ai.verify_reservation(r,entry['inventory_before'],entry['batch']);assert r['original_checksum']==x['sha256Checksum']
   r.setdefault('duplicate_source_drive_ids',[]).append(sid); r.setdefault('duplicate_sources',[]).append({'source_drive_id':sid,'original_filename':x['name'],'canonical_filename':x['final_name'],'original_checksum':x['sha256Checksum'],'clean_checksum':r['clean_checksum'],'request_id':entry['batch']['flat_request_id'],'request_message_id':T,'at':b.now_iso()})
   assert before==ai.protected_fingerprint(r)
  else:
   r=computed; assert r is not None; assert not any(e['asset_id']==r['asset_id'] or e.get('canonical_filename')==x['final_name'] or e.get('asset_drive_id')==r['asset_drive_id'] or x['clean_sha256'] in (e.get('original_checksum'),e.get('clean_checksum')) for e in old);old.append(r)
  t=INV.with_name(f'.{INV.name}.{T}.{os.getpid()}'); assert not t.exists()
  with t.open('x') as out:
   os.fchmod(out.fileno(),INV.stat().st_mode & 0o777);out.writelines(json.dumps(z,ensure_ascii=False,separators=(',',':'))+'\n' for z in old);out.flush();os.fsync(out.fileno())
  os.replace(t,INV); assert len(matches(rows(),sid))==1

def treatment(plan,bid):
 rid=plan['request_id'];batch=load(b.DATA/'intake-batches'/f'batch-{bid}.json');assert flat.validate_batch_identity(batch) and batch['flat_request_id']==rid
 by={x['id']:x for x in plan['items']}; chosen=[by[s['source_id']] for s in batch['sources']];assert 1<=len(chosen)<=4
 for s,x in zip(batch['sources'],chosen):
  raw=Path(x['raw_path']).read_bytes();assert sha(raw)==s['sha256']==x['sha256Checksum'] and s['name']==x['name'] and hashlib.md5(raw).hexdigest()==s['md5']
  if not x['duplicate']: assert sha(Path(x['clean_path']).read_bytes())==x['clean_sha256'];checked_clean(x['clean_path'])
 fp=b.DATA/'intake-batches'/f'batch-{bid}.plan.json'; frozen={**plan,'batch_id':bid,'items':chosen};assert not fp.exists() or load(fp)==frozen
 if not fp.exists():save(fp,frozen)
 os.environ['ARES_INTAKE_BATCH_ID']=bid
 with (b.DATA/f'intake-operation-{OP}.lock').open('a+') as lk:
  fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB); lane(); save(O/f'phase-{bid}.json',{'batch_id':bid,'request_id':rid,'pid':os.getpid(),'phase':'treatment','at':b.now_iso()})
  e=load(ai.STATE)['claims'].get(bid)
  if e is None:canonical('claim',bid); e=load(ai.STATE)['claims'][bid]
  if e['status'] in ('complete','treated_waiting_archive'):return
  assert e['status']=='claimed' and e['owner']==lane()
  d=b.Drive(True);assert d.api('GET','drives/'+b.SOURCE_DRIVE,{'fields':'id,name'})=={'id':b.SOURCE_DRIVE,'name':'MGS-AGENTS'}
  acl=identities(permissions(d,flat.UPLOAD));assert acl==identities(permissions(d,b.SOURCE_ROOT))
  if e.get('staging_isolation'):
   stage=e.get('staging_folders') or canonical('stage',bid);assert stage['batch_id']==bid and stage['request_id']==rid; buckets=stage['buckets']
  else:
   root=folder(d,b.SOURCE_ROOT,OP,acl); fs={k:folder(d,root,k,acl) for k in {x['kind'] for x in chosen}}
   buckets={k:{q:folder(d,v,q,acl) for q in ('01_READY','99_LEGACY')} for k,v in fs.items()}
  pairs=[]
  for x in chosen:
   sid=x['id'];k=x['kind'];ready,legacy=(buckets[k][a] for a in ('01_READY','99_LEGACY'))
   for parent in (ready,legacy): assert d.meta(parent)['driveId']==b.SOURCE_DRIVE and identities(permissions(d,parent))==acl
   proj={'supportsAllDrives':'true','fields':'id,name,parents,driveId,size,md5Checksum,sha256Checksum,version,trashed,capabilities(canDownload,canEdit,canMoveItemWithinDrive)'}
   m=d.api('GET','files/'+sid,proj); assert all(m[z]==x[z] for z in ('id','name','driveId','size','md5Checksum','sha256Checksum')) and m['trashed'] is False and m['parents'] in ([flat.UPLOAD],[legacy]) and all(m['capabilities'].values()) and identities(permissions(d,sid))==acl
   p=O/f"treated-{x['index']:03d}.json"; q=load(p,{}); existing=matches(rows(),sid)
   if existing:
    assert len(existing)==1 and existing[0]['asset_id']==x['asset_id'] and m['parents']==[legacy];pairs.append(sid)
    if not x['duplicate']:pairs.append(existing[0]['asset_drive_id'])
    continue
   if x['duplicate']:
    old,arch=resolve_duplicate(d,x,rows());ai.verify_reservation(old,e['inventory_before'],batch); cid=old['asset_drive_id'];q.update(duplicate=True,provider_id=arch['provider_id'],stock_id=arch['stock_file_id']); record=None
   else:
    key=f'intake-{rid}-{sid}';cid=q.get('clean_id'); candidates=[z for z in d.listing(ready) if z['name']==x['final_name']];assert len(candidates)<=1 and (not candidates or candidates[0].get('properties',{}).get('mgsArchiveKey')==key),'NAME_OR_ID_COLLISION'
    if not cid:
     data=Path(x['clean_path']).read_bytes();assert sha(data)==x['clean_sha256'];lane();cid=d.upload_once(ready,x['final_name'],data,x['mimeType'],key,'creative-clean');q.update(clean_id=cid,uploaded_at=b.now_iso());save(p,q)
    cm=d.meta(cid); assert cm['name']==x['final_name'] and cm['parents']==[ready] and cm['driveId']==b.SOURCE_DRIVE and cm['trashed'] is False and cm['sha256Checksum']==x['clean_sha256'] and cm['md5Checksum']==x['clean_md5'] and identities(permissions(d,cid))==acl
    data=d.raw(cid); assert sha(data)==x['clean_sha256'] and len(data)==x['clean_size']; dest=P/('readback-'+str(x['index'])+Path(x['name']).suffix.lower());dest.write_bytes(data);checked_clean(dest)
    v=x['qa']; record={'asset_id':x['asset_id'],'source_drive_id':sid,'asset_drive_id':cid,'original_filename':x['name'],'source_filename':x['name'],'canonical_filename':x['final_name'],'operation':OP,'vertical':'SHEIN','country':'US','language':'EN','format':k,'angle':v['angle'],'p_orient':v['person'],'variant':x['variant'],'width':x['width'],'height':x['height'],'original_checksum':x['sha256Checksum'],'clean_checksum':x['clean_sha256'],'metadata_clean':True,'first_seen_at':b.now_iso(),'created_at':b.now_iso(),'source_manager':'Kelly','source_manager_code':batch['manager_code'],'reservation_status':'RESERVADO_PELO_GESTOR','ares_eligible':False,'used_by':[],'campaign_owner':None,'status':'01_READY','asset_path':f"MGS-AGENTS/CRIATIVOS/{OP}/{k}/01_READY/{x['final_name']}",'source_path':f"MGS-AGENTS/CRIATIVOS/{OP}/{k}/99_LEGACY/{x['name']}",'thread_id':T,'request_message_id':T,'request_channel_id':CH,'requested_by_discord_id':HUMAN,'requested_by':'pedido humano de '+HUMAN,'notes':v.get('content_notes',''),'visible_claim':v['claim'],'visual_qa':{**v,'passed':True},'webViewLink':'https://drive.google.com/file/d/'+cid+'/view'}
    pairs.append(cid)
   q.update(source_id=sid,clean_id=cid,clean_verified=True);save(p,q)
   if m['parents']==[flat.UPLOAD]:
    lane(); assert d.api('GET','files/'+sid,proj)==m,'RAW_VERSION_CHANGED'
    d.api('PATCH','files/'+sid,{'supportsAllDrives':'true','addParents':legacy,'removeParents':flat.UPLOAD,'fields':'id,parents'}, {})
   rm=d.api('GET','files/'+sid,proj);assert rm['parents']==[legacy] and rm['trashed'] is False and all(rm[z]==x[z] for z in ('id','name','driveId','size','md5Checksum','sha256Checksum'))
   assert identities(permissions(d,sid))==acl;inventory(sid,x,e,record);pairs.append(sid)
   q.update(raw_parent_verified=True,inventory_verified=True,treated_at=b.now_iso());save(p,q);print('treated',x['index'],flush=True)
  sp=O/f'stability-{bid}.json'; state=load(sp,{'polls':[],'consecutive':0}); end=time.monotonic()+165; pairs=sorted(set(pairs))
  while time.monotonic()<end:
   now=[{k:m.get(k) for k in ('id','parents','version','size','md5Checksum')} for m in map(d.meta,pairs)]
   state['consecutive']=state['consecutive']+1 if state['polls'] and state['polls'][-1]['values']==now else 1;state['polls'].append({'at':b.now_iso(),'values':now});save(sp,state)
   if state['consecutive']>=3:break
   time.sleep(12)
  assert state['consecutive']>=3,'PAIR_STABILITY_PENDING'

def run(cap):
 plans={p['request_id']:p for f in O.glob('*-plan.json') if (p:=load(f)).get('thread_id')==T}; assert plans
 with (O/'coordinator.lock').open('a+') as lk:
  fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB); tick=None
  for _ in range(cap+1):
   lane()
   if tick is None: tick=canonical('monitor')
   status=tick['status']
   if status=='idle': print('monitor idle',flush=True);return
   if status=='uploading':tick=None;continue
   assert status in ('pending','resume','archive_ready') and tick.get('manifest')
   bid=tick['batch_id'];batch=load(Path(tick['manifest']));assert flat.validate_batch_identity(batch) and bid==batch['batch_id']
   rid=batch['flat_request_id']; assert rid in plans,'FOREIGN_REQUEST_MANIFEST';plan=plans[rid]; c=load(flat.REQUESTS)['requests'][rid];context(c,[x['id'] for x in plan['items']]);
   save(O/'run.json',{'pid':os.getpid(),'request_id':rid,'batch_id':bid,'phase':status,'at':b.now_iso()})
   if _==cap:return
   if status!='archive_ready' and not tick.get('mechanical_only'):treatment(plan,bid)
   r=canonical('complete',bid)
   if r['status']!='complete':return
   tick=None

if __name__=='__main__':
 op=sys.argv[1]
 if op=='register':register(sys.argv[2],'--apply' in sys.argv)
 elif op=='run':run(int(sys.argv[2]))
 else:raise SystemExit('unsupported action')