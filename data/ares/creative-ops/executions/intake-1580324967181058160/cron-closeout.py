#!/usr/bin/env python3
"""Close the exact cron request from its independent readback; never post or mutate Drive."""
import hashlib
import json
from intake_task import O, binding, b, load, save

request=binding(); rid=request['request_id']; expected={s['id']:s for s in request['sources']}
progress=load(O/'cron-progress.json'); plan=load(O/'plan.json'); audit_path=O/'final-audit.json'; audit=load(audit_path)
assert isinstance(audit,dict), 'FINAL_INDEPENDENT_AUDIT_REQUIRED'
assert progress['request_id']==plan['request_id']==audit['request_id']==rid
assert request['status']==progress['status']==audit['status']=='complete'
assert progress['canonical_finalized']==progress['treated_verified']==progress['received']==audit['received']==audit['verified']==len(expected)
assert progress['pending_canonical']==audit['pending']==0 and not (progress['pending_ids'] or audit['pending_ids'] or audit['staging_pending'])
proofs={x['source_id']:x for x in audit['proofs']}; assert len(proofs)==len(audit['proofs']) and set(proofs)==set(expected)
stock=audit['locations']['IMG']; assert plan['stock_ready']==stock['stock_ready']
planned={x['id']:x for x in plan['items']}; assert set(planned)==set(expected)
covered=[]; result=[]
for batch in progress['batches']:
    assert batch['finalized'] is True and batch['status']=='complete'
    record=load(O/f"cron-technical-map-{batch['batch_id']}.json")
    assert record['request_id']==rid and [x['source_id'] for x in record['mapping']]==batch['source_ids']
    for item in record['mapping']:
        sid=item['source_id']; p=proofs[sid]; x=planned[sid]
        assert all(p.get(k) is True for k in ('native_original_verified','permanent_verified','metadata_clean_verified','reservation_preserved'))
        assert expected[sid]['name']==item['name_original']==p['original_filename']==x['name']
        assert item['name_final']==p['canonical_filename']==x['final_name']
        for role, parent in [('raw',stock['stock_legacy']),('clean',stock['stock_ready'])]:
            m=p[role+'_media']; assert m['parent']==parent and m['sha256']==x[role+'_sha256'] and m['native_ack_verified'] is True
            assert m['provider_id'] and m['stock_id'] and m['logical_id']
        assert p['raw_media']['logical_id']==sid
        result.append({**item,'ready_stock_id':p['clean_media']['stock_id'],'raw_stock_id':p['raw_media']['stock_id']})
        covered.append(sid)
assert len(covered)==len(set(covered))==len(expected) and set(covered)==set(expected)
unique=len({x['asset_id'] for x in result})
record={'schema':'mgs.intake.cron.technical_closeout.v1','status':'verified','request_id':rid,'received':len(covered),'native_originals_preserved':len(covered),'unique_clean_assets':unique,'duplicate_sources':len(covered)-unique,'pending':0,'audit_file':audit_path.name,'audit_sha256':hashlib.sha256(audit_path.read_bytes()).hexdigest(),'audited_at':audit['at'],'ready_link':'https://drive.google.com/drive/folders/'+stock['stock_ready'],'human_delivery_status':'not_published_by_cron','mapping':result}
out=O/'cron-closeout-verified.json'
if out.exists(): assert load(out)==record
else: save(out,record)
print(json.dumps({k:v for k,v in record.items() if k!='mapping'},ensure_ascii=False))
