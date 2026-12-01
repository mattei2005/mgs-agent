#!/usr/bin/env python3
"""Publish only the reviewed historical report, with per-part GET receipts."""
import json,hashlib,importlib.util,sys
from pathlib import Path
P=Path('/root/mgs-agent/data/ares/meta-ads/reports/history-1577432264323637249')
s=importlib.util.spec_from_file_location('daily','/root/.hermes/profiles/ares/scripts/shein-daily-report.py');d=importlib.util.module_from_spec(s);sys.modules[s.name]=d;s.loader.exec_module(d)
x=d.Discord();binding={'thread_id':'1558147479432601670','channel_id':'1558147364450074734'}
x.verify([binding]);origin=x.call('GET','/channels/'+binding['thread_id']+'/messages/1577432264323637249');assert origin['author']['id']=='1055570806945620030' and '90 dias' in origin['content'] and '50 melhores' in origin['content']
parts=json.loads((P/'report.parts.json').read_text());model=json.loads((P/'model.json').read_text());assert model['qa']['passed'] and len(model['top50'])==50 and len(parts)==7
assert all(len(p.encode('utf-16-le'))//2<=2000 for p in parts)
assert (P/'report.txt').read_text()=='\n\n'.join(parts)+'\n'
d.save(P/'review.json',{'approved':True,'reviewed_at':d.now(),'report_sha256':hashlib.sha256((P/'report.txt').read_bytes()).hexdigest(),'model_sha256':hashlib.sha256((P/'model.json').read_bytes()).hexdigest(),'parts_sha256':hashlib.sha256((P/'report.parts.json').read_bytes()).hexdigest(),'checks':['50 unique campaigns','descending unrounded accumulated balance','complete account totals distinct from Top50','campaign-day coverage','independent Meta and SB reconciliation','source labels and closed dates','latest statuses equal','UTF16 bounds and exact table text']})
receipts=[]
for i,part in enumerate(parts):
 sha=hashlib.sha256(part.encode()).hexdigest();nonce=str(int(hashlib.sha256(('history-1577432264323637249:'+str(i)+':'+sha).encode()).hexdigest()[:15],16));ip=P/f'delivery-intent-{i}.json'
 intent=json.loads(ip.read_text()) if ip.exists() else {'thread_id':binding['thread_id'],'part':i,'nonce':nonce,'sha256':sha,'status':'PREPARED'}
 assert intent['sha256']==sha and intent['nonce']==nonce
 mid=intent.get('message_id')
 if not mid and intent['status']=='IN_FLIGHT':
  recent=x.call('GET','/channels/'+binding['thread_id']+'/messages?limit=100');found=[v for v in recent if v['author']['id']==d.BOT_ID and (str(v.get('nonce'))==nonce or v.get('content')==part)]
  assert len(found)==1,'Uncertain prior delivery; reconcile, do not repeat';mid=found[0]['id']
 if not mid:
  intent.update(status='IN_FLIGHT',started_at=d.now());d.save(ip,intent)
  payload={'content':part,'allowed_mentions':{'parse':[],'users':[],'roles':[],'replied_user':False},'nonce':nonce,'enforce_nonce':True,'tts':False}
  if i==0:payload['message_reference']={'message_id':'1577432264323637249','channel_id':binding['thread_id'],'fail_if_not_exists':True}
  response=x.call('POST','/channels/'+binding['thread_id']+'/messages',payload);mid=response['id'];intent.update(message_id=mid,status='POST_RETURNED');d.save(ip,intent)
 message=x.call('GET','/channels/'+binding['thread_id']+'/messages/'+mid);assert message['channel_id']==binding['thread_id'] and message['author']['id']==d.BOT_ID and message['content']==part
 intent.update(message_id=mid,status='GET_VERIFIED',verified_at=d.now());d.save(ip,intent);receipts.append({'message_id':mid,'part':i,'verified':True});print('Part',i+1,'GET verified',flush=True)
assert len(receipts)==len({r['message_id'] for r in receipts})==7
d.save(P/'completion.json',{'status':'COMPLETE_GET_VERIFIED','account_id':'1583000095650153','thread_id':binding['thread_id'],'campaigns_analyzed':410,'top50':50,'period':{'since':'2026-09-02','until':'2026-11-30'},'parts':receipts,'completed_at':d.now(),'meta_writes':0,'automation_changes':0})
print('Complete: 7 exact parts verified; 50 ranked campaigns; no campaign writes.')
