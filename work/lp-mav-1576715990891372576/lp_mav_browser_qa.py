import sys,json,re,mimetypes,pathlib,subprocess,urllib.parse,time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import lp_mav_deploy as m
from playwright.sync_api import sync_playwright
W=m.W;cache={};navigation=[];errors=[]
def origin_bytes(url):
 u=urllib.parse.urlsplit(url);key=u.path+('?' + u.query if u.query else '')
 if key in cache:return cache[key]
 cmd=['curl','--silent','--show-error','--max-time','30','--resolve','lp-mav.com:80:162.55.28.178','--write-out','\n%{http_code}','http://lp-mav.com'+key]
 p=subprocess.run(cmd,capture_output=True,timeout=40);assert p.returncode==0
 raw,status=p.stdout.rsplit(b'\n',1);assert int(status)==200,(key,status)
 cache[key]=raw;return raw

def fixture(route):
 u=urllib.parse.urlsplit(route.request.url)
 if u.hostname=='lp-mav.com':
  raw=origin_bytes(route.request.url);ctype=mimetypes.guess_type(u.path)[0] or ('text/html' if u.path.endswith('/') else 'application/octet-stream')
  route.fulfill(status=200,body=raw,content_type=ctype);return
 if u.hostname=='mavroa.com' and u.path=='/rec-us-app-shein-productos-gratis/' and route.request.is_navigation_request():
  navigation.append(route.request.url);route.abort();return
 route.continue_()

records=[];screens=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/root/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome',args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,locale='es-US')
 ctx.route('**/*',fixture);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)[:150]))
 for g in range(1,7):
  for v in range(1,4):
   slug=f'sh{v}-g{g:03d}';url=f'https://lp-mav.com/quiz/us/{slug}/';r=page.goto(url,wait_until='networkidle',timeout=45000);assert r.status==200
   data=page.evaluate('''() => ({lang:document.documentElement.lang,manager:document.body.dataset.manager,model:document.body.dataset.model,width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(x=>!x.complete||!x.naturalWidth).length,ctas:document.querySelectorAll('[data-mgs-dq-cta]').length,title:document.querySelector('h1').textContent,fonts:document.fonts.status})''')
   assert data['manager']==f'G{g:03d}' and data['model']==f'lp{v}' and data['lang']=='es-US' and data['scroll']<=data['width'] and data['broken']==0 and data['ctas']>=1,data
   records.append({'url':url,**data,'transport':'origin_HTTP_fixture;not public HTTPS'})
   if g==2:
    path=str(W/f'origin-mobile-v{v}.png');page.screenshot(path=path,full_page=True);screens.append(path)
 # Exercise actual page JS and click for each model; stop before REC network request.
 for v in range(1,4):
  q='utm_source=facebook&utm_medium=g002-s&utm_campaign=LP_MAV_QA&fbclid=TEST&custom_x=abc'
  page.goto(f'https://lp-mav.com/quiz/us/sh{v}-g002/?{q}',wait_until='networkidle')
  links=page.locator('[data-mgs-dq-cta]').evaluate_all('(xs)=>xs.map(x=>x.href)')
  assert links and all(urllib.parse.parse_qs(urllib.parse.urlsplit(x).query)==urllib.parse.parse_qs(q) for x in links),links
  before=len(navigation);page.locator('[data-mgs-dq-cta]').first.click(no_wait_after=True);page.wait_for_timeout(400)
  assert len(navigation)==before+1
  u=urllib.parse.urlsplit(navigation[-1]);assert u.hostname=='mavroa.com' and u.path=='/rec-us-app-shein-productos-gratis/' and urllib.parse.parse_qs(u.query)==urllib.parse.parse_qs(q)
 ctx.close();b.close()
assert len(records)==18 and not errors
m.artifact('origin-browser-validation.json',{'pages':records,'count':len(records),'screenshots':screens,'js_errors':errors,'clicks_captured':navigation,'public_https_verified':False,'limitation':'Browser pages/resources fulfilled from real origin HTTP via explicit host header; REC clicks captured before network. Does not validate DNS, public TLS, edge, or actual REC loading.'})
s=m.load();s['origin_mobile_ok']=len(records);s['origin_browser_clicks_ok']=len(navigation);m.save(s)
print(json.dumps({'origin_mobile_ok':len(records),'origin_clicks_utm_ok':len(navigation),'js_errors':len(errors),'public_https_verified':False,'screenshots':screens}))
