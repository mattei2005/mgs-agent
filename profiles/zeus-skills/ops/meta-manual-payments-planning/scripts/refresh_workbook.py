#!/usr/bin/env python3
"""Refresh approved Meta workbook through read-only Meta + narrow Sheets writes.
D is never inferred from generic API events: new payments require PC1 proof.
"""
import argparse,copy,fcntl,json,os,re,subprocess,sys
from pathlib import Path
from datetime import datetime,timedelta,date
from decimal import Decimal,ROUND_HALF_UP
from urllib.parse import quote,urlencode
from zoneinfo import ZoneInfo,ZoneInfoNotFoundError
import requests
sys.path.insert(0,'/root/mgs-agent/scripts')
import mgs_google_workspace_auth as g
ROOT=Path('/root/mgs-agent');HOME=ROOT/'data/meta-manual-payments'

def zone(name):
 try:return ZoneInfo(name)
 except ZoneInfoNotFoundError:
  links={p[2]:p[1] for l in Path('/usr/share/zoneinfo/tzdata.zi').read_text().splitlines() if len(p:=l.split())>=3 and p[0]in ['L','Link']}
  seen=set()
  while name in links and name not in seen:seen.add(name);name=links[name]
  return ZoneInfo(name)

def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.next');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2));os.chmod(tmp,0o600);os.replace(tmp,path)

def main():
 p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');p.add_argument('--allow-history-pending',action='store_true',help='Publish independently verified C/G/I/J while preserving unverified historical D');resume=p.add_mutually_exclusive_group();resume.add_argument('--resume-dec22-final',action='store_true',help='Only G/I differences for the supervised 22/12 21:02 recovery');resume.add_argument('--resume-dec23-final',action='store_true',help='Only G/I differences for the supervised 23/12 14:02 recovery');args=p.parse_args()
 contract=json.loads((HOME/'digital-trust-workbook-contract.json').read_text());ledger=json.loads((HOME/'pc1-card-ledger.json').read_text());g.load_env()
 from mgs_finance_continuity import (ACTIVE_OCCURRENCES, DEC22_KEY, DEC23_KEY, DEC23_RUN, dec22_credit_proof,
  dec23_reconciled_inputs, matches_non_card_event, require_active_owner, read_workbook, validate)
 credit=dec22_credit_proof(contract);excluded=[]
 operation=DEC23_KEY if args.resume_dec23_final else DEC22_KEY if args.resume_dec22_final else None
 pointer=ROOT/DEC23_RUN/'recovery-write-pointer.json'
 if operation:
  if operation==DEC23_KEY:_,_,credit=dec23_reconciled_inputs(ROOT,contract)
  assert not args.allow_history_pending and credit,'missing_exact_exclusion_or_disallowed_partial'
  require_active_owner(ROOT,contract,key=operation)
 assert all(os.getenv(k)=='service_account'for k in ['ARES_DRIVE_AUTH_MODE','MGS_DRIVE_AUTH_PRIMARY','MGS_GOOGLE_SHEETS_AUTH_MODE','MGS_META_APP_ROLES_GOOGLE_AUTH_MODE'])
 sa=g.load_service_account();assert sa['project_id']=='mgs-core-prod'and sa['client_email']=='mgsagent@mgs-core-prod.iam.gserviceaccount.com';gt=g.service_account_access_token()
 def google(method,url,payload=None):
  s,d=g.api_json(method,url,gt,payload,quota_project='mgs-core-prod')
  if s!=200:raise RuntimeError('google_http_'+str(s)+':'+str(d.get('error',{}).get('status')))
  return d
 sheet=contract['spreadsheet_id'];sid=contract['sheet_id'];bm=contract['business_id'];apiroot='https://sheets.googleapis.com/v4/spreadsheets/'+sheet;rng="'"+contract['sheet_title']+"'!A:J"
 gridurl=apiroot+'?includeGridData=true&ranges='+quote(rng,safe='')+'&fields=sheets(properties,basicFilter,bandedRanges,data(rowData(values(userEnteredValue,userEnteredFormat,note))))'
 if operation==DEC23_KEY and pointer.exists():
  with (HOME/'writer.lock').open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   require_active_owner(ROOT,contract,key=operation)
   state=json.loads(pointer.read_text());run=Path(state['metrics_dir']).resolve()
   assert state['operation']==operation and run.parent==(ROOT/DEC23_RUN).parent and run.is_dir(),'recovery_pointer_scope_mismatch'
   intent=json.loads((run/'resume-write-intent.json').read_text());plan=json.loads((run/'plan.json').read_text())
   assert intent['operation']==operation and intent['scheduled_at']==ACTIVE_OCCURRENCES[operation][2] and plan['contract']==contract
   assert google('GET',gridurl)==intent['expected'],'unreconciled_prior_write_no_replay'
   if not (run/'receipt.json').exists():
    assert args.apply,'read_only_no_receipt_creation'
    save(run/'receipt.json',{'status':'updated_validated','accounts':len(plan['planned']),'collected_at':plan['collected_at'],'completed_at':datetime.now().astimezone().isoformat(),'pending_ui':plan['pending_ui'],'excluded_non_card_events':plan['excluded_non_card_events'],'resumed_operation':operation,'sheet_writes':len(intent['targets']),'meta_writes':0,'payment_actions':0,'full_grid_exact_readback':True,'prior_write_reconciled_without_replay':True})
   print(json.dumps({'status':'updated_validated','run_dir':str(run),'accounts':len(plan['planned']),'pending_ui':plan['pending_ui'],'this_attempt_sheet_writes':0}));return 0
 before=google('GET',gridurl);rows=before['sheets'][0]['data'][0]['rowData'];assert before['sheets'][0]['properties']['sheetId']==sid
 headers=[c.get('userEnteredValue',{}).get('stringValue','')for c in rows[0]['values']]
 def column(prefix):
  matches=[i for i,h in enumerate(headers)if h.startswith(prefix)];assert len(matches)==1,'header_not_unique_'+prefix;return matches[0]
 avgcol=column('Média diária');balancecol=column('Saldo a pagar');monthcol=column('Total já gasto');financial=[(avgcol,'average_daily'),(balancecol,'balance'),(monthcol,'month_spend')]
 assert (avgcol,balancecol,monthcol)in [(4,5,6),(4,6,7),(6,8,9)],'unapproved_financial_schema'
 targets=[]
 for ri,r in enumerate(rows):
  c=r.get('values',[])
  if c and (m:=re.search(r'^ID da conta: (\d+)\b',c[0].get('note',''))):targets.append({'id':m[1],'row':ri,'cells':c})
 assert set(t['id']for t in targets)==set(contract['account_ids'])and len(targets)==len(contract['account_ids'])
 obj=g._op_item_json(contract['meta_token_item_id'],'MGS Conteúdo');mt=None
 for label in ['credential','token']:
  for f in obj.get('fields',[]):
   if not mt and (f.get('id','').lower()==label or f.get('label','').lower()==label)and f.get('value'):mt=f['value']
 assert mt
 sess=requests.Session()
 def graph(path,params=None):
  r=sess.get('https://graph.facebook.com/v26.0/'+path,params={**(params or {}),'access_token':mt},timeout=60);d=r.json()
  if r.status_code!=200 or'error'in d:
   e=d.get('error',{});raise RuntimeError('meta_http_'+str(r.status_code)+'_code_'+str(e.get('code'))+'_subcode_'+str(e.get('error_subcode')))
  return d
 def batch(paths):
  out=[]
  for start in range(0,len(paths),40):
   part=paths[start:start+40];r=sess.post('https://graph.facebook.com/v26.0/',data={'access_token':mt,'batch':json.dumps([{'method':'GET','relative_url':x}for x in part])},timeout=150);data=r.json();assert r.status_code==200 and isinstance(data,list)and len(data)==len(part)
   for child in data:
    d=json.loads(child['body']);assert child['code']==200 and'error'not in d,{'meta_code':d.get('error',{}).get('code')};out.append(d)
  return out
 assert graph('me',{'fields':'id'})['id']==contract['meta_actor_id']
 fields='account_id,name,currency,timezone_name,business,funding_source_details,user_tasks,balance'
 accounts=batch(['act_'+t['id']+'?fields='+fields for t in targets]);plans=[];requests_meta=[]
 for t,a in zip(targets,accounts):
  assert a['account_id']==t['id']and a['business']['id']==bm and a['currency']=='USD'
  now=datetime.now(zone(a['timezone_name']));today=now.date();period={'since':contract['month_since'],'until':min(today,date.fromisoformat(contract['month_until'])).isoformat()};avg={'since':(today-timedelta(days=3)).isoformat(),'until':(today-timedelta(days=1)).isoformat()}
  plans.append({'target':t,'account':a,'month':period,'average':avg})
  for tr,inc in [(period,1),(period,'all_days'),(avg,1),(avg,'all_days')]:requests_meta.append('act_'+t['id']+'/insights?'+urlencode({'level':'account','fields':'account_id,account_currency,spend,date_start,date_stop','time_range':json.dumps(tr),'time_increment':inc,'limit':100}))
 insights=batch(requests_meta);pending=[];planned=[];nowstamp=datetime.now().astimezone().isoformat()
 for i,plan in enumerate(plans):
  t=plan['target'];a=plan['account'];bodies=insights[i*4:i*4+4]
  for d in bodies:
   assert not d.get('paging',{}).get('next')
   for x in d.get('data',[]):assert x['account_id']==t['id']and x['account_currency']=='USD'
  totals=[sum((Decimal(x['spend'])for x in b.get('data',[])),Decimal(0))for b in bodies]
  for attempt in range(2):
   if abs(totals[0]-totals[1])<=Decimal('.01')and abs(totals[2]-totals[3])<=Decimal('.01'):break
   diagnostic=ROOT/'reports/meta-manual-payments-runs'/('insights-reconcile-'+datetime.now().strftime('%Y%m%dT%H%M%S%f')+'.json')
   record={'account_id':t['id'],'before_totals':[str(v)for v in totals],'attempt':attempt+1,'month_period':plan['month'],'average_period':plan['average'],'read_at':datetime.now().astimezone().isoformat(),'meta_writes':0}
   bodies=batch(requests_meta[i*4:i*4+4])
   for body in bodies:
    assert not body.get('paging',{}).get('next')
    for x in body.get('data',[]):assert x['account_id']==t['id']and x['account_currency']=='USD'
   totals=[sum((Decimal(x['spend'])for x in b.get('data',[])),Decimal(0))for b in bodies]
   record['after_totals']=[str(v)for v in totals];save(diagnostic,record)
  assert abs(totals[0]-totals[1])<=Decimal('.01')and abs(totals[2]-totals[3])<=Decimal('.01'),'insights_daily_aggregate_mismatch:account='+t['id']+';month_daily='+str(totals[0])+';month_total='+str(totals[1])+';avg_daily='+str(totals[2])+';avg_total='+str(totals[3])
  funding=a.get('funding_source_details')or{};typ=funding.get('type');method='Cartão de crédito'if typ==1 else'Linha de crédito'if typ==4 and funding.get('display_string')=='monthly invoicing'else'Não identificado pela Meta'
  # Stop structural drift rather than silently moving or dropping authorized accounts.
  assert t['cells'][1]['userEnteredValue']['stringValue']==method,'funding_group_changed_requires_skill_regroup:account='+t['id']+';sheet='+t['cells'][1]['userEnteredValue']['stringValue']+';live='+method
  default=funding.get('display_string','')if method=='Cartão de crédito'else'Não se aplica'if method=='Linha de crédito'else'Não disponível'
  if method=='Cartão de crédito':
   if default:assert re.fullmatch(r'(American Express|Mastercard|MasterCard|Visa|VISA|Discover) \*\d{4}',default)
   default=default.replace(' *',' •••• ')if default else'Não identificado pela Meta'
   proof=ledger['accounts'].get(t['id'])
   if not proof:pending.append({'account_id':t['id'],'name':a['name'],'reason':'no_prior_pc1_card_history_proof'})
   since=datetime.fromisoformat(proof['read_at'])if proof else datetime.now().astimezone();params={'business_id':bm,'category':'BUDGET','since':int(since.timestamp()),'until':int(datetime.now().timestamp()),'fields':'event_time,event_type,extra_data','limit':100};has_new=False
   while True:
    ev=graph('act_'+t['id']+'/activities',params)
    for e in ev.get('data',[]):
     if e.get('event_type')=='ad_account_billing_charge'and datetime.fromisoformat(e['event_time'])>since:
      if matches_non_card_event(credit,bm,t['id'],e):
       excluded.append({'account_id':t['id'],'event_time':e['event_time'],'transaction_ref':credit['ref']})
      else:has_new=True
    if not ev.get('paging',{}).get('next'):break
    params['after']=ev['paging']['cursors']['after']
   if has_new:pending.append({'account_id':t['id'],'name':a['name'],'reason':'new_generic_payment_since_pc1_proof'})
  balance=Decimal(a['balance'])/100;average=(totals[3]/3).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
  planned.append({'id':t['id'],'name':a['name'],'row':t['row'],'method':method,'default':default,'balance':str(balance),'month_spend':str(totals[1]),'average_daily':str(average),'average_period':plan['average'],'month_period':plan['month'],'timezone':a['timezone_name']})
 run=ROOT/'reports/meta-manual-payments-runs'/datetime.now().strftime('%Y%m%dT%H%M%S%f');run.mkdir(parents=True)
 save(run/'plan.json',{'contract':contract,'before':before,'planned':planned,'pending_ui':pending,'excluded_non_card_events':excluded,'collected_at':nowstamp})
 if pending and not(args.apply and args.allow_history_pending):
  print(json.dumps({'status':'needs_pc1_payment_history','run_dir':str(run),'pending_ui_accounts':pending,'sheet_writes':0},ensure_ascii=False));return 3
 if not args.apply:
  print(json.dumps({'status':'dry_run_pass','run_dir':str(run),'accounts':len(planned),'pending_ui_accounts':[],'sheet_writes':0},ensure_ascii=False));return 0
 with (HOME/'writer.lock').open('a')as lock:
  if operation:require_active_owner(ROOT,contract,key=operation)
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB if operation==DEC23_KEY else fcntl.LOCK_EX);assert google('GET',gridurl)==before,'concurrent_sheet_change'
  if operation==DEC23_KEY:
   assert not pointer.exists(),'recovery_intent_already_present'
   preflight=read_workbook(contract,require_edit=True)
   validate(ROOT,lambda _:preflight,key=DEC22_KEY)
   save(run/'resume-full-preflight.json',preflight)
  expected=copy.deepcopy(before);erows=expected['sheets'][0]['data'][0]['rowData'];req=[]
  if operation:assert (avgcol,balancecol,monthcol)==(6,8,9) and len(excluded)==1,'resume_scope_or_exact_event_missing'
  for p in planned:
   ri=p['row'];cells=erows[ri]['values']; default_value={'stringValue':p['default']}
   if operation:
    assert cells[2].get('userEnteredValue')==default_value and Decimal(str(cells[monthcol]['userEnteredValue']['numberValue']))==Decimal(p['month_spend']),'unexpected_C_or_J_delta_do_not_write'
   else:
    cells[2]['userEnteredValue']=default_value
    req.append({'updateCells':{'start':{'sheetId':sid,'rowIndex':ri,'columnIndex':2},'rows':[{'values':[cells[2]]}],'fields':'userEnteredValue'}})
   for col,key in financial:
    oldnote=cells[col].get('note','')
    same_period=operation!=DEC23_KEY or col!=avgcol or f"Média de {p['average_period']['since']} a {p['average_period']['until']}" in oldnote
    if operation and (col==monthcol or (same_period and Decimal(str(cells[col]['userEnteredValue']['numberValue']))==Decimal(p[key]))):continue
    cells[col]['userEnteredValue']={'numberValue':float(Decimal(p[key]))}
    note='Atualizado '+nowstamp+'. Fonte Meta Graph v26.0; moeda USD; conta '+p['id']+'; fuso '+p['timezone']+'. '
    if col==avgcol:note+='Média de '+p['average_period']['since']+' a '+p['average_period']['until']+' (3 dias completos, zeros incluídos), diário/agregado reconciliados.'
    elif col==balancecol:note+='Current balance; não é invoice vencida nem Amount you can pay now.'
    else:note+='Gasto de '+p['month_period']['since']+' a '+p['month_period']['until']+'; dia aberto parcial quando aplicável; diário/agregado reconciliados.'
    if p['id']=='2633813727134360'and col==balancecol and 'Conciliação de outubro'in oldnote:note+=' Histórico da conciliação anterior: '+oldnote[oldnote.find('Conciliação de outubro'):]
    cells[col]['note']=note
    req.append({'updateCells':{'start':{'sheetId':sid,'rowIndex':ri,'columnIndex':col},'rows':[{'values':[cells[col]]}],'fields':'userEnteredValue,note'}})
  month_names=['Janeiro','Fevereiro','Março','Abril','Maio','Junho','Julho','Agosto','Setembro','Outubro','Novembro','Dezembro'];month_start=date.fromisoformat(contract['month_since']);month_label=month_names[month_start.month-1]+'/'+str(month_start.year)
  for col,_ in financial:
   if operation:continue
   header=erows[0]['values'][col];header['note']='Atualização automática 3x/dia America/New_York. Última coleta: '+nowstamp+'. Média: três dias completos anteriores, nos fusos das contas. Gasto mensal: '+month_label+', conforme contrato vigente; dia aberto parcial. Fonte Meta; nenhuma cobrança executada.'
   if col==monthcol:header['userEnteredValue']={'stringValue':'Total já gasto — '+month_label}
   req.append({'updateCells':{'start':{'sheetId':sid,'rowIndex':0,'columnIndex':col},'rows':[{'values':[header]}],'fields':'userEnteredValue,note'if col==monthcol else'note'}})
  if operation:
   require_active_owner(ROOT,contract,key=operation)
   save(run/'resume-write-intent.json',{'operation':operation,'scheduled_at':ACTIVE_OCCURRENCES[operation][2],'before':before,'expected':expected,'targets':[r['updateCells']['start'] for r in req]})
   if operation==DEC23_KEY:
    assert google('GET',gridurl)==before,'active_grid_changed_before_intent'
    save(pointer,{'operation':operation,'metrics_dir':str(run)})
  if req:google('POST',apiroot+':batchUpdate',{'requests':req})
  after=google('GET',gridurl);assert after==expected,'sheet_full_readback_mismatch'
  status='updated_metrics_pending_card_history'if pending else'updated_validated'
  save(run/'receipt.json',{'status':status,'accounts':len(planned),'collected_at':nowstamp,'completed_at':datetime.now().astimezone().isoformat(),'pending_ui':pending,'excluded_non_card_events':excluded,'resumed_dec22':args.resume_dec22_final,'resumed_operation':operation,'sheet_writes':len(req),'meta_writes':0,'payment_actions':0,'full_grid_exact_readback':True})
  if not operation:save(HOME/'last-refresh.json',{'status':status,'run_dir':str(run),'collected_at':nowstamp,'accounts':len(planned),'pending_ui':pending})
 print(json.dumps({'status':status,'accounts':len(planned),'run_dir':str(run),'meta_writes':0,'payments_executed':0,'snapshot_at':nowstamp,'pending_ui':pending},ensure_ascii=False));return 0

if __name__=='__main__':
 try:sys.exit(main())
 except requests.RequestException as exc:
  print(json.dumps({'status':'blocked','error':'Meta/transport '+type(exc).__name__,'payments_executed':0}));sys.exit(2)
 except Exception as exc:
  print(json.dumps({'status':'blocked','error':str(exc)[:220],'payments_executed':0},ensure_ascii=False));sys.exit(2)
