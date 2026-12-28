"""SHEIN explicit campaign groups and manager-folder media preparation.

Separate maintenance/pre-stage layer; campaign writes remain solely Engine v3.
No Google identity fallback, Drive move, public URL or credential persistence.
"""
from __future__ import annotations
import concurrent.futures
import copy
import fcntl
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def validate_groups(request):
    groups=request.get('campaign_groups')
    valid_mode = request.get('mode') == 'clone_prestaged' or (request.get('mode') == 'from_zero_prestaged' and bool(request.get('source_account')))
    if not valid_mode or not isinstance(groups,list) or len(groups)!=int(request.get('quantity',1)) or not groups:
        raise ValueError('explicit groups require clone_prestaged and exact quantity')
    files=[]
    for g in groups:
        required = {'files','product_label','primary_text'}
        if not isinstance(g,dict) or not required <= set(g) or set(g) - (required | {'headline','description','cta'}):
            raise ValueError('group requires files, product_label, primary_text and permits optional headline/description/CTA only')
        if 'headline' in g and (not isinstance(g['headline'],str) or not g['headline'].strip()):
            raise ValueError('optional group headline must be a nonempty literal string')
        if 'description' in g and (not isinstance(g['description'],str) or (g['description'] and not g['description'].strip())):
            raise ValueError('optional group description must be literal text or exactly empty')
        if 'cta' in g and g['cta'] != 'LEARN_MORE':
            raise ValueError('unsupported explicit group CTA; use exact LEARN_MORE')
        if ('cta' in g or g.get('description') == '') and (request.get('mode') != 'clone_prestaged' or request.get('source_account')):
            raise ValueError('CTA override and blank description require a same-account new-media clone')
        if not isinstance(g['files'],list) or not 1<=len(g['files'])<=5:
            raise ValueError('group requires one through five media files')
        if not all(isinstance(g[k],str) and g[k].strip() for k in ['product_label','primary_text']):
            raise ValueError('literal product and Primary text required for each group')
        for f in g['files']:
            media_kind(f)
        files.extend(g['files'])
    if len(files)!=len(set(files)):
        raise ValueError('one asset lineage cannot be duplicated across campaign groups')
    return files


def media_kind(filename):
    if isinstance(filename, str):
        match = re.fullmatch(r'SHEIN_US_(EN|ES)_(VID|IMG)_[A-Z0-9_]+_(PV|NV|PH|NH)_([0-9]{3})\.(mp4|png|jpg|jpeg)', filename)
        if match and match[4] != '000' and ((match[2] == 'VID' and match[5] == 'mp4') or (match[2] == 'IMG' and match[5] in {'png','jpg','jpeg'})):
            return 'image' if match[2] == 'IMG' else 'video'
    raise ValueError('exact canonical SHEIN IMG PNG/JPG or VID MP4 filename required')


def manager_folder(request, profile, base, ops, drive_token):
    import ares_archive_locations as locations
    policy=json.loads((base/'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json').read_text()).get('grouped_manager_media_policy') or {}
    if policy.get('enabled') is not True or policy.get('approved_by')!='344196393512075265':
        raise ValueError('approved grouped manager media policy unavailable')
    fid=request.get('manager_media_folder_id')
    folder=ops.drive_file_readback(drive_token,fid)
    import ares_manager_storage_standard as manager_standard
    registered=manager_standard.find_slot(fid)
    if registered:
        slot,state=registered
        # Explicit grouped selection of this exact registered folder authorizes
        # request-scoped reuse after live channel authority (_prepare_locked).
        # source_account is a real reference, not a generic reuse permission.
        # Keep group, native ancestry, language and manager partition guards.
        expected_formats={('IMG' if media_kind(f)=='image' else 'VID') for f in validate_groups(request)}
        manager_standard.validate_folder(manager_standard.storage.drive(drive_token),fid,operation='SHEIN_US_'+profile['language'],manager=profile['manager_code'])
        for fmt in expected_formats:
            sibling=manager_standard.destination(slot['operation'],fmt,slot['manager_code'],state)
            manager_standard.validate_folder(manager_standard.storage.drive(drive_token),sibling,operation=slot['operation'],fmt=fmt,manager=profile['manager_code'],state=state)
        return folder
    names={str(x.get('manager_name')).casefold() for x in json.loads((base/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json').read_text())['accounts'] if x.get('manager_code')==profile['manager_code']}
    if request.get('source_account'):
        names |= {name + ' - usados' for name in names}
    if folder.get('trashed') or not locations.stock_scope_for_token(drive_token,folder) or folder.get('name','').casefold() not in names or len(folder.get('parents') or [])!=1:
        raise ValueError('manager folder identity, partition or Shared Drive mismatch')
    parent=ops.drive_file_readback(drive_token,folder['parents'][0])
    if request.get('source_account') and folder['name'].casefold().endswith(' - usados'):
        drive = json.loads((base/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-v3.json').read_text()).get('drive') or {}
        vid = (drive.get('folders') or {}).get('VID') or {}
        if (parent.get('id') != vid.get('folder_id') or parent.get('name') != 'VID'
                or parent.get('parents') != [drive.get('pool_id')] or parent.get('trashed')
                or not locations.stock_scope_for_token(drive_token,parent)):
            raise ValueError('manager USED folder must belong to canonical operation VID')
        pool = ops.drive_file_readback(drive_token, drive['pool_id'])
        if (pool.get('name') != 'SHEIN_US_' + profile['language'] or pool.get('trashed')
                or not locations.stock_scope_for_token(drive_token,pool) or len(pool.get('parents') or []) != 1):
            raise ValueError('manager USED pool language/Shared Drive mismatch')
        parent = ops.drive_file_readback(drive_token, pool['parents'][0])
    if parent.get('name')!='CRIATIVOS' or (parent.get('id')!=locations.stock_root() if locations.active() else parent.get('driveId')!='0AEwt4Ye690ocUk9PVA') or parent.get('trashed'):
        raise ValueError('manager folder must be direct child of canonical CRIATIVOS')
    return folder


def prepare(request, *, base=Path('/root/mgs-agent'), work_dir=None):
    from .shein_manual_takeover import deny_replay
    deny_replay(base,request['request_id'])
    from .shein_single_clone import lookup_account
    account = lookup_account(request['account'])
    locks = base/'data/ares/meta-ads/state/shein-campaigns/single-clone'
    locks.mkdir(parents=True, exist_ok=True)
    with (locks/('account-'+account['account_id']+'.lock')).open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('account has another in-flight request; no media writes') from None
        return _prepare_locked(request, base=base, work_dir=work_dir)


def _prepare_locked(request, *, base=Path('/root/mgs-agent'), work_dir=None):
    """Explicit selected media -> download/verify/reserve -> existing pre-stage.

    Reads live authority/account/folder, preserves history and requested reuse,
    never declares historical/unknown-use assets new. Repeated invocation keeps
    the same reservation and uses the canonical registry/title reconciliation.
    """
    from .shein_manual_takeover import deny_replay
    deny_replay(base,request['request_id'])
    from . import shein_single_clone as driver
    from .shein_general import authorize
    from .shein_media_handoff import _ops
    from .prestage import AdAccountVideoUploader, PrestageService, OnDemandMediaPipeline
    from .media_registry import MediaRegistry
    files=validate_groups(request);driver.validate_request(request)
    account=driver.lookup_account(request['account'])
    cfg=json.loads((base/'data/ares/meta-ads/engine-v3/config.json').read_text())
    profile=copy.deepcopy(cfg['accounts'][account['account_id']]['shein_profile'])
    op=json.loads((base/'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json').read_text())
    profile['channel_authorization_policy']=op['channel_authorization_policy'];authorize(request,profile,force=True)
    reference = {}
    if request.get('source_account'):
        from .shein_reference import configure
        profiles = json.loads((base/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-profiles.json').read_text())['profiles']
        profile, reference = configure(request, profile, profiles, op, driver.lookup_account)
        profile['reference_profile'] = reference
    driver.validate_request_destinations(request, profile)
    common=driver._load_common();token,_=common.get_token_from_1password(cfg['accounts'][account['account_id']]['token_item'])
    driver.preflight_inherited_destination(request, profile, cfg, common, token)
    if request.get('source_account'):
        marker = driver.CURRENT_PROFILE.set(profile)
        try:
            driver._prepare(request, cfg, driver.ReadOnlyClient(common), token, reference_only=True)
        finally:
            driver.CURRENT_PROFILE.reset(marker)
    h,live,_=common.graph_get('act_'+account['account_id'],token,{'fields':'id,name,currency,timezone_name,account_status,disable_reason,user_tasks'})
    if h!=200 or live.get('name')!=profile['account_name'] or live.get('currency')!='USD' or live.get('timezone_name')!=profile['timezone'] or live.get('account_status')!=1 or live.get('disable_reason')!=0 or 'ADVERTISE' not in live.get('user_tasks',[]):
        raise ValueError('exact account live identity/access/health mismatch')
    ops=_ops(base);dt,_=ops.drive_runtime_token();folder=manager_folder(request,profile,base,ops,dt)
    inv=base/'data/ares/creative-ops/inventory/assets.jsonl'
    rows=[json.loads(l) for l in inv.read_text().splitlines() if l.strip()]
    selected=[]
    for filename in files:
        matches=[r for r in rows if r.get('canonical_filename')==filename]
        if len(matches)!=1:raise ValueError('canonical filename missing or ambiguous')
        row=matches[0]
        if row.get('reference_only') is True or (row.get('properties') or {}).get('reference_only') in {True,'true','1'}:
            raise ValueError('reference-only media prohibited')
        if row.get('language')!=profile['language'] or row.get('vertical')!='SHEIN' or row.get('metadata_clean') is not True:
            raise ValueError('selected media language/sanitization mismatch')
        kind=media_kind(filename)
        if row.get('format') not in {None, 'IMG' if kind=='image' else 'VID'}:
            raise ValueError('selected inventory format/filename mismatch')
        import ares_archive_storage as storage
        storage.require_lineage_available(row)
        if row.get('reservation_request_id') not in {None,request['request_id']}:
            raise ValueError('selected lineage reserved by another request')
        selected.append(row)
    if len({r['asset_id'] for r in selected})!=len(selected):raise ValueError('duplicate selected lineage')
    if work_dir is None:work_dir=Path(os.environ.get('TMPDIR','/root/.hermes/profiles/ares/cache/scratch'))/request['request_id']/'media'
    work_dir=Path(work_dir);work_dir.mkdir(parents=True,exist_ok=True)
    proof_dir=base/'data/ares/meta-ads/audit/shein/campaigns/intake'/request['request_id'];proof_dir.mkdir(parents=True,exist_ok=True)
    def download(row):
        import ares_archive_locations as locations
        import ares_manager_storage_standard as manager_standard
        expected_folder=folder['id']
        registered=manager_standard.find_slot(folder['id'])
        if registered:
            slot,manager_state=registered
            expected_folder=manager_standard.destination(slot['operation'],'IMG' if media_kind(row['canonical_filename'])=='image' else 'VID',slot['manager_code'],manager_state)
        f=ops.drive_file_readback(dt,row['asset_drive_id'])
        if f.get('reference_only') is True or (f.get('properties') or {}).get('reference_only') in {True,'true','1'}:
            raise ValueError('reference-only Drive media prohibited')
        if not locations.stock_scope_for_token(dt,f) or f.get('trashed') or f.get('name')!=row['canonical_filename'] or f.get('parents')!=[expected_folder]:raise ValueError('selected file live identity/folder mismatch')
        path=work_dir/row['canonical_filename']
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=row['clean_checksum']:
            with urlopen(Request('https://www.googleapis.com/drive/v3/files/'+f.get('provider_id',row['asset_drive_id'])+'?alt=media&supportsAllDrives=true',headers={'Authorization':'Bearer '+dt}),timeout=180) as response:
                with path.open('wb') as handle:
                    while chunk:=response.read(1024*1024):handle.write(chunk)
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row['clean_checksum'] or hashlib.md5(raw).hexdigest()!=f.get('md5Checksum') or len(raw)!=int(f.get('size') or 0):raise ValueError('selected file checksum/size mismatch')
        check=subprocess.run(['python3',str(base/'scripts/clean-creative-metadata.py'),'verify',str(path)],capture_output=True,text=True,timeout=60)
        if check.returncode!=0:raise ValueError('selected file failed metadata-clean verification')
        if not re.search(r'^clean:\s*true\s*$', check.stdout, re.MULTILINE):
            raise ValueError('selected file metadata not clean')
        kind=media_kind(row['canonical_filename'])
        if kind=='image':
            from .image_prestage import validate_local_image
            validate_local_image(path,row['clean_checksum'])
        return {'asset_id':row['asset_id'],'checksum':row['clean_checksum'],'vertical_file':str(path),'canonical_filename':row['canonical_filename'],'media_type':kind,'drive_id':f['id'],'provider_drive_id':f.get('provider_id',f['id']),'storage_record_kind':f.get('record_kind','native_drive_metadata'),'drive_md5':f['md5Checksum'],'drive_parent_id':expected_folder,'metadata_clean':True}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:assets=list(pool.map(download,selected))
    # Reconcile scoped Meta usage by exact known media IDs and deterministic
    # lineage titles; requested reuse is explicit, never a claim of novelty.
    params={'fields':'id,title','limit':500};videos=[];seen=set()
    while any(a['media_type']=='video' for a in assets):
        h,page,_=common.graph_get('act_'+account['account_id']+'/advideos',token,params)
        if h!=200:raise ValueError('account media reconciliation unavailable')
        videos.extend(page.get('data') or [])
        if not page.get('paging',{}).get('next'):break
        cursor=page.get('paging',{}).get('cursors',{}).get('after')
        if not cursor or cursor in seen:raise ValueError('account media reconciliation pagination invalid')
        seen.add(cursor);params['after']=cursor
    observed={a['asset_id']:[v['id'] for v in videos if a['asset_id'] in str(v.get('title')) and a['checksum'][:10] in str(v.get('title'))] for a in assets}
    from .image_prestage import AdAccountImageUploader, image_title, prestage_images
    images=[a for a in assets if a['media_type']=='image']
    image_uploader=AdAccountImageUploader(common=common,user_token=token,account_id=account['account_id'],graph_version=cfg.get('graph_version','v26.0'))
    image_library=image_uploader.inventory() if images else []
    observed_images={a['asset_id']:[r['hash'] for r in image_library if r.get('name')==image_title(a['asset_id'],a['checksum'],a['canonical_filename'])] for a in images}
    if any(len(hashes)>1 for hashes in observed_images.values()):
        raise ValueError('ambiguous account image lineage before reservation')
    # Resolve already registered renamed hashes before taking any reservation.
    # A known but invalid/missing hash must block, never become a fresh upload.
    from .image_identity import require_prepared_image
    registry=MediaRegistry(base/'data/ares/meta-ads/engine-v3/media-registry.json')
    for a in images:
        if registry._key(account['account_id'],a['asset_id'],a['checksum']) in registry._load().get('records',{}):
            record=registry.require_ready(account['account_id'],a['asset_id'],a['checksum'],media_type='image')
            require_prepared_image(image_library,record['image_hash'],account_id=account['account_id'],asset=a,
                                   registry_record=record,proof_dir=proof_dir)
            observed_images[a['asset_id']]=[record['image_hash']]
    if any(len(hashes)>1 for hashes in observed_images.values()):
        raise ValueError('ambiguous account image lineage before reservation')
    with inv.with_suffix(inv.suffix+'.lock').open('a+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=[json.loads(l) for l in inv.read_text().splitlines() if l.strip()];ids={r['asset_id'] for r in selected};stamp=datetime.now(timezone.utc).isoformat()
        for row in current:
            if row['asset_id'] not in ids:continue
            if row.get('reservation_request_id') not in {None,request['request_id']}:raise ValueError('reservation changed during pre-stage')
        backup=proof_dir/'inventory-before.jsonl'
        if not backup.exists():backup.write_bytes(inv.read_bytes());os.chmod(backup,0o600)
        for row in current:
            if row['asset_id'] not in ids:continue
            history=row.setdefault('reservation_history',[])
            if not any(x.get('request_id')==request['request_id'] for x in history):history.append({'request_id':request['request_id'],'previous_status':row.get('status'),'previous_used_by':row.get('used_by'),'previous_reservation_status':row.get('reservation_status'),'at':stamp,'authority':request['authorized_by']})
            media_folder=next(a['drive_parent_id'] for a in assets if a['asset_id']==row['asset_id'])
            row.update(reservation_request_id=request['request_id'],reservation_status='RESERVADO_PELO_REQUEST',ares_eligible=False,manager_media_folder_id=media_folder,explicit_asset_request=True,reservation_authority=request['authorized_by'],last_reconciled_at=stamp)
            row['request_media_reconciliation']={'account_id':account['account_id'],'known_video_ids':observed[row['asset_id']],'requested_reuse':True,'no_novelty_claim':True,'drive_live':True}
            if row['asset_id'] in observed_images:
                row['request_media_reconciliation']['known_image_hashes']=observed_images[row['asset_id']]
        ops.atomic_inventory(current)
    driver.atomic_json(proof_dir/'media-preparation.json',{'request_id':request['request_id'],'account_id':account['account_id'],'folder_id':folder['id'],'assets':assets,'reconciliation':observed,'drive_moves':0,'novelty_claim':False})
    if cfg.get('media_upload_enabled') is not True:raise ValueError('media upload gate disabled')
    uploader=AdAccountVideoUploader(common=common,user_token=token,account_id=account['account_id'],graph_version=cfg.get('graph_version','v26.0'))
    registry=MediaRegistry(base/'data/ares/meta-ads/engine-v3/media-registry.json')
    result=OnDemandMediaPipeline(PrestageService(registry,uploader),max_workers=5).run(account_id=account['account_id'],assets=[a for a in assets if a['media_type']=='video'],prepare_asset=lambda a:{'vertical_path':a['vertical_file'],'square_path':None},required_variants=('vertical',))
    img_result=prestage_images(images,account_id=account['account_id'],registry=registry,uploader=image_uploader,proof_dir=proof_dir,atomic_json=driver.atomic_json)
    result['assets'].extend(img_result['assets']);result['registry_hits']+=img_result['registry_hits']
    out=copy.deepcopy(request);out['asset_refs']=[{'asset_id':a['asset_id'],'checksum':a['checksum']} for a in assets]
    driver.atomic_json(proof_dir/'request-ready.json',out)
    driver.atomic_json(proof_dir/'prestage-summary.json',{'request_id':request['request_id'],'assets':len(result['assets']),'ready':all(a['registry']['ready'] for a in result['assets']),'registry_hits':result['registry_hits']})
    return out
