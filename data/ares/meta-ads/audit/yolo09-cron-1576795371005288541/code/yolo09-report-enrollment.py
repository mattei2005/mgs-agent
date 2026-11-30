import json,os,sys,fcntl,hashlib,copy,importlib.util
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
BASE=Path('/root/mgs-agent');HOME=Path('/root/.hermes/profiles/ares');AUDIT=BASE/'data/ares/meta-ads/audit/yolo09-cron-1576795371005288541';A='2392553118185242';T='1576794693788762193';NAME='Yolokfx-US-SHEIN-EN-09-G004';MSG='1576795371005288541';MODE=sys.argv[1]
def load(p):return json.loads(Path(p).read_text())
def now():return datetime.now(timezone.utc).isoformat()
def save(p,d):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);q=p.with_suffix('.next');q.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');q.chmod(0o600);os.replace(q,p)
def mod(name,p):
 sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
paths={'catalog':BASE/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json','bindings':BASE/'data/ares/discord/shein-intraday-report-bindings.json','contract':BASE/'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json','policy':BASE/'data/ares/meta-ads/policies/shein-intraday-report.json'}
lockpath=BASE/'data/ares/meta-ads/state/shein-daily-report/run.lock';lockpath.parent.mkdir(parents=True,exist_ok=True)
with lockpath.open('a+') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 permission=load(AUDIT/'permission-journal.json');assert permission['status']=='VERIFIED' and permission['final_tasks']==['ANALYZE']
 live=load(AUDIT/'corporate-account-readback.json');assert live['http']==200 and live['account']['name']==NAME and live['account']['currency']=='USD' and live['account']['timezone_name']=='America/New_York'
 orig={k:paths[k].read_bytes() for k in paths};d={k:json.loads(v) for k,v in orig.items()}
 if MODE=='prepare':
  backup=AUDIT/'before-enrollment';backup.mkdir(exist_ok=True)
  for k,p in paths.items():
   b=backup/p.name
   if not b.exists():b.write_bytes(orig[k]);b.chmod(0o600)
  before=load(AUDIT/'request-before-preparation.json') if (AUDIT/'request-before-preparation.json').exists() else load(BASE/'data/ares/discord'/('thread-report-'+T+'.json'))
  if not (AUDIT/'request-before-preparation.json').exists():save(AUDIT/'request-before-preparation.json',before)
  catalog=d['catalog'];matches=[v for v in catalog['accounts'] if v['account_id']==A];assert len(matches)<=1
  at=now()
  if not matches:
   catalog['accounts'].append({'account_id':A,'name':NAME,'manager_code':'G004','manager_name':'Joe','channel_id':'1548149654926135486','channel_name':'shein-g004','currency':'USD','timezone_name':'America/New_York','account_status':1,'relationship':'owned','engine_registered':False,'registered_modes':[],'single_clone_runtime_enabled':False,'account_prerequisite_status':'REPORT_ONLY_NO_CAMPAIGN_READINESS_INFERRED','reporting_enrolled_at':at,'reporting_authority_message_id':MSG,'live_account_evidence':str((AUDIT/'corporate-account-readback.json').relative_to(BASE))})
  else:
   assert matches[0]['name']==NAME and matches[0]['manager_code'].casefold()=='g004'
  # Manager identity is resolved from the existing corporate catalog, never inferred from a sample account's readiness.
  refs=[v for v in catalog['accounts'] if v.get('manager_code','').casefold()=='g004' and v['account_id']!=A];assert refs
  ids={v['manager_discord_id'] for v in refs};assert len(ids)==1
  target=next(v for v in catalog['accounts'] if v['account_id']==A);target['manager_discord_id']=next(iter(ids))
  catalog['account_count']=len(catalog['accounts']);catalog['counts_by_manager']=dict(sorted(Counter(v['manager_code'] for v in catalog['accounts']).items()))
  catalog['last_scoped_reconciliation']={'account_id':A,'source_message_id':MSG,'observed_at':at,'scope':'report_only_no_campaign_readiness'}
  bi=d['bindings'];matches=[v for v in bi['bindings'] if v['account_id']==A or v['thread_id']==T];assert len(matches)<=1
  if not matches:bi['bindings'].append({'thread_id':T,'channel_id':'1558147066826334309','thread_name':'📈Yolokfx Conta 04 Intraday','manager_code':'g004','account_id':A,'account_name':NAME,'mode':'on_demand_read_only','layout_source':'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout','renderer':str(HOME/'scripts/shein-report-layout.py'),'require_render_and_validate_before_delivery':True,'historical_messages_not_default_model':True,'source_message_id':MSG,'reporting_enrolled_at':at,'permission_authority_message_id':'1576796146297209004'})
  else:assert matches[0]['account_id']==A and matches[0]['thread_id']==T
  bi['pending_bindings']=[v for v in bi.get('pending_bindings',[]) if not (v.get('account_id')==A and v.get('thread_id')==T)];bi['binding_count']=len(bi['bindings'])
  assert len(bi['bindings'])==len({v['account_id'] for v in bi['bindings']})==len({v['thread_id'] for v in bi['bindings']})
  l=d['contract']['reporting']['on_demand_default_layout'];source=l['account_report_overrides']['1663268201836138']
  if A not in l['account_report_overrides']:
   l['account_report_overrides'][A]={'status':'active','policy_id':'ARES-SHEIN-YOLO09-STANDARD-'+MSG,'account_name':NAME,'thread_id':T,'manager_code':'g004','authorized_by_discord_id':'344196393512075265','source_thread_id':T,'source_message_id':MSG,'effective_from_financial_snapshot':at,'reporting_enrolled_at':at,'scope':'same_existing_SHEIN_layout_account09_only','rps_source':'visible_SB_dashboard_column_only_no_API_or_local_calculation','options':copy.deepcopy(source['options']),'domain':'yolokfx.com'}
   l['account_report_overrides'][A]['options'].update(source_thread_id=T,request_text='Incluir conta 09 no Intraday existente; preservar horários e formato vigente.')
  effective=l['account_report_overrides'][A]['effective_from_financial_snapshot']
  if A not in l['account_budget_display_overrides']:
   l['account_budget_display_overrides'][A]={'status':'active','policy_id':l['budget_used_standard']['policy_id'],'account_name':NAME,'source_thread_id':T,'authorization_source_thread_id':T,'authorized_by_discord_id':'344196393512075265','confirmation_request_message_id':MSG,'effective_from_report_date':effective[:10],'effective_from_financial_snapshot':effective,'metric':'daily_spend_over_daily_budget_percent','display_header':'B.U.%','formula':'100 * Meta campaign spend on report civil date / Meta campaign daily_budget','scope':'same_existing_SHEIN_layout_account09_only','request_text':'Incluir no Intraday existente com formato vigente.'}
  from zoneinfo import ZoneInfo
  l['account_budget_display_overrides'][A]['effective_from_report_date']=datetime.fromisoformat(effective).astimezone(ZoneInfo('America/New_York')).date().isoformat()
  for ar in [l['budget_used_standard']['account_ids'],l['compact_identity_standard']['account_ids'],l['format_profiles']['SHEIN_ALL36_UNIFORM_G001_CAPS_V1']['account_ids']]:
   if A not in ar:ar.append(A)
  if T not in l['budget_used_standard']['thread_ids']:l['budget_used_standard']['thread_ids'].append(T)
  l['compact_identity_standard']['account_bindings'][A]={'account_name':NAME,'thread_id':T,'manager_code':'g004'}
  changed=[]
  for k in ['catalog','bindings','contract']:
   assert paths[k].read_bytes()==orig[k],'concurrent edit '+k
   if d[k]!=json.loads(orig[k]):save(paths[k],d[k]);changed.append(str(paths[k]))
  save(AUDIT/'preparation-receipt.json',{'status':'PREPARED_NOT_SCHEDULED','account_id':A,'thread_id':T,'changed_files':changed,'observed_at':at,'historical_cohorts_unchanged':True,'policy_unchanged':paths['policy'].read_bytes()==orig['policy'],'campaign_readiness_not_inferred':True})
  print(json.dumps({'status':'PREPARED_NOT_SCHEDULED','target_pairs':1,'changed_files':changed}))
 elif MODE=='enable':
  smoke=load(AUDIT/'live-smoke/validation.json');assert smoke['pass'] and smoke['account_id']==A and smoke['thread_id']==T
  pre=load(AUDIT/'schedule-pre.json');assert pre['pass'] and not pre['operational_conflicts'] and not pre['unknown']
  p=d['policy'];assert p['enabled'] and not p.get('temporary_suspension',{}).get('active')
  if A not in p['account_ids']:p['account_ids'].append(A)
  if T not in p['thread_ids']:p['thread_ids'].append(T)
  additions=p.setdefault('intraday_only_bindings',[])
  if not any(x['account_id']==A for x in additions):additions.append({'account_id':A,'thread_id':T,'authorized_by_discord_id':'344196393512075265','source_message_id':MSG,'permission_approval_message_id':'1576796146297209004','daily_d1_change_authorized':False})
  members=[x for x in d['bindings']['bindings'] if x['account_id'] in p['account_ids']];p['expected_reports']=len(members);p['expected_reports_by_manager']=dict(sorted(Counter(x['manager_code'].casefold() for x in members).items()))
  p.setdefault('membership_extensions',{})[A]={'thread_id':T,'manager_code':'g004','authorized_by_discord_id':'344196393512075265','source_message_id':MSG,'permission_approval_message_id':'1576796146297209004','evidence':str((AUDIT/'live-smoke/validation.json').relative_to(BASE))}
  intr=mod('enrollment_intraday',HOME/'scripts/shein-intraday-report.py');savedload=intr.daily.load
  intr.daily.load=lambda path:p if Path(path)==paths['policy'] else savedload(path)
  try:planned,chosen=intr.resolve_policy()
  finally:intr.daily.load=savedload
  assert sum(x['account_id']==A and x['thread_id']==T for x in chosen)==1
  assert paths['policy'].read_bytes()==orig['policy'],'concurrent policy change'
  backup=AUDIT/'policy-before-enabling.json'
  if not backup.exists():backup.write_bytes(orig['policy']);backup.chmod(0o600)
  save(paths['policy'],p)
  actual,chosen=intr.resolve_policy();daily=intr.daily.load(intr.daily.POLICY);dm=intr.daily.resolve(daily)
  assert A not in daily['account_ids'] and T not in daily['thread_ids']
  r={'status':'ACTIVE_INTRADAY_VALIDATED','account_id':A,'thread_id':T,'cron_enabled':actual['enabled'],'suspended':actual.get('temporary_suspension',{}).get('active',False),'expected_reports':actual['expected_reports'],'resolved_reports':len(chosen),'target_pair_count':sum(x['account_id']==A and x['thread_id']==T for x in chosen),'D1_target_excluded':True,'D1_resolved_reports':len(dm),'slots':actual['slots'],'timezone':actual['schedule_timezone'],'new_crons':0,'schedule_unchanged':True,'meta_campaign_writes':0,'observed_at':now()};save(AUDIT/'enrollment-readback.json',r);print(json.dumps(r))
 else:raise ValueError('unknown mode')
