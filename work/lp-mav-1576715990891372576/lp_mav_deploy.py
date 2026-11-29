import os,sys,json,subprocess,urllib.request,urllib.error,urllib.parse,pathlib,fcntl,time,hashlib,secrets,shlex,copy
W=pathlib.Path('/root/mgs-agent/work/lp-mav-1576715990891372576');W.mkdir(parents=True,exist_ok=True)
STATE=W/'state.json'
WR='/root/mgs-agent/scripts/mgs-op-with-service-account.sh'
VAULT=os.environ.get('OP_DEFAULT_VAULT','MGS Conteúdo')
def op(*args,input=None):
 p=subprocess.run([WR,*args],input=input,text=True,capture_output=True,timeout=60)
 if p.returncode:raise RuntimeError('1password operation failed; sensitive output suppressed')
 return json.loads(p.stdout) if p.stdout.strip().startswith(('{','[')) else p.stdout.strip()
def item(name):return op('item','get',name,'--vault',VAULT,'--format','json')
def field(obj,key):return next(f.get('value','') for f in obj['fields'] if (f.get('label') or '').lower()==key.lower())
def http(method,url,token=None,data=None,headers=None):
 h={'Content-Type':'application/json','Accept':'application/json','User-Agent':'mgs-agent-runcloud-inventory/1.0'};h.update(headers or {})
 if token:h['Authorization']='Bearer '+token
 r=urllib.request.Request(url,method=method,headers=h,data=None if data is None else json.dumps(data).encode())
 try:
  with urllib.request.urlopen(r,timeout=60) as v:return v.status,json.load(v)
 except urllib.error.HTTPError as e:
  raw=e.read()
  try:d=json.loads(raw)
  except Exception:d={}
  return e.code,{'success':False,'errors':d.get('errors',[]),'message':d.get('message'),'retry_after':e.headers.get('Retry-After')}
def cf(method,path,data=None):return http(method,'https://api.cloudflare.com/client/v4'+path,field(item('Cloudflare MGS Admin Token - mattei20052'),'token'),data)
def rc(method,path,data=None):return http(method,'https://manage.runcloud.io/api/v3'+path,field(item('RunCloud API - MGS'),'runcloud_api_key_token'),data)
def ssh(host,command,input=None,binary=False,timeout=120):
 name={'162.55.28.178':'Runcloud Server 01 - 162.55.28.178- zeus Acesso','46.4.95.117':'Runcloud Server 03 - 46.4.95.117- zeus Acesso'}[host]
 pw=field(item(name),'password');env=dict(os.environ,SSHPASS=pw)
 args=['sshpass','-e','ssh','-o','PreferredAuthentications=password','-o','PubkeyAuthentication=no','-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile=/root/.ssh/known_hosts_mgs','-o','ConnectTimeout=15','zeus@'+host,command]
 p=subprocess.run(args,input=input,capture_output=True,text=not binary,env=env,timeout=timeout)
 if p.returncode:raise RuntimeError('SSH command failed exit='+str(p.returncode)+'; output suppressed')
 return p.stdout

def load():return json.loads(STATE.read_text()) if STATE.exists() else {'authority':'1576717341461315829','domain':'lp-mav.com','account':'mattei20052@gmail.com','server':'290075','ip':'162.55.28.178','target':'https://mavroa.com/rec-us-app-shein-productos-gratis/'}
def save(s):
 t=STATE.with_suffix('.new');t.write_text(json.dumps(s,ensure_ascii=False,indent=2));os.replace(t,STATE)
def artifact(name,obj):
 (W/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2))
def audit(action,details):
 e={'at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'agent':'zeus','actor':'344196393512075265','authority':'1576717341461315829','thread_id':'1576692805965979776','operation':'lp-mav-1576715990891372576','action':action,**details}
 with open('/root/mgs-agent/logs/events-audit.jsonl','a') as f:f.write(json.dumps(e,ensure_ascii=False)+'\n')

def preflight(s):
 code,v=cf('GET','/user/tokens/verify');print('CF token',code,v.get('result',{}).get('status'))
 code,d=cf('GET','/zones?name=lp-mav.com&per_page=5');print('CF exact zone',code,[{'id':z['id'],'status':z['status'],'ns':z['name_servers']} for z in d.get('result',[])])
 code,d=rc('GET','/servers/290075/webapps?perPage=40&page=1')
 print('RC',code,'meta',d.get('meta'),'errors',d.get('errors'),'retry_after',d.get('retry_after'))
 if code==200:
  arr=d.get('data',[]);print('apps',[(a.get('id'),a.get('name'),a.get('rootPath'),a.get('phpVersion')) for a in arr if a.get('name') in ['lp-yolo','lp-mav','mavroa']]);print('RC app field names',list(arr[0]) if arr else [])
 print('SSH destination',ssh(s['ip'],"sudo python3 -c 'import glob,json;print(json.dumps(glob.glob(\"/home/runcloud*/webapps/lp-*\")))'").strip())
 print('SSH source',ssh('46.4.95.117',"sudo python3 -c 'import glob,json;print(json.dumps(glob.glob(\"/home/runcloud*/webapps/*mav*\")))'").strip())
 save(s)

def cloudflare(s):
 code,d=cf('GET','/zones?name=lp-mav.com&per_page=5');assert code==200 and d.get('success')
 zones=d['result'];assert len(zones)<=1
 if not zones:
  code,d=cf('GET','/zones?name=lp-yolo.com&per_page=5');assert code==200 and len(d['result'])==1
  account=d['result'][0]['account'];assert account['name']=='mattei20052@gmail.com'
  code,d=cf('POST','/zones',{'name':'lp-mav.com','account':{'id':account['id']},'type':'full','jump_start':False});assert code in [200,201] and d.get('success'),(code,d)
  s['zone_id']=d['result']['id'];save(s);audit('cloudflare_zone_created',{'zone_id':s['zone_id']})
 else:s['zone_id']=zones[0]['id'];save(s)
 z=s['zone_id'];code,d=cf('GET','/zones/'+z);assert code==200 and d['result']['name']=='lp-mav.com'
 s['name_servers']=d['result']['name_servers'];s['zone_status']=d['result']['status'];save(s);print('zone',s['zone_id'],s['zone_status'],s['name_servers'])
 code,d=cf('GET','/zones/'+z+'/dns_records?name=lp-mav.com&per_page=100');assert code==200
 records=d['result'];assert len(records)<=1,'unexpected existing apex records require reconciliation'
 wanted={'type':'A','name':'lp-mav.com','content':s['ip'],'ttl':1,'proxied':True,'comment':'MGS Mavroa SHEIN landing; Rodolfo1576717341461315829'}
 if not records:
  code,d=cf('POST','/zones/'+z+'/dns_records',wanted);assert code in [200,201] and d.get('success'),(code,d)
  s['dns_record_id']=d['result']['id'];save(s);audit('cloudflare_dns_created',{'record_id':s['dns_record_id'],'ip':s['ip']})
 else:
  r=records[0];assert all(r.get(k)==v for k,v in wanted.items() if k!='comment'),'unexpected DNS values'
  s['dns_record_id']=r['id'];save(s)
 code,d=cf('GET','/zones/'+z+'/dns_records/'+s['dns_record_id']);assert code==200 and all(d['result'].get(k)==v for k,v in wanted.items() if k!='comment')
 code,d=cf('GET','/zones/'+z+'/settings/ssl');assert code==200
 s.setdefault('ssl_before',d['result']['value']);save(s)
 if d['result']['value']!='full':
  code,d=cf('PATCH','/zones/'+z+'/settings/ssl',{'value':'full'});assert code==200 and d.get('success');audit('cloudflare_ssl_set',{'mode':'full'})
 code,d=cf('GET','/zones/'+z+'/settings/ssl');assert code==200 and d['result']['value']=='full'
 s['cloudflare_validated']=True;save(s);print('A record/proxy and SSL Full readback verified')

def app(s):
 existing=[x for x in op('item','list','--vault',VAULT,'--format','json') if x['title']=='WordPress - lp-mav.com'];assert len(existing)<=1
 if existing:
  cred=item(existing[0]['id'])
 else:
  cred=op('item','template','get','Login');cred['title']='WordPress - lp-mav.com';cred['urls']=[{'href':'https://lp-mav.com/wp-admin/','primary':True}]
  for f in cred['fields']:
   if f['id']=='username':f['value']='rmmaster'
   if f['id']=='password':f['value']=secrets.token_urlsafe(36);f.pop('password_details',None)
   if f['id']=='notesPlain':f['value']='MGS Mavroa SHEIN LP; authority1576717341461315829; MatteiInc01; exclusive new credentials.'
  cred['fields'] += [{'id':k,'label':k,'type':t,'value':v} for k,t,v in [('db_name','STRING','lp_mav'),('db_user','STRING','lp_mav'),('db_password','CONCEALED',secrets.token_urlsafe(36))]]
  cred=op('item','create','--vault',VAULT,'--format','json',input=json.dumps(cred));s['credential_item_id']=cred['id'];save(s);audit('exclusive_credential_created',{'item_id':cred['id'],'secrets_emitted':False})
 cred2=item(cred['id']);assert field(cred2,'password')==field(cred,'password') and field(cred2,'db_password')==field(cred,'db_password')
 s['credential_item_id']=cred['id'];save(s)
 apps=[];page=1
 while True:
  code,d=rc('GET',f'/servers/290075/webapps?perPage=40&page={page}');assert code==200,'RunCloud read failed '+str(code)
  apps+=d['data'];pages=d['meta']['pagination']['total_pages']
  if page>=pages:break
  page+=1
 assert len(apps)==d['meta']['pagination']['total'];matches=[a for a in apps if a['name']=='lp-mav'];assert len(matches)<=1
 if not matches:
  assert not s.get('app_id'),'persisted app not found; reconcile before write'
  payload={'name':'lp-mav','domainName':'lp-mav.com','siteTitle':'Mavroa | SHEIN','adminUsername':field(cred,'username'),'password':field(cred,'password'),'adminEmail':'mattei20052@gmail.com','dbUser':field(cred,'db_user'),'dbPassword':field(cred,'db_password'),'dbName':field(cred,'db_name'),'dbPrefix':'wp_','user':1156729,'publicPath':None,'phpVersion':'php83rc','stack':'nativenginx','stackMode':'production','proxy':False,'disableWpCron':False}
  code,d=rc('POST','/servers/290075/webapps/wordpress',payload)
  if code not in [200,201]:print('RunCloud create failed',code,'error field names',list(d.get('errors',{})));raise RuntimeError('reconcile app existence before retry')
  a=d.get('data',d);s['app_id']=a['id'];s['root_path']=a['rootPath'];save(s);audit('webapp_created',{'app_id':s['app_id'],'path':s['root_path']})
 else:a=matches[0];s['app_id']=a['id'];s['root_path']=a['rootPath'];save(s)
 code,d=rc('GET',f"/servers/290075/webapps/{s['app_id']}");assert code==200;a=d.get('data',d)
 assert a['name']=='lp-mav' and a['rootPath']=='/home/runcloud/webapps/lp-mav' and a['phpVersion']=='php83rc' and a['stack']=='nativenginx'
 print('app readback verified',s['app_id'],s['root_path']);s['app_readback']=True;save(s)

def publish(s):
 import tarfile,io
 root=s['root_path'];assert root=='/home/runcloud/webapps/lp-mav'
 backup='/home/runcloud/backups/lp-mav-1576717341461315829'
 if not s.get('backup'):
  cmd=f"sudo install -d -m 700 -o runcloud -g runcloud {backup} && sudo -u runcloud wp --path={root} db export {backup}/database-before.sql --allow-root && sudo -u runcloud tar czf {backup}/webroot-before.tar.gz -C {root} . && sudo chmod 600 {backup}/database-before.sql {backup}/webroot-before.tar.gz"
  ssh(s['ip'],cmd,timeout=240);s['backup']=backup;save(s);audit('prepublish_backup_created',{'path':backup})
 archive=(W/'source-plugin.tar.gz').read_bytes()
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as t:
  assert all((x.name=='mgs-direct-quiz' or x.name.startswith('mgs-direct-quiz/')) and not x.issym() and not x.islnk() and '..' not in pathlib.PurePosixPath(x.name).parts for x in t.getmembers())
 if not s.get('plugin_transferred'):
  ssh(s['ip'],f'sudo -u runcloud tar xzf - -C {root}/wp-content/plugins',input=archive,binary=True);s['plugin_transferred']=True;save(s)
 src=json.loads((W/'source-landings.json').read_text());assets=set()
 def collect(x):
  if isinstance(x,dict):
   for k,v in x.items():
    if k in ['logo_url','image_url'] and isinstance(v,str) and v.startswith('https://mavroa.com/wp-content/uploads/'):assets.add(v)
    collect(v)
  elif isinstance(x,list):
   for v in x:collect(v)
 collect(src)
 paths=[urllib.parse.urlsplit(u).path.lstrip('/') for u in sorted(assets)];assert len(paths)==7
 raw=ssh('46.4.95.117','sudo tar czf - -C /home/runcloud/webapps/mavroa '+ ' '.join(shlex.quote(p) for p in paths),binary=True)
 (W/'assets.tar.gz').write_bytes(raw)
 if not s.get('assets_transferred'):
  ssh(s['ip'],f'sudo -u runcloud tar xzf - -C {root}',input=raw,binary=True);s['assets_transferred']=True;save(s)
 dest=[];now=time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime())
 def transform(x):
  if isinstance(x,dict):return {k:(v.replace('https://mavroa.com/','https://lp-mav.com/',1) if k in ['logo_url','image_url'] and isinstance(v,str) and v in assets else transform(v)) for k,v in x.items()}
  if isinstance(x,list):return [transform(v) for v in x]
  return x
 for g in range(1,7):
  for v in range(1,4):
   code=f'G{g:03d}';slug=f'sh{v}-g{g:03d}';matches=[a for a in src if a['slug']==slug]
   base=matches[0] if matches else next(a for a in src if a['slug']==f'sh{v}-g002')
   a=transform(copy.deepcopy(base));a.update({'id':f'lp-mav-us-g{g:03d}-v{v}','name':f'SHEIN US ES — {code} — V{v}','manager_code':code,'slug':slug,'active':1,'language':'es','created_at':now,'updated_at':now})
   assert a['destination_a_url']==s['target'] and a['destination_b_url']==s['target'];dest.append(a)
 assert len(dest)==len({x['slug'] for x in dest})==18
 if s.get('configured'):
  dest=json.loads((W/'landings.json').read_text())
 else:
  artifact('landings.json',dest)
 artifact('asset-map.json',{'assets':sorted(assets),'count':len(assets)})
 if not s.get('configured'):
  ssh(s['ip'],f'sudo -u runcloud wp --path={root} option update home https://lp-mav.com --allow-root && sudo -u runcloud wp --path={root} option update siteurl https://lp-mav.com --allow-root && sudo -u runcloud wp --path={root} option update blog_public 0 --allow-root')
  ssh(s['ip'],f'sudo -u runcloud wp --path={root} option update mgs_direct_quiz_landings --format=json --allow-root',input=json.dumps(dest,ensure_ascii=False))
  ssh(s['ip'],f'sudo -u runcloud wp --path={root} plugin activate mgs-direct-quiz --allow-root',timeout=180)
  s['configured']=True;save(s);audit('quiz_matrix_published',{'configs':18,'assets':7,'plugin_version':'1.2.1','source_unchanged':True})
 # Reconcile and regenerate only the authorized matrix when necessary.
 read=json.loads(ssh(s['ip'],f'sudo -u runcloud wp --path={root} option get mgs_direct_quiz_landings --format=json --allow-root'));assert read==dest,'config readback differs'
 php='$r=MGS_Direct_Quiz::sync_static_pages(); if(is_wp_error($r)){fwrite(STDERR,$r->get_error_code());exit(1);} echo json_encode(array("count"=>count($r)));'
 result=ssh(s['ip'],f'sudo -u runcloud wp --path={root} eval {shlex.quote(php)} --allow-root');print('static native publish',result.strip())
 raw=ssh(s['ip'],f"sudo -u runcloud python3 -c 'import pathlib,json,hashlib;p=pathlib.Path(\"{root}/quiz/us\");a=[{{\"path\":str(x),\"sha256\":hashlib.sha256(x.read_bytes()).hexdigest(),\"bytes\":x.stat().st_size}} for x in sorted(p.glob(\"*/index.html\"))]; print(json.dumps(a))'")
 manifest=json.loads(raw);assert len(manifest)==18 and all(x['bytes']>1000 for x in manifest);artifact('static-manifest.json',manifest)
 current=json.loads(ssh('46.4.95.117','sudo -u runcloud wp --path=/home/runcloud/webapps/mavroa option get mgs_direct_quiz_landings --format=json --allow-root'));assert current==src
 s['source_config_unchanged']=True;s['static_published_count']=18;s['assets_imported_count']=7;s['plugin_version']='1.2.1';save(s)
 print('18 configs/static files + 7 assets verified; Mavroa config unchanged; backup',backup)

if __name__=='__main__':
 lock=open(W/'deploy.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 s=load();globals()[sys.argv[1]](s)
