#!/usr/bin/env python3
"""Request-scoped, resumable Ares rename-map outbox; no media mutations."""
import json,sys,os,hashlib,time,importlib.util
from pathlib import Path
P=Path(__file__).parent;RID='97653ee7b4b1f816c8c0c8fcb77a6cb7';THREAD='1577820291290107986';BOT='1508864261504630925'
sys.path.insert(0,'/root/mgs-agent/scripts')
# Never import a shared reader's environment as the publishing identity.
for k in ['DISCORD_BOT_TOKEN','MGS_DISCORD_BOT_TOKEN_OVERRIDE']:os.environ.pop(k,None)
spec=importlib.util.spec_from_file_location('own_poster','/root/mgs-agent/scripts/ares-discord-post-with-thread.py');poster=importlib.util.module_from_spec(spec);spec.loader.exec_module(poster);poster.load_env();token=os.environ['DISCORD_BOT_TOKEN']
import ares_archive_bridge as b

def req(method,path,body=None):
 for attempt in range(4):
  code,value=poster.discord_request(method,path,token,body)
  if code==429:time.sleep(float(value.get('retry_after',1)));continue
  assert 200<=code<300,(method,code,str(value)[:120]);return value
 raise RuntimeError('DISCORD_RATE_LIMIT')
assert req('GET','/users/@me')['id']==BOT
partial='--partial' in sys.argv;apply='--apply' in sys.argv
registry=b.read_json(b.DATA/'flat-intake-requests.json')['requests'][RID];received={s['id'] for s in registry['sources']};assert len(received)==32
claims=sorted([v for v in b.read_json(b.DATA/'intake-state.json')['claims'].values() if v['batch'].get('flat_request_id')==RID],key=lambda v:v['claimed_at'])
snap=os.environ.get('MGS_AUDIT_SNAPSHOT'); assert not snap or __import__('re').fullmatch(r'[a-z0-9-]{2,40}',snap)
proofdir=P/('audit-snapshot-'+snap) if snap else P
proofdoc=b.read_json(proofdir/('partial-audit.json' if partial else 'final-audit.json'));proofs={x['source_id']:x for x in proofdoc['proofs']}
assert len(proofs)==len(proofdoc['proofs']) and set(proofs)<=received
assert set(proofs)<=received and all(x.get('permanent_verified') is True and x.get('metadata_clean_verified') is True for x in proofs.values())
if not partial:assert registry['status']=='complete' and proofdoc['status']=='complete' and set(proofs)==received
published=set()
for oldpath in P.glob('outbox-map-*.json'):
 old=b.read_json(oldpath)
 for part in old['parts']:
  if not part.get('message_id'):continue
  msg=req('GET','/channels/'+THREAD+'/messages/'+part['message_id']);assert msg['author']['id']==BOT and msg['channel_id']==THREAD and msg['content']==part['content']
  assert not (published&set(part['source_ids']));published.update(part['source_ids'])
balance=set(proofs)-published;pending=received-set(proofs);assert not(set(proofs)&pending) and set(proofs)|pending==received
ordered=[]
for c in claims:
 for source in c['batch']['sources']:
  sid=source['source_id']
  if sid not in balance:continue
  assert c['status']=='complete';x=proofs[sid];assert x['original_filename']==source['name']
  ordered.append({'source_id':sid,'original':x['original_filename'],'final':x['canonical_filename']})
assert len(ordered)==len(balance) and {x['source_id'] for x in ordered}==balance
# Exercise exact-ID coverage gate with positive and negative fixtures.
def validate(mapped,delivered):return len(mapped)==len(set(mapped)) and set(mapped)==delivered
assert validate([x['source_id'] for x in ordered],balance)
if balance:
 sample={ordered[0]['source_id']};assert validate(list(sample),sample) and not validate(list(sample),received)
 if pending:assert not validate(list(sample|{next(iter(pending))}),sample)
assert not pending or partial
heading=(f'**Entrega parcial — {len(proofs)}/32 vídeos verificados; faltam {len(pending)}.**' if partial else '**Mapa de nomes — lote SHEIN US EN.**')
groups=[];chunk=[];length=0
for row in ordered:
 text='• `'+row['original']+'`\n  → `'+row['final']+'`'
 if chunk and length+len(text)>1600:groups.append(chunk);chunk=[];length=0
 chunk.append((row,text));length+=len(text)+2
if chunk:groups.append(chunk)
key=hashlib.sha256(b.canonical([x['source_id'] for x in ordered])).hexdigest()[:12];outpath=P/f'outbox-map-{key}.json'
if outpath.exists():outbox=b.read_json(outpath)
else:
 outbox={'request_id':RID,'received':32,'previously_published':len(published),'mapped':len(ordered),'pending':len(pending),'parts':[]}
 for i,group in enumerate(groups,1):
  content=heading+f'\nParte {i}/{len(groups)} · original → nome final\n\n'+'\n\n'.join(text for row,text in group)
  assert len(content)<=2000
  outbox['parts'].append({'content':content,'source_ids':[row['source_id'] for row,text in group],'nonce':str(int(hashlib.sha256((RID+key+str(i)).encode()).hexdigest()[:15],16))})
 b.atomic_json(outpath,outbox)
print(json.dumps({'dry_run':not apply,'received':32,'audited':len(proofs),'previously_published':len(published),'balance':len(ordered),'pending':len(pending),'parts':len(outbox['parts'])}))
if not apply:raise SystemExit(0)
for part in outbox['parts']:
 if part.get('message_id'):continue
 # Reconcile an ambiguous earlier POST before retrying the same stable nonce.
 recent=req('GET','/channels/'+THREAD+'/messages?limit=100');matches=[m for m in recent if m['author']['id']==BOT and m['content']==part['content']]
 assert len(matches)<=1
 msg=matches[0] if matches else req('POST','/channels/'+THREAD+'/messages',{'content':part['content'],'nonce':part['nonce'],'enforce_nonce':True,'allowed_mentions':{'parse':[]}})
 part['message_id']=msg['id'];b.atomic_json(outpath,outbox)
 check=req('GET','/channels/'+THREAD+'/messages/'+msg['id']);assert check['author']['id']==BOT and check['channel_id']==THREAD and check['content']==part['content']
 part['readback_verified']=True;b.atomic_json(outpath,outbox)
print('MAP_PUBLISHED_VERIFIED',len(ordered))
