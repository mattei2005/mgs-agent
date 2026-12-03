#!/usr/bin/env python3
"""Use the request-scoped read-only auditor in an isolated output directory."""
import os,re,sys
from pathlib import Path
root=Path(__file__).parent
run=sys.argv.pop(1)
assert re.fullmatch(r'[a-z0-9-]{2,40}',run)
out=root/('audit-snapshot-'+run)
out.mkdir(exist_ok=False)
src=(root/'audit_task.py').read_text()
src=src.replace("O=b.BASE/'data/ares/creative-ops/executions/intake-1577820291290107986'",f"O=pathlib.Path({str(root)!r}); OBS=pathlib.Path({str(out)!r})")
for f in ['partial-audit.json','rename-map.json','final-audit.json']:
 src=src.replace(f"b.atomic_json(O/'{f}'",f"b.atomic_json(OBS/'{f}'")
src=src.replace("b.atomic_json(O/f'audit-", "b.atomic_json(OBS/f'audit-")
src=src.replace("+'-final-audit.mp4'",f"+'-audit-{run}.mp4'")
preflight='''
if partial:
 def preservation_gate(x):
  d=store.drive(D.token)
  entry=index['mappings'][x['id']];job=b.read_json(b.DATA/'jobs'/('job-'+entry['jobId']+'.json'));asset=next(a for a in job['assets'] if a['sourceId']==x['id'])
  m=d.meta(x['id']);assert m['id']==x['id'] and m['name']==x['name'] and m['trashed'] is False
  if compat.verify(d,m,asset,job) is True:return x,True
  parents=m.get('parents',[])
  assert len(parents)==1 and d.relative_parent(parents[0],b.SOURCE_ROOT)==['SHEIN_US_EN','VID','99_LEGACY']
  assert not any(a.get('type') in ('anyone','domain') for a in m.get('permissions',[]))
  h=d.hashes(x['id']);assert h['sha256']==x['raw_sha256'] and h['md5']==x['md5Checksum'] and h['size']==x['size']
  assert d.meta(x['id'])==m
  return x,False
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:selection=list(pool.map(preservation_gate,plan['items']))
 plan['items']=[x for x,ok in selection if ok];expected={x['id'] for x in plan['items']}
 b.atomic_json(OBS/'preservation-preflight.json',{'preserved':sorted(expected),'pending_maintenance':[{'source_id':x['id'],'permanent_verified':False} for x,ok in selection if not ok],'at':b.now_iso()})
 assert expected,'NO_PERMANENT_ORIGINALS'
'''
assert src.count('def audit(x):')==1 and 'OBS=pathlib.Path(' in src
src=src.replace('def audit(x):',preflight+'\ndef audit(x):')
exec(compile(src,str(root/'audit_task.py'),'exec'))
