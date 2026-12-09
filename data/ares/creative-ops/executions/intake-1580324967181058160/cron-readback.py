#!/usr/bin/env python3
"""Persist exact request coverage and immutable per-batch technical maps; no remote writes."""
import json
from intake_task import O, binding, rows, b, ai, load, save

request=binding(); rid=request['request_id']; ids={s['id'] for s in request['sources']}
state=load(ai.STATE); inv=rows(); plan=load(O/'plan.json'); p={s['id']:s for s in plan['items']}
assert ids==set(p) and plan['request_id']==rid
claims=[x for x in state['claims'].values() if x['batch'].get('flat_request_id')==rid]
claims.sort(key=lambda c:c['claimed_at'])
receipts=request.get('completed_batches',{}); finalized=set(); treated=set(); batches=[]
for claim in claims:
    bid=claim['batch']['batch_id']; sources=claim['batch']['sources']; members=[s['source_id'] for s in sources]
    assert set(members)<=ids and len(set(members))==len(members)
    proof={q['source_id']:q for q in claim.get('proofs',[])}
    if proof:
        assert set(proof)==set(members) and not treated.intersection(proof)
        treated.update(proof)
    is_final=claim['status']=='complete' and bid in receipts
    batches.append({'batch_id':bid,'status':claim['status'],'source_ids':members,'finalized':is_final})
    if not is_final:
        continue
    result=receipts[bid]; assert set(members)==set(proof) and len(result['deliveries'])==len(members) and not finalized.intersection(members)
    mapping=[]
    for sid, delivery in zip(members,result['deliveries']):
        r,=[r for r in inv if sid==r.get('source_drive_id') or sid in (r.get('duplicate_source_drive_ids') or [])]
        q=proof[sid]; x=p[sid]
        assert state['completed'][sid]==bid and q['reservation_preserved'] is True and q['clean_verified'] is True and q['inventory_verified'] is True and q['source_parent_verified'] is True
        assert delivery['asset_id']==r['asset_id'] and r['asset_drive_id']==q['clean_source_id'] and r['canonical_filename']==x['final_name'] and q['raw_sha256']==x['raw_sha256'] and q['clean_sha256']==x['clean_sha256']
        mapping.append({'source_id':sid,'name_original':x['name'],'name_final':x['final_name'],'asset_id':r['asset_id']})
    finalized.update(members)
    record={'request_id':rid,'batch_id':bid,'receipt_verified_at':result['verified_at'],'status':'canonical_batch_finalized_native_preservation_separately_audited','source_count':len(mapping),'stock_ready_link':'https://drive.google.com/drive/folders/'+plan['stock_ready'],'mapping':mapping}
    target=O/f'cron-technical-map-{bid}.json'
    if target.exists(): assert load(target)==record
    else: save(target,record)
assert finalized<=treated<=ids
pending=ids-finalized
assert not (finalized & pending) and finalized|pending==ids
record={'request_id':rid,'status':request['status'],'received':len(ids),'treated_verified':len(treated),'canonical_finalized':len(finalized),'pending_canonical':len(pending),'pending_ids':sorted(pending),'batches':batches,'at':b.now_iso()}
save(O/'cron-progress.json',record)
print(json.dumps({k:v for k,v in record.items() if k not in ('pending_ids','batches')},ensure_ascii=False))
