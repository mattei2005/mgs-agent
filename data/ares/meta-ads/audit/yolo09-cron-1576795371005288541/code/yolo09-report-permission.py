import json, os, sys, hashlib, fcntl, importlib.util, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from datetime import datetime, timezone
BASE=Path('/root/mgs-agent'); AUDIT=BASE/'data/ares/meta-ads/audit/yolo09-cron-1576795371005288541'
A='2392553118185242'; B='155263197283282'; U='122095869861482193'; T='1576794693788762193'; APPROVAL='1576796146297209004'
AUDIT.mkdir(parents=True,exist_ok=True)
def save(p,x):
 p=Path(p); q=p.with_suffix('.next');q.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');q.chmod(0o600);os.replace(q,p)
def loadmod(name,p):
 sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
def projection(rows):
 n=sorted((str(x['id']),sorted(set(x.get('tasks',[])))) for x in rows);v=[ts for uid,ts in n if uid==U];assert len(v)<=1
 return {'target_tasks':v[0] if v else [],'other_assignments_digest':digest([x for x in n if x[0]!=U])}
with (AUDIT/'permission.lock').open('a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 env={}
 for line in Path('/root/.hermes/profiles/ares/.env').read_text().splitlines():
  if '=' in line and not line.lstrip().startswith('#'):
   k,v=line.split('=',1);env[k.strip()]=v.strip().strip('\"').strip("'")
 def discord(mid):
  req=urllib.request.Request('https://discord.com/api/v10/channels/'+T+'/messages/'+mid,headers={'Authorization':'Bot '+env['DISCORD_BOT_TOKEN'],'User-Agent':'MGS-Ares'})
  with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
 approval=discord(APPROVAL);prompt=discord('1576795988394250281')
 assert approval['author']['id']=='344196393512075265' and approval['content']=='Sim' and not approval.get('edited_timestamp')
 assert prompt['author']['id']=='1508864261504630925' and A in prompt['content'] and 'ANALYZE' in prompt['content'] and 'minibot System User' in prompt['content']
 save(AUDIT/'critical-approval-readback.json',{'approval':approval,'prompt':prompt})
 os.environ['ARES_META_GRAPH_VERSION']='v26.0'; common=loadmod('yolo09_corp',BASE/'scripts/ares-meta-common.py')
 c=json.loads((BASE/'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json').read_text());corp,_=common.get_token_from_1password(c['credential_architecture']['shared_car_shein_bisu']['token_item'])
 st,me,_=common.graph_get('me',corp,{'fields':'id,name,client_business_id'});assert st==200 and me['id']==U and me['client_business_id']==B
 # Isolated provisioning credential and exact account-only transport. No Campaign Ops credential replacement.
 adminmod=loadmod('yolo09_admin_credential',BASE/'scripts/ares-meta-common.py');adminmod.TOKEN_CACHE_PATH=Path('/root/.cache/mgs/ares-meta-token-yolo09-admin-provision.json');adminmod.TOKEN_CACHE_LOCK_PATH=Path(str(adminmod.TOKEN_CACHE_PATH)+'.lock')
 token,_=adminmod.get_token_from_1password('4c2p3bon37smfbklfhuej5ywkm')
 desired=None
 def call(method,path,params):
  nonlocal_placeholder=None
  expected={'me':{'fields':'id,name'},'me/permissions':{'fields':'permission,status','limit':100},'act_'+A:{'fields':'id,name,business,currency,timezone_name,account_status'},'act_'+A+'/assigned_users':{'business':B,'fields':'id,tasks','limit':100}}
  if method=='GET':
   assert path in expected and {k:v for k,v in params.items() if k!='after'}==expected[path]
   assert set(params)<=set(expected[path])|{'after'} and ('after' not in params or isinstance(params['after'],str))
  else:
   assert method=='POST' and path=='act_'+A+'/assigned_users' and desired is not None
   assert params=={'user':U,'business':B,'tasks':json.dumps(desired)}
  url='https://graph.facebook.com/v26.0/'+path
  data=None
  if method=='GET':url+='?'+urllib.parse.urlencode(params)
  else:data=urllib.parse.urlencode(params).encode()
  req=urllib.request.Request(url,data=data,method=method,headers={'Authorization':'Bearer '+token,'User-Agent':'MGS-Account-Read-Provisioning/1.0'})
  try:
   with urllib.request.urlopen(req,timeout=45) as r:return r.status,json.load(r)
  except urllib.error.HTTPError as e:
   x=json.load(e);return e.code,{'error':{k:v for k,v in x.get('error',{}).items() if k in ['code','type','message']}}
 def get(path,params):
  st,d=call('GET',path,params);assert st==200,(st,d);return d
 def pages(path,params):
  rows=[];p=dict(params);seen=set()
  for _ in range(100):
   d=get(path,p);rows+=d.get('data',[])
   if not d.get('paging',{}).get('next'):return rows
   after=d.get('paging',{}).get('cursors',{}).get('after');assert after and after not in seen;seen.add(after);p['after']=after
  raise ValueError('pagination incomplete')
 adm=get('me',{'fields':'id,name'});assert adm['id']=='10233237854144701'
 scopes=pages('me/permissions',{'fields':'permission,status','limit':100});assert any(x['permission']=='business_management' and x['status']=='granted' for x in scopes)
 account=get('act_'+A,{'fields':'id,name,business,currency,timezone_name,account_status'});assert account['id']=='act_'+A and account['business']['id']==B and account['name']=='Yolokfx-US-SHEIN-EN-09-G004'
 params={'business':B,'fields':'id,tasks','limit':100};pre=projection(pages('act_'+A+'/assigned_users',params));desired=sorted(set(pre['target_tasks'])|{'ANALYZE'})
 prior=json.loads((AUDIT/'permission-journal.json').read_text()) if (AUDIT/'permission-journal.json').exists() else None
 journal={'status':'PREFLIGHT_VERIFIED','authority_message_id':APPROVAL,'account_id':A,'business_id':B,'system_user_id':U,'existing_tasks':pre['target_tasks'],'desired_tasks':desired,'other_assignments_digest':pre['other_assignments_digest'],'pagination_complete':True,'account':account,'admin_identity':adm,'admin_credential_item_id':'4c2p3bon37smfbklfhuej5ywkm','business_management_granted':True,'permission_writes':0,'credential_changes':False,'campaign_writes':0,'observed_at':datetime.now(timezone.utc).isoformat()}
 save(AUDIT/'assignment-preflight.json',journal)
 if prior and prior.get('status')=='VERIFIED':assert 'ANALYZE' in pre['target_tasks'];journal['prior_verified_receipt']=True
 if 'ANALYZE' not in pre['target_tasks']:
  assert not prior or prior.get('status') not in ['POST_INTENT','POST_RESPONSE_UNCERTAIN'],'reconciliation required before retry'
  journal['status']='POST_INTENT';save(AUDIT/'permission-journal.json',journal)
  st,result=call('POST','act_'+A+'/assigned_users',{'user':U,'business':B,'tasks':json.dumps(desired)})
  journal.update(post_http=st,post_result=result,permission_writes=1);save(AUDIT/'permission-journal.json',journal);assert st==200 and result.get('success') is True
 post=projection(pages('act_'+A+'/assigned_users',params));assert set(post['target_tasks'])==set(desired) and post['other_assignments_digest']==pre['other_assignments_digest']
 st,live,_=common.graph_get('act_'+A,corp,{'fields':'id,name,business,currency,timezone_name,account_status'});save(AUDIT/'corporate-account-readback.json',{'http':st,'account':live});assert st==200 and live['id']=='act_'+A and live['business']['id']==B
 journal.update(status='VERIFIED',final_tasks=post['target_tasks'],assignment_get_verified=True,other_assignments_preserved=True,corporate_original_access_verified=True,verified_at=datetime.now(timezone.utc).isoformat());save(AUDIT/'permission-journal.json',journal)
 reqfile=BASE/'data/ares/discord'/('thread-report-'+T+'.json');r=json.loads(reqfile.read_text());r.update(status='PERMISSION_GRANTED_ENROLLMENT_PENDING',read_only_grant_authority_message_id=APPROVAL,read_only_grant_evidence=str(AUDIT.relative_to(BASE)/'permission-journal.json'),live_account=live,next_action='Continue same request: catalog/binding/layout promotion, live smoke without publication, pre/post schedule audit and existing Intraday enrollment.');r['preflight'].update(permission_changed=True,original_corporate_token_readback_verified=True);r['permission_writes']=journal['permission_writes'];save(reqfile,r)
 print(json.dumps({'status':journal['status'],'account':live,'tasks':post['target_tasks'],'other_assignments_preserved':True,'credential_changes':False},ensure_ascii=False))
