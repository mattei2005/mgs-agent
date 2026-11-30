import json,sys,pathlib,urllib.parse,hashlib,subprocess,concurrent.futures,re,time,fcntl
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import lp_mav_deploy as m
from playwright.sync_api import sync_playwright
W=m.W
MODE=sys.argv[1] if len(sys.argv)>1 else 'public'
assert MODE in ['public','origin']
args=['--no-sandbox']
if MODE=='origin':args+=['--host-resolver-rules=MAP lp-mav.com 162.55.28.178']
configs=json.loads((W/'landings.json').read_text())
assert len(configs)==len({a['slug'] for a in configs})==18
errors=[];records=[];clicks=[];screens=[]
q='utm_source=facebook&utm_medium=g002-s&utm_campaign=LP_MAV_QA&fbclid=TEST&custom_x=abc'
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path='/root/.cache/ms-playwright/chromium-1234/chrome-linux64/chrome',args=args)
 ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True,locale='es-US')
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)[:200]))
 for a in configs:
  url=f"https://lp-mav.com/quiz/us/{a['slug']}/"
  response=page.goto(url+'?'+q,wait_until='networkidle',timeout=45000)
  assert response.status==200,(url,response.status)
  data=page.evaluate('''() => ({lang:document.documentElement.lang,manager:document.body.dataset.manager,model:document.body.dataset.model,width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(x=>!x.complete||!x.naturalWidth).length,ctas:[...document.querySelectorAll('[data-mgs-dq-cta]')].map(x=>x.href),title:document.querySelector('h1').textContent})''')
  assert data['lang']=='es-US' and data['manager']==a['manager_code'] and data['model']==a['layout_template'] and data['width']>=data['scroll'] and data['broken']==0,data
  assert data['ctas'] and all(urllib.parse.parse_qs(urllib.parse.urlsplit(x).query)==urllib.parse.parse_qs(q) and x.split('?')[0]==m.load()['target'] for x in data['ctas'])
  records.append({'url':url,'http':response.status,**data})
  m.artifact(MODE+'-mobile-progress.json',{'results':records,'count':len(records)})
  if a['manager_code']=='G002':
   path=str(W/f"{MODE}-mobile-{a['layout_template']}.png");page.screenshot(path=path,full_page=True);screens.append(path)
 assert not errors,errors
 if MODE=='public':
  for v in range(1,4):
   page.goto(f'https://lp-mav.com/quiz/us/sh{v}-g002/?{q}',wait_until='networkidle')
   with page.expect_navigation(wait_until='domcontentloaded',timeout=60000) as nav:
    page.locator('[data-mgs-dq-cta]').first.click()
   response=nav.value;u=urllib.parse.urlsplit(page.url)
   assert response and response.status==200 and u.hostname=='mavroa.com' and u.path=='/rec-us-app-shein-productos-gratis/' and urllib.parse.parse_qs(u.query)==urllib.parse.parse_qs(q),(response.status if response else None,page.url)
   clicks.append({'model':f'V{v}','final_url':page.url,'rec_http':response.status,'params_once':True})
 ctx.close()
 # Exclusive new-site credentials; no state/cookie persistence or payload logs.
 cred=m.item(m.load()['credential_item_id']);admin=b.new_context(viewport={'width':1365,'height':900});p=admin.new_page()
 r=p.goto('https://lp-mav.com/wp-login.php',wait_until='domcontentloaded');assert r.status==200
 p.locator('#user_login').fill(m.field(cred,'username'));p.locator('#user_pass').fill(m.field(cred,'password'))
 with p.expect_navigation(wait_until='domcontentloaded',timeout=60000):p.locator('#wp-submit').click()
 assert '/wp-admin/' in p.url and p.locator('#loginform').count()==0,'admin login not proven'
 r=p.goto('https://lp-mav.com/wp-admin/admin.php?page=mgs-direct-quiz',wait_until='networkidle');assert r.status==200
 links=p.locator('a[href*="page=mgs-direct-quiz-edit"]').evaluate_all('(xs)=>xs.map(x=>x.href)')
 editlinks=[x for x in links if urllib.parse.parse_qs(urllib.parse.urlsplit(x).query).get('id')]
 ids={urllib.parse.parse_qs(urllib.parse.urlsplit(x).query)['id'][0] for x in editlinks}
 assert ids=={a['id'] for a in configs},(len(ids),len(configs))
 r=p.goto(editlinks[0],wait_until='networkidle');assert r.status==200
 fields=p.locator('input[name],select[name],textarea[name]').evaluate_all('(xs)=>xs.map(x=>x.name)')
 assert all(k in fields for k in ['manager_code','slug','language','layout_template','destination_a_url','destination_b_url']),fields
 panel={'login_http':200,'authenticated':True,'list_count':len(ids),'edit_http':r.status,'edit_controls':True,'no_settings_saved':True}
 admin.clear_cookies();admin.close();b.close()
assert len(records)==18 and (MODE!='public' or len(clicks)==3)
m.artifact(MODE+'-browser-validation.json',{'mode':MODE,'count':len(records),'pages':records,'clicks':clicks,'panel':panel,'page_js_errors':errors,'screenshots':screens,'public_https_verified':MODE=='public','at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())})
print(json.dumps({'mode':MODE,'mobile_ok':len(records),'real_rec_clicks_ok':len(clicks),'panel':panel,'js_errors_quiz':len(errors)}))
