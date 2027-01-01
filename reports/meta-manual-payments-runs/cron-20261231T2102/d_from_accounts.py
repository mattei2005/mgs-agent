import json, os, pathlib, shutil, sys
os.umask(0o077)
launcher=shutil.which('hermes'); assert launcher; R=pathlib.Path(launcher).resolve().parents[2];sys.path.insert(0,str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
from tools.computer_use import tool
tool._should_route_through_aux_vision=lambda:False
_original=tool.handle_computer_use
def wrapped(args,*a,**kw):
 r=_original(args,*a,**kw)
 return r['meta'] if isinstance(r,dict) and r.get('_multimodal') and args.get('action')=='capture' else r
tool.handle_computer_use=wrapped
P=pathlib.Path(__file__).resolve().parent
read=lambda p:json.loads(pathlib.Path(p).read_text())
C=read(P/'contract-before.json'); J=read(P/'job-before.json')
live=next(j for j in read('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if j['id']==J['id']);assert live['fire_claim']['by']==J['fire_claim']['by'] and live['last_dispatch']==J['last_dispatch']
aid=sys.argv[1]; pending={x['account_id']:x['name'] for p in [P/'refresh_workbook.log',*P.glob('api-final-pending-*.log')] for x in (read(p).get('pending_ui') or read(p).get('pending_ui_accounts') or [])}; assert aid in pending and aid in C['account_ids'] and not C['payments_authorized']
D=P/'d'/aid/('accounts-route-scroll-focused' if os.environ.get('FIN_HISTORY_SCROLL_RECOVERY')=='1' else 'accounts-route-visible' if (P/'d'/aid/'accounts-route').exists() else 'accounts-route'); D.mkdir(parents=True); (D/'targets.json').write_text(json.dumps([{'account_id':aid,'name':pending[aid]}]));
S=pathlib.Path('/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts/read_pc1_accounts_list.py'); src=S.read_text(); prefix,rest=src.split('try:\n w=subprocess.run',1)
prefix=prefix.replace("set(c['pay_now_account_ids'])","set(c['account_ids'])"); assert "set(c['account_ids'])" in prefix
opener=rest.split(' for aid in a.account_ids:',1)[0]
opener=opener.replace(";cap();gate();act({'action':'key','keys':'ctrl+t'});created=True", ";assert not any('credential' in str(x.get('app_name','')).lower() or str(x.get('title','')).lower() in ('save as','salvar como','windows security') for x in windows);cap();gate();tabs0=tabs(es);assert labels(tabs0)==labels(tabs(baseline['elements'])) and tabs0;act({'action':'key','keys':'ctrl+t'});created=True;assert len(tabs(es))==len(tabs0)+1 and labels(tabs(es)[:-1])==labels(tabs0)")
assert 'tabs0=tabs(es)' in opener
body='''
 for aid in a.account_ids:
  t=lookup[aid];cap();gate();ss=search();assert len(ss)==1,'search_not_unique';assert created; answer=call({'action':'set_value','element':ss[0]['index'],'value':t['name']});assert answer.get('ok') is True and not answer.get('error') and not answer.get('code');deadline=time.monotonic()+35
  row_label=t['name']+' ID: '+aid
  while True:
   cap();gate();boxes={tuple(e['bounds']) for e in es if e.get('role') in ('Button','Hyperlink') and e.get('label')==row_label and e.get('bounds')}
   if len(boxes)==1:break
   assert time.monotonic()<deadline,'exact_history_account_control_not_ready';time.sleep(1)
  snap('exact-account-list-row');cap();gate();fresh={tuple(e['bounds']) for e in es if e.get('role') in ('Button','Hyperlink') and e.get('label')==row_label and e.get('bounds')};assert boxes==fresh
  x,y,w,h=next(iter(fresh)); assert x>=0 and y>70 and x+w<=last['width']+4 and y+h<=last['height']+4
  act({'action':'click','coordinate':[x+min(105,w//2),y+h//2]});deadline=time.monotonic()+48
  while True:
   cap();gate()
   if '\\nDate\\nPayment method\\nAmount\\nStatus\\n' in text or 'You have no recent spending.' in text:break
   if 'View transaction history' in text:break
   assert time.monotonic()<deadline,'exact_details_history_not_ready';time.sleep(1.5)
  summary=snap('account-detail');cap();gate()
  ep=B/'account-detail-elements.json';ep.write_text(Path(last['elements_file']).read_text() if last.get('elements_file') else json.dumps(last))
  # The exact source row was proved in AX; destination IDs and header are independently verified in pixels before publication.
  def dates_y():return [e['bounds'][1] for e in es if e.get('role')=='Text' and e.get('label')=='Date' and e.get('bounds')]
  marks=dates_y()
  if marks and marks[0]>=last['height']-370 and os.getenv('FIN_HISTORY_SCROLL_RECOVERY')=='1':
   # A wheel at the former point did not move the document. Focus the non-clickable title, then navigate within the page.
   headings=[e for e in es if e.get('label')=='No payment due at this time.' and e.get('role')=='Text' and e.get('bounds') and 400<=e['bounds'][0]<=600 and 190<=e['bounds'][1]<last['height']-50]
   assert len({tuple(e['bounds']) for e in headings})==1,'noninteractive_scroll_focus_not_unique'
   x,y,w,h=headings[0]['bounds']; act({'action':'click','coordinate':[x+w//2,y+h//2],'delivery_mode':'foreground','bring_to_front':True});gate()
   act({'action':'key','keys':'end','delivery_mode':'foreground','bring_to_front':True});gate();time.sleep(1.3);cap();gate(); current=dates_y()
   assert current and current[0]<marks[0] and 200<=current[0]<last['height']-180,'history_end_no_verified_viewport_shift'
  elif marks and marks[0]>=last['height']-370:
   for _ in range(4):
    marks=dates_y()
    if marks and 200<=marks[0]<last['height']-370:break
    act({'action':'scroll','coordinate':[round(last['width']*.7),round(last['height']*.7)],'direction':'down','amount':5,'delivery_mode':'foreground'});gate()
  full=json.loads(Path(last['elements_file']).read_text()) if last.get('elements_file') else last
  ep=B/(aid+'-elements.json');ep.write_text(json.dumps(full,ensure_ascii=False));pic=snap(aid)
  rec={'status':'read','account_requested':aid,'read_at':datetime.now().astimezone().isoformat(),'text_path':str(B/(aid+'.txt')),'elements_path':str(ep),'screenshot':pic,'no_recent_spending_message':'You have no recent spending.' in text,'input_route':'exact_scoped_accounts_control'}
  (B/'receipt.json').write_text(json.dumps(rec,ensure_ascii=False));print(json.dumps({'status':'read','account_id':aid,'screenshot':pic,'receipt':str(B/'receipt.json')}),flush=True)
except Exception as exc:
 try:
  cap(); pic=snap('blocked')
 except Exception:pic=None
 
 try:
  full=json.loads(Path(last['elements_file']).read_text()) if last.get('elements_file') else last; (B/'blocked-elements.json').write_text(json.dumps(full,ensure_ascii=False))
 except Exception:pass
 print(json.dumps({'status':'blocked','reason':str(exc)[:160],'screenshot':pic}),flush=True);sys.exit(2)
finally:
 try:
  if created:
   cap();gate(); t1=tabs(es)
   if labels(t1)!=labels(tabs0):
    assert len(t1)==len(tabs0)+1 and labels(t1[:-1])==labels(tabs0) and re.match(r'Meta Business Suite|Billing|New Tab',t1[-1]['label'],re.I),'own_tab_not_unique'
    x,y,w,h=t1[-1]['bounds']; candidates=[e for e in es if e.get('role')=='Button' and e.get('label')=='Close' and e.get('bounds') and x<e['bounds'][0]<x+w and e['bounds'][1]<50];assert len(candidates)==1,'own_tab_close_not_unique';act({'action':'click','element':candidates[0]['index']});assert labels(tabs(es))==labels(tabs0),'own_tab_cleanup_unconfirmed'
   (B/'tab-cleanup.json').write_text(json.dumps({'status':'own_tab_closed','tabs':len(tabs0)}))
 finally:
  release_computer_use_session(SESSION);subprocess.run([sys.executable,LOCK,'release','--agent','zeus','--session-id',SESSION],capture_output=True,text=True,check=True)
'''
baseline=read(P/'surface-elements.json'); tabs=lambda es:[e for e in es if e.get('role')=='TabItem' and (e.get('bounds') or [0,999])[1]<50];labels=lambda items:[e['label'].split(' - Memory usage')[0] for e in items]
sys.argv=[str(S),'--run-dir',str(D),'--account-ids',aid];exec(compile(prefix+'try:\n w=subprocess.run'+opener+body,str(S),'exec'),{'__name__':'__main__','__file__':str(S),'baseline':baseline,'tabs':tabs,'labels':labels})
