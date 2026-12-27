#!/usr/bin/env python3
"""Publish only the independently audited source map to the original thread."""
import hashlib, importlib.util, json, os, re, sys, time
from pathlib import Path
O=Path(__file__).resolve().parent
THREAD='1586814534511755275'; PARENT='1516887105543077949'; GUILD='1185714635991679006'; AUTHOR='1508864261504630925'; RID=None; COUNT=18
SCRIPT=Path('/root/mgs-agent/scripts/ares-discord-post-with-thread.py')

def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def load(path):return json.loads(path.read_text())
def save(path,obj):
 out=path.with_suffix('.tmp'); out.write_text(json.dumps(obj,ensure_ascii=False,indent=2));out.replace(path)
def parts(audit, frozen, previous=()):
 src={r['id']:r['name'] for r in frozen['sources']}; proofs=audit['proofs']; mapped={r['source_id'] for r in proofs}; assert len(src)==COUNT and len(mapped)==len(proofs)
 assert audit['request_id']==RID and audit['received']==COUNT and audit['verified']==len(mapped) and mapped<=src.keys()
 assert set(audit['pending_ids'])==src.keys()-mapped and audit['pending']==COUNT-len(mapped)
 assert audit['status']==('complete' if len(mapped)==COUNT else 'partial') and audit['unique']==len(mapped)
 previous=set(previous); assert previous<=mapped; assert audit['locations']['VID']['exclusive']==frozen['destination_id']
 for x in proofs:
  assert x['original_filename']==src[x['source_id']] and x['permanent_verified'] is True and x['native_original_verified'] is True and x['metadata_clean_verified'] is True and x['reservation_preserved'] is True and x['clean_media']['native_ack_and_receipt_verified'] is True and x['clean_media']['parent']==frozen['destination_id']
  assert x['canonical_filename'].startswith('SHEIN_US_EN_VID_') and x['canonical_filename'].endswith('.mp4')
 parts=[]; balance=[r for r in proofs if r['source_id'] not in previous]; num=(len(balance)+7)//8
 label='entrega parcial' if audit['status']=='partial' else ('saldo da entrega' if previous else 'entrega')
 for start in range(0,len(balance),8):
  section=balance[start:start+8]; ids=[r['source_id'] for r in section]
  text=f"**SHEIN US · EN — {label} ({len(parts)+1}/{num})**\n{len(mapped)}/{COUNT} vídeos verificados no destino.\n\n"+'\n'.join(f"`{r['original_filename']}`\n→ `{r['canonical_filename']}`" for r in section)
  nonce=sha(RID+':'+audit['status']+':'+','.join(ids))[:24];assert len(text)<1950 and ids
  parts.append(dict(source_ids=ids,content=text,content_sha=sha(text),nonce=nonce))
 assert {i for p in parts for i in p['source_ids']}==mapped-previous
 return parts

def request(driver,token,method,path,payload=None):
 for _ in range(5):
  code,res=driver.discord_request(method,path,token,payload)
  if code!=429:return code,res
  time.sleep(float(res.get('retry_after',1))+.3)
 raise RuntimeError('Discord rate limit exhausted')

def run(mode,audit_name='final-audit.json'):
 assert audit_name=='final-audit.json' or re.fullmatch(r'partial-audit-\d+-\d+\.json',audit_name)
 global RID
 RID=load(O/'request.json')['request_id']; assert re.fullmatch('[a-f0-9]{32}',RID)
 audit_path=O/audit_name; audit=load(audit_path); frozen=load(O/'frozen-discovery.json')
 out=O/('map-outbox.json' if audit_name=='final-audit.json' else 'map-outbox-'+audit_path.stem+'.json')
 spec=importlib.util.spec_from_file_location('ares_scoped_poster',SCRIPT);assert spec is not None and spec.loader is not None
 driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
 os.environ.pop('DISCORD_BOT_TOKEN',None);driver.load_env(); token=os.environ['DISCORD_BOT_TOKEN']
 call=lambda method,path,payload=None:request(driver,token,method,path,payload)
 code,me=call('GET','/users/@me');assert code==200 and me['id']==AUTHOR and me['bot'] is True
 code,ch=call('GET','/channels/'+THREAD);assert code==200 and ch['id']==THREAD and ch['guild_id']==GUILD and ch['parent_id']==PARENT
 base='/channels/'+THREAD+'/messages'; previous=set(); prior_links=[]
 for prior in sorted(O.glob('map-outbox-partial-audit-*.json')):
  if prior==out:continue
  old=load(prior);assert old['thread_id']==THREAD and old['request_id']==RID
  for row in old['parts']:
   assert row['verified'] is True and sha(row['content'])==row['content_sha'] and not previous.intersection(row['source_ids'])
   code,m=call('GET',base+'/'+row['message_id']); assert code==200 and m['channel_id']==THREAD and m['author']['id']==AUTHOR and m['content']==row['content']
   previous.update(row['source_ids']);prior_links.append(row['message_id'])
 expected=parts(audit,frozen,previous)
 if mode=='--dry-run':print(json.dumps({'verified_parts':len(expected),'received':COUNT,'already_published':len(previous),'mapped':sum(len(x['source_ids']) for x in expected),'lengths':[len(x['content']) for x in expected],'remote_writes':0}));return
 assert mode=='--publish'; audit_sha=hashlib.sha256(audit_path.read_bytes()).hexdigest(); data=load(out) if out.exists() else {'request_id':RID,'thread_id':THREAD,'audit_sha':audit_sha,'parts':expected};assert data['request_id']==RID and data['thread_id']==THREAD and data['audit_sha']==audit_sha
 assert len(data['parts'])==len(expected)
 for row,expect in zip(data['parts'],expected):assert all(row[k]==v for k,v in expect.items())
 save(out,data)
 for row in data['parts']:
  if not row.get('message_id'):
   code,h=call('GET',base+'?limit=50');assert code==200
   found=[m for m in h if m.get('author',{}).get('id')==AUTHOR and m.get('content')==row['content']];assert len(found)<=1
   if found:m=found[0]
   else:
    code,m=call('POST',base,{'content':row['content'],'allowed_mentions':{'parse':[]},'nonce':row['nonce'],'enforce_nonce':True,'flags':4});assert code in (200,201)
   row['message_id']=m['id'];save(out,data)
  code,m=call('GET',base+'/'+row['message_id']);assert code==200 and m['channel_id']==THREAD and m['author']['id']==AUTHOR and m['content']==row['content'];row['verified']=True;save(out,data)
 assert sum(len(r['source_ids']) for r in data['parts'] if r.get('verified') is True)+len(previous)==audit['verified']
 print(json.dumps({'verified':audit['verified'],'pending':audit['pending'],'links':['https://discord.com/channels/'+GUILD+'/'+THREAD+'/'+mid for mid in prior_links+[r['message_id'] for r in data['parts']]]}))

if __name__=='__main__':run(*sys.argv[1:])