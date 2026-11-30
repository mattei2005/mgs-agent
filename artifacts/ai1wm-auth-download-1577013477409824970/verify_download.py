import subprocess,json,urllib.request,urllib.parse,urllib.error,http.cookiejar,re,html,hashlib,sys
from pathlib import Path
OUT=Path('/root/mgs-agent/artifacts/ai1wm-auth-download-1577013477409824970')
TARGETS={'scorexboost.com':'3ds2xbmf4jk5dw6smd2zcavcyq','jobs.scorexboost.com':'24cxjaf4r6d6gmptmmxletz55i'}
def fetch(opener,url,headers=None,method=None):
    req=urllib.request.Request(url,headers=headers or {},method=method)
    try:
        with opener.open(req,timeout=90) as r:return r.status,dict(r.headers),r.read()
    except urllib.error.HTTPError as e:return e.code,dict(e.headers),e.read()
def run(host,full=False):
    p=subprocess.run(['/root/mgs-agent/scripts/mgs-op-with-service-account.sh','item','get',TARGETS[host],'--vault','MGS Conteúdo','--format','json'],capture_output=True,text=True,timeout=45)
    assert p.returncode==0,'vault lookup failed'
    f={x['label']:x.get('value','') for x in json.loads(p.stdout)['fields']}
    jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar));opener.addheaders=[('User-Agent','MGS-WordPress-maintenance/1.0')]
    with opener.open('https://'+host+'/loguda2/',timeout=30) as r:r.read()
    payload=urllib.parse.urlencode({'log':f['username'],'pwd':f['password'],'wp-submit':'Log In','redirect_to':'https://'+host+'/wp-admin/admin.php?page=ai1wm_backups','testcookie':'1'}).encode()
    with opener.open('https://'+host+'/loguda2/',data=payload,timeout=35) as r:body=r.read().decode(errors='replace')
    assert any(c.name.startswith('wordpress_logged_in_') for c in jar),'login failed'
    assert 'id="mgs-ai1wm-auth-download-js"' in body,'UI bridge missing'
    script=body.split('id="mgs-ai1wm-auth-download-js">',1)[1].split('</script>',1)[0]
    config_match=re.search(r'\}\)\((\{.*?\})\);',script,re.S)
    archive_match=re.search(r'\bdownload="([^"/]+\.wpress)"',body)
    assert config_match is not None and archive_match is not None, 'UI config/archive not found'
    cfg=json.loads(config_match.group(1))
    archive=html.unescape(archive_match.group(1))
    query={'action':'mgs_ai1wm_download','archive':archive,'_wpnonce':cfg['nonce']};url=cfg['url']+'?'+urllib.parse.urlencode(query)
    public=urllib.request.build_opener();public.addheaders=[('User-Agent','MGS-WordPress-maintenance/1.0')]
    checks={}
    code,headers,data=fetch(opener,url,{'Range':'bytes=0-1023'})
    checks['admin_range_206']=code==206 and len(data)==1024 and headers.get('Content-Range','').startswith('bytes 0-1023/')
    checks['attachment']=headers.get('Content-Disposition','').startswith('attachment;')
    checks['no_store']='no-store' in headers.get('Cache-Control','')
    first_hash=hashlib.sha256(data).hexdigest()
    checks['anonymous_403']=fetch(public,url)[0]==403
    q=dict(query);q.pop('_wpnonce');checks['missing_nonce_403']=fetch(opener,cfg['url']+'?'+urllib.parse.urlencode(q))[0]==403
    q=dict(query);q['_wpnonce']='invalid';checks['invalid_nonce_403']=fetch(opener,cfg['url']+'?'+urllib.parse.urlencode(q))[0]==403
    q=dict(query);q['archive']='../wp-config.php';checks['traversal_404']=fetch(opener,cfg['url']+'?'+urllib.parse.urlencode(q))[0]==404
    checks['invalid_range_416']=fetch(opener,url,{'Range':'bytes=999999999999999-'})[0]==416
    code,headers,data=fetch(opener,url,method='HEAD');checks['head_200']=code==200 and len(data)==0 and int(headers.get('Content-Length',0))>1000000
    checks['direct_file_still_403']=fetch(public,'https://'+host+'/wp-content/ai1wm-backups/'+urllib.parse.quote(archive),{'Range':'bytes=0-15'})[0]==403
    checks['home_200']=fetch(public,'https://'+host+'/')[0]==200
    result={'host':host,'checks':checks,'expires':cfg['expires'],'first_1024_sha256':first_hash,'archive':archive}
    if full:
        sha=hashlib.sha256();total=0
        with opener.open(url,timeout=120) as r:
            assert r.status==200,'full download status'
            expected=int(r.headers['Content-Length'])
            while True:
                chunk=r.read(1024*1024)
                if not chunk:break
                sha.update(chunk);total+=len(chunk)
        result['full_download']={'bytes':total,'expected_bytes':expected,'sha256':sha.hexdigest(),'complete':total==expected}
        checks['full_transfer_complete']=total==expected
    (OUT/(host+'-validation.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='archive'},ensure_ascii=False))
    assert all(checks.values()),'one or more acceptance checks failed'
    return result
if __name__=='__main__':
    run(sys.argv[1],full='--full' in sys.argv)
