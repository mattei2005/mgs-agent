import sys,json,pathlib,subprocess,hashlib,re,concurrent.futures
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import lp_mav_deploy as m
s=m.load();items=json.loads((m.W/'landings.json').read_text());manifest=json.loads((m.W/'static-manifest.json').read_text());expected={x['path'].replace(s['root_path'],''):x['sha256'] for x in manifest}
def origin(url,host='lp-mav.com'):
 from urllib.parse import urlsplit
 p=urlsplit(url);scheme,port=('http','80') if host=='lp-mav.com' else ('https','443');target=scheme+'://'+host+p.path+('?' + p.query if p.query else '')
 ip='162.55.28.178' if host=='lp-mav.com' else '46.4.95.117'
 cmd=['curl','--silent','--show-error','--max-time','40','--resolve',host+':'+port+':'+ip,'-H','Accept-Encoding: identity','--write-out','\n%{http_code}',target]
 r=subprocess.run(cmd,capture_output=True,timeout=50)
 if r.returncode:raise RuntimeError('origin transport exit '+str(r.returncode))
 raw,status=r.stdout.rsplit(b'\n',1);return int(status),raw

def check(a):
 path=f"/quiz/us/{a['slug']}/";status,raw=origin('http://lp-mav.com'+path);html=raw.decode();ctas=re.findall(r'<a[^>]*data-mgs-dq-cta[^>]*href="([^"]+)"',html)
 result={'url':'https://lp-mav.com'+path,'test_transport':'direct_origin_http_host_header; not public HTTPS','status':status,'language_es':'lang="es-US"' in html,'manager':f'data-manager="{a["manager_code"]}"' in html,'model':f'data-model="{a["layout_template"]}"' in html,'static_marker':'MGS Direct Quiz static' in html,'disk_sha256_matches':hashlib.sha256(raw).hexdigest()==expected[path+'index.html'],'cta_count':len(ctas),'destinations_correct':bool(ctas) and set(ctas)=={s['target']},'no_theme':not any(x in html for x in ['/wp-includes/','/wp-content/themes/']),'no_http_assets':not bool(re.search(r'(?:src|href)="http://',html))}
 assert status==200 and all(result[k] for k in ['language_es','manager','model','static_marker','disk_sha256_matches','destinations_correct','no_theme','no_http_assets']),result
 return result
results=list(concurrent.futures.ThreadPoolExecutor(max_workers=3).map(check,items));assert len(results)==18
m.artifact('origin-http-validation.json',{'count':len(results),'results':results,'public_https_verified':False})
assets=json.loads((m.W/'asset-map.json').read_text())['assets'];asset_results=[]
for u in assets:
 path=u.replace('https://mavroa.com','');status,b=origin('http://lp-mav.com'+path);c,b0=origin('http://mavroa.com'+path,host='mavroa.com');assert status==c==200 and b==b0
 asset_results.append({'path':path,'status':status,'sha256':hashlib.sha256(b).hexdigest(),'matches_source':True})
for path in ['/wp-content/plugins/mgs-direct-quiz/assets/direct-quiz.css?v=1.2.1','/wp-content/plugins/mgs-direct-quiz/assets/direct-quiz.js?v=1.2.1']:
 status,b=origin('http://lp-mav.com'+path);c,b0=origin('http://mavroa.com'+path,host='mavroa.com');assert status==c==200 and b==b0
 asset_results.append({'path':path,'status':status,'sha256':hashlib.sha256(b).hexdigest(),'matches_source':True})
m.artifact('origin-assets-validation.json',asset_results)
print(json.dumps({'origin_http_ok':len(results),'assets_ok':len(asset_results),'public_https_verified':False}))
s['origin_http_ok']=len(results);s['origin_assets_ok']=len(asset_results);m.save(s)
