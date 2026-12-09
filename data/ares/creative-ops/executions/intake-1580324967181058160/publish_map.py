#!/usr/bin/env python3
"""Deliver audited name mappings to the originating thread, once per source."""
import sys,json,os,hashlib,time,importlib.util,pathlib
from intake_task import O,THREAD,b,binding,ai

def exact(ids,scope):return len(ids)==len(set(ids)) and set(ids)==scope

def split(rows,heading):
 groups=[]; chunk=[]; length=0
 for r in rows:
  msg=f"• `{r['original_filename']}`\n  → `{r['canonical_filename']}`";assert len(msg)<1650
  if length+len(msg)>1650 and chunk:groups.append(chunk);chunk=[];length=0
  chunk.append((r['source_id'],msg));length+=len(msg)+2
 if chunk:groups.append(chunk)
 return [{'source_ids':[k for k,_ in g],'content':heading+f'\nParte {i}/{len(groups)} · original → nome final\n\n'+'\n\n'.join(m for _,m in g)} for i,g in enumerate(groups,1)]

if __name__=='__main__':
 if sys.argv[1]=='--test':
  universe={str(k) for k in range(89)}; delivered={'0','1','2','3'}; rs=[dict(source_id=str(k),original_filename='original '*32,canonical_filename='final '*12) for k in range(4)]; ps=split(rs,'partial');assert len(ps)==1 and exact([k for p in ps for k in p['source_ids']],delivered) and not exact(list(delivered),universe) and not exact([*delivered,'5'],delivered) and len(ps[0]['content'])<=2000;print('Exact source coverage, partial and negative fixtures passed');sys.exit(0)
 c=binding(); rid=c['request_id']; expected={x['id'] for x in c['sources']}; partial='--partial' in sys.argv; apply='--apply' in sys.argv
 audit=pathlib.Path(sys.argv[1]).resolve();assert audit.parent==O and audit.name.startswith(('partial-audit-','final-audit.json')); doc=b.read_json(audit); ps={x['source_id']:x for x in doc['proofs']}; assert doc['request_id']==rid and doc['received']==len(expected)==89 and len(doc['proofs'])==len(ps) and set(ps)<=expected and all(x['permanent_verified'] is True and x['metadata_clean_verified'] is True for x in ps.values()); pending=expected-set(ps)
 if not partial:assert c['status']==doc['status']=='complete' and not pending
 else:assert pending and ps
 for k in ('DISCORD_BOT_TOKEN','MGS_DISCORD_BOT_TOKEN_OVERRIDE'):os.environ.pop(k,None)
 spec=importlib.util.spec_from_file_location('own_poster','/root/mgs-agent/scripts/ares-discord-post-with-thread.py');poster=importlib.util.module_from_spec(spec);spec.loader.exec_module(poster);poster.load_env(); token=os.environ['DISCORD_BOT_TOKEN']; bot='1508864261504630925'; target='/channels/'+THREAD+'/messages'
 def req(method,path,body=None):
  for _ in range(4):
   code,r=poster.discord_request(method,path,token,body)
   if code==429: time.sleep(float(r.get('retry_after',1)));continue
   assert 200<=code<300,f'DISCORD_HTTP_{code}';return r
  raise RuntimeError('DISCORD_RATE_LIMIT')
 assert req('GET','/users/@me')['id']==bot
 channel=req('GET','/channels/'+THREAD);assert channel['id']==THREAD and channel['parent_id']=='1516887105543077949'
 published=set(); matching=None; ahash=hashlib.sha256(audit.read_bytes()).hexdigest()
 for p in sorted(O.glob('outbox-map-*.json')):
  prev=b.read_json(p);assert prev['request_id']==rid
  if prev['audit_sha256']==ahash:assert matching is None;matching=p
  for part in prev['parts']:
   if not part.get('message_id'):continue
   msg=req('GET',target+'/'+part['message_id']);assert msg['author']['id']==bot and msg['channel_id']==THREAD and msg['content']==part['content']; ids=set(part['source_ids']);assert not (published&ids);published.update(ids)
 assert published<=set(ps),'PREVIOUS_DELIVERY_NOT_IN_CURRENT_PROOF'
 balance=set(ps)-published; claims=sorted((v for v in b.read_json(ai.STATE)['claims'].values() if v['batch'].get('flat_request_id')==rid and v['status']=='complete'),key=lambda v:v['claimed_at']); order=[]
 for cl in claims:
  for x in cl['batch']['sources']:
   if x['source_id'] in balance:
    r=ps[x['source_id']];assert r['original_filename']==x['name'];order.append(r)
 assert exact([x['source_id'] for x in order],balance) and set(ps)|pending==expected
 if not balance:print('No map balance',len(published));sys.exit(0)
 if matching:
  out=matching;o=b.read_json(out); assert {k for x in o['parts'] if not x.get('message_id') for k in x['source_ids']}==balance
 else:
  heading=f'**Entrega parcial — {len(ps)}/{len(expected)} imagens, {len(pending)} pendentes.**' if partial else '**Mapa de nomes — SHEIN US EN · IMG**';parts=split(order,heading); key=hashlib.sha256(b.canonical([z['source_id'] for z in order])).hexdigest()[:12];out=O/f'outbox-map-{key}.json';assert not out.exists()
  for j,part in enumerate(parts,1):part['nonce']=str(int(hashlib.sha256((rid+key+str(j)).encode()).hexdigest()[:15],16))
  o={'request_id':rid,'audit_sha256':ahash,'received':len(expected),'pending':len(pending),'parts':parts};b.atomic_json(out,o)
 assert all(len(x['content'])<=2000 for x in o['parts']);print(json.dumps({'dry_run':not apply,'ready_proven':len(ps),'pending':len(pending),'previously_published':len(published),'map_balance':len(balance),'parts':len(o['parts'])}))
 if not apply:sys.exit(0)
 for part in o['parts']:
  if part.get('message_id'):continue
  recent=req('GET',target+'?limit=100'); match=[x for x in recent if x['author']['id']==bot and x['content']==part['content']]; assert len(match)<=1
  msg=match[0] if match else req('POST',target,dict(content=part['content'],nonce=part['nonce'],enforce_nonce=True,allowed_mentions={'parse':[]})); part['message_id']=msg['id'];b.atomic_json(out,o)
  rb=req('GET',target+'/'+part['message_id']);assert rb['author']['id']==bot and rb['channel_id']==THREAD and rb['content']==part['content'];part['readback_verified']=True;b.atomic_json(out,o);published.update(part['source_ids'])
 assert published==set(ps);print('Map verified:',len(published),'message IDs:',','.join(x['message_id'] for x in o['parts']))
