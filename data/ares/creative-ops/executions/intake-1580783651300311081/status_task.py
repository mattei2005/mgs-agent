"""Read-only phase projection for the frozen Kelly request, not a monitor."""
from intake_task import b,O,ai,flat,THREAD,OP
from mgs_flat_source_compat import retained
import json
from collections import Counter
from pathlib import Path
f=b.read_json(O/'frozen-discovery.json'); assert f['thread_id']==THREAD
ids={x['id'] for x in f['sources']}; assert len(ids)==70
rid=b.read_json(O/'registration-plan.json')['request_id']; reg=b.read_json(flat.REQUESTS)['requests'].get(rid)
state=b.read_json(ai.STATE); claims=[]; complete=set(); treated=set()
for bid,v in state['claims'].items():
 if v['batch'].get('flat_request_id')!=rid:continue
 s={x['source_id'] for x in v['batch']['sources']}; assert s<=ids
 status=v['status']; claims.append({'batch_id':bid,'status':status,'n':len(s),'finalized':bid in (reg or {}).get('completed_batches',{}),'isolated':v.get('staging_isolation') is True})
 if status=='complete' and claims[-1]['finalized']:complete.update(s)
 if status in ('complete','treated_waiting_archive'):treated.update(s)
rows=[r for r in (json.loads(x) for x in (b.BASE/'data/ares/creative-ops/inventory/assets.jsonl').read_text().splitlines() if x.strip()) if r.get('source_drive_id') in ids]; assert len(rows)==len({r['source_drive_id'] for r in rows})
idx=b.read_json(b.DATA/'archive-index.json')['mappings']; stock=[]
for r in rows:
 s=r['source_drive_id']; clean=idx.get(r['asset_drive_id'],{}); raw=idx.get(s,{})
 if all(x.get('verified') is True and x.get('stockTransferredToArchive') is True for x in (clean,raw)):stock.append(s)
if '--native' in __import__('sys').argv:
 d=b.Drive(False); still={x['id'] for x in d.listing(flat.UPLOAD)}&ids
else: still=None
log=b.read_json(b.DATA/'intake-monitor-last-tick.json',{}); j=json.loads(Path('/root/.hermes/profiles/ares/cron/jobs.json').read_text()); job=next(x for x in j['jobs'] if x['id']=='528c5710269d')
print(json.dumps({'request_id':rid,'request_status':(reg or {}).get('status'),'received':len(ids),'in_staging_inventory':len(rows),'canonically_treated':len(treated),'finalized':len(complete),'indexed_stock_pairs':len(stock),'raw_retained_proof_index':sum(retained(s) for s in complete),'still_upload_manual':len(still) if still is not None else None,'claims':claims,'tick_status':log.get('result',{}).get('status'),'intake_fire_active':bool(job.get('fire_claim')),'handoff_ready':(O/'plan.json').exists()},ensure_ascii=False))
