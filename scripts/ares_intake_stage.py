"""Exact-ID staging for a new flat batch when an older generation is blocked.

Same native path names keep existing archive proofs/stock routes unchanged;
identity is pinned by Drive IDs and batch properties, never by folder name.
"""
from __future__ import annotations

import re

import ares_archive_bridge as b
import mgs_flat_layout as f


class StageError(b.ArchiveError):
    pass


def require(ok, reason):
    if not ok:
        raise StageError(reason)


def verify_folder(d, fid, parent, name, key, expected_acl):
    m = d.meta(fid)
    require(m.get('id') == fid and m.get('parents') == [parent] and m.get('name') == name
            and m.get('driveId') == b.SOURCE_DRIVE and m.get('mimeType') == b.FOLDER
            and m.get('trashed') is False and m.get('properties', {}).get('mgsArchiveKey') == key
            and m['properties'].get('mgsArchiveType') == 'flat_intake_stage', 'STAGE_FOLDER_BINDING')
    require(f.identities(f.permissions(d, fid)) == expected_acl, 'STAGE_ACCESS_DRIFT')
    return fid


def bound_folder(d, journal, parent, name, key, expected_acl):
    binding = journal.data['intents'].get(key, {}).get('binding')
    if binding is None:
        fid, = d.api('GET', 'files/generateIds', {'count': 1, 'space': 'drive', 'type': 'files'})['ids']
        require(re.fullmatch('[A-Za-z0-9_-]{8,}', fid), 'STAGE_RESERVED_ID')
        binding = {'id': fid, 'parent': parent, 'name': name, 'key': key}
        journal.intent(key, binding)
    fid = binding.get('id')
    require(isinstance(fid, str) and re.fullmatch('[A-Za-z0-9_-]{8,}', fid)
            and binding == {'id': fid, 'parent': parent, 'name': name, 'key': key}, 'STAGE_INTENT_BINDING')
    try:
        verify_folder(d, fid, parent, name, key, expected_acl)
    except b.ArchiveError as exc:
        if str(exc) != 'DRIVE_HTTP_404' or journal.known_id(key):
            raise
        # Drive-generated IDs allow a repeat of the same ID (409 if landed), never a duplicate folder.
        fail = None
        try:
            receipt = d.api('POST', 'files', {'supportsAllDrives': 'true', 'fields': 'id'},
                            {'id': fid, 'name': name, 'parents': [parent], 'mimeType': b.FOLDER,
                             'properties': {'mgsArchiveKey': key, 'mgsArchiveType': 'flat_intake_stage'}})
            require(receipt.get('id') == fid, 'STAGE_CREATE_RESPONSE')
        except Exception as err:
            fail = err
        if isinstance(fail, StageError):
            raise fail
        verify_folder(d, fid, parent, name, key, expected_acl)
    journal.landed(key, fid)
    return fid


def allocate(d, entry, journal):
    import ares_flat_intake as flat
    batch = entry['batch']
    flat.validate_batch_identity(batch)
    require(entry.get('staging_isolation') is True and entry.get('status') == 'claimed', 'STAGE_CLAIM_REQUIRED')
    rid = batch['flat_request_id']
    cfg = b.read_json(flat.REQUESTS, {}).get('requests', {}).get(rid, {})
    require(cfg.get('status') == 'registered' and cfg.get('operation') == batch['operation'], 'STAGE_REQUEST_BINDING')
    stage_root = d.meta(b.SOURCE_ROOT)
    require(stage_root.get('id') == b.SOURCE_ROOT and stage_root.get('driveId') == b.SOURCE_DRIVE
            and stage_root.get('trashed') is False and stage_root.get('mimeType') == b.FOLDER
            and stage_root.get('capabilities', {}).get('canAddChildren') is True, 'STAGE_ROOT_BINDING')
    acls = f.identities(f.permissions(d, f.UPLOAD))
    require(f.identities(f.permissions(d, b.SOURCE_ROOT)) == acls, 'STAGE_PROSPECTIVE_ACCESS')
    stage = entry.get('staging_folders', {})
    kinds = set()
    for source in batch['sources']:
        kind = 'VID' if source['mime_type'].startswith('video/') else 'IMG' if source['mime_type'].startswith('image/') else None
        require(kind in ('VID', 'IMG'), 'STAGE_MEDIA_KIND')
        kinds.add(kind)
        allowed = [[f.UPLOAD]]
        previous = stage.get('buckets', {}).get(kind, {}).get('99_LEGACY')
        if previous:
            allowed.append([previous])
        sid = source['source_id']
        cur = d.meta(sid)
        require(cur.get('id') == sid and cur.get('parents') in allowed and cur.get('trashed') is False
                and cur.get('driveId') == b.SOURCE_DRIVE and cur.get('sha256Checksum') == source['sha256']
                and cur.get('md5Checksum') == source['md5'] and cur.get('size') == source['size']
                and cur.get('name') == source['name'] and cur.get('mimeType') == source['mime_type'], 'STAGE_SOURCE_IDENTITY')
        require(f.identities(f.permissions(d, sid)) == acls, 'STAGE_SOURCE_ACCESS')
    prefix = 'stage:' + batch['batch_id']
    root = bound_folder(d, journal, b.SOURCE_ROOT, batch['operation'], prefix, acls)
    buckets = {}; formats = {}
    for kind in sorted(kinds):
        group = bound_folder(d, journal, root, kind, prefix + ':' + kind, acls)
        formats[kind] = group
        buckets[kind] = {name: bound_folder(d, journal, group, name, prefix + ':' + kind + ':' + name, acls)
                         for name in ('01_READY', '99_LEGACY')}
    result = {'root_id': root, 'formats': formats, 'buckets': buckets, 'request_id': rid, 'batch_id': batch['batch_id'], 'acl_sha256':f.sha(acls)}
    require(not stage or stage == result, 'STAGE_IDENTITY_CHANGED')
    return result


def require_media_parents(buckets, kind, raw, clean, archived_duplicate):
    dst = buckets.get(kind, {})
    require(bool(dst.get('99_LEGACY')) and bool(dst.get('01_READY')) and raw.get('parents') == [dst['99_LEGACY']]
            and (archived_duplicate or clean.get('parents') == [dst['01_READY']]), 'STAGE_MEDIA_PARENT')


def verify_treatment(d, batch, stage):
    acl = f.identities(f.permissions(d, f.UPLOAD))
    require(f.sha(acl)==stage.get('acl_sha256'), 'STAGE_UPLOAD_ACCESS_DRIFT')
    prefix = 'stage:' + batch['batch_id']
    root = verify_folder(d, stage['root_id'], b.SOURCE_ROOT, batch['operation'], prefix, acl)
    for kind, group in stage['formats'].items():
        verify_folder(d, group, root, kind, prefix + ':' + kind, acl)
        for name in ('01_READY', '99_LEGACY'):
            verify_folder(d, stage['buckets'][kind][name], group, name, prefix + ':' + kind + ':' + name, acl)
    return acl
