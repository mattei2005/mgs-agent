"""Narrow report-only enrollment; preserve concurrent accounts and existing jobs."""
import json,sys,fcntl,hashlib,subprocess,copy,os
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
BASE=Path('/root/mgs-agent');ROOT=BASE/'data/ares/meta-ads/audit/yolo11-cron-1576795382598606849'
AID='1667350644977659';TID='1576794257233154060';NAME='Yolokfx-US-SHEIN-EN-11-G003';AUTH='1576795382598606849';APPROVAL='1576796160209981504'
BPATH=BASE/'data/ares/discord/shein-intraday-report-bindings.json';CPATH=BASE/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json';OPATH=BASE/'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json';IPATH=BASE/'data/ares/meta-ads/policies/shein-intraday-report.json';DPATH=BASE/'data/ares/meta-ads/policies/shein-daily-report.json'
MODE=sys.argv[1];assert MODE in ('prepare','activate')
def load(p):return json.loads(p.read_text())
def save(p,v):
 p.parent.mkdir(parents=True,exist_ok=True,mode=0o700);tmp=p.with_name(p.name+'.yolo11.tmp');tmp.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');tmp.chmod(0o600);os.replace(tmp,p)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lockpath=BASE/'data/ares/meta-ads/state/shein-daily-report/run.lock';lockpath.parent.mkdir(parents=True,exist_ok=True)
with lockpath.open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 account=load(ROOT/'corporate-account-readback.json')['account'];assert account['account_id']==AID and account['name']==NAME and account['business']['id']=='155263197283282' and account['timezone_name']=='America/New_York' and account['currency']=='USD'
 assert load(ROOT/'permission-journal.json')['assignment_get_verified'] is True
 if MODE=='prepare':
  paths=[BPATH,CPATH,OPATH,IPATH,DPATH];manifest=[]
  for p in paths:
   backup=ROOT/'backup'/p.name
   if not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes());backup.chmod(0o600)
   manifest.append({'path':str(p),'sha256':digest(p),'bytes':p.stat().st_size})
  crontab=subprocess.check_output(['crontab','-l'],text=True);(ROOT/'crontab-before.txt').write_text(crontab)
  save(ROOT/'before-manifest.json',manifest)
  now=datetime.now(timezone.utc).isoformat();bd=load(BPATH);cat=load(CPATH);op=load(OPATH)
  matches=[x for x in bd['bindings'] if x['account_id']==AID or x['thread_id']==TID];assert not matches,'Existing binding requires reconciliation'
  assert not any(x['account_id']==AID for x in cat['accounts'])
  b={'thread_id':TID,'channel_id':'1558146737108033577','thread_name':'📈Yolokfx Conta 11 Intraday','manager_code':'g003','account_id':AID,'account_name':NAME,'mode':'on_demand_read_only','layout_source':'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json#/reporting/on_demand_default_layout','renderer':'/root/.hermes/profiles/ares/scripts/shein-report-layout.py','require_render_and_validate_before_delivery':True,'historical_messages_not_default_model':True,'source_message_id':AUTH,'permission_approval_message_id':APPROVAL,'reporting_enrolled_at':now}
  bd['bindings'].append(b);bd['pending_bindings']=[x for x in bd.get('pending_bindings',[]) if x.get('account_id')!=AID and x.get('thread_id')!=TID];bd['binding_count']=len(bd['bindings']);bd['scope']='SHEIN six manager report channels; '+str(len(bd['bindings']))+' canonical account Intraday threads'
  cat['accounts'].append({'account_id':AID,'name':NAME,'manager_code':'G003','manager_name':'Isliago','manager_discord_id':'432898782188011543','channel_id':'1548149483039236137','channel_name':'shein-g003','currency':account['currency'],'timezone_name':account['timezone_name'],'account_status':account['account_status'],'relationship':'owned','engine_registered':False,'registered_modes':[],'single_clone_runtime_enabled':False,'account_prerequisite_status':'REPORT_ONLY_ANALYZE_VERIFIED','reporting_authority_message_id':AUTH,'read_only_onboarding_authority_message_id':APPROVAL,'readback_at_utc':load(ROOT/'corporate-account-readback.json')['observed_at'],'reporting_enrolled_at':now})
  cat['account_count']=len(cat['accounts']);cat['counts_by_manager']=dict(Counter(a['manager_code'] for a in cat['accounts']))
  cfg=op['reporting']['on_demand_default_layout'];template=copy.deepcopy(cfg['account_report_overrides']['1663268201836138'])
  template.update(policy_id='ARES-SHEIN-YOLO11-STANDARD-'+AUTH,account_name=NAME,thread_id=TID,manager_code='g003',source_thread_id=TID,source_message_id=AUTH,effective_from_financial_snapshot=now,scope='same_existing_SHEIN_report_layout_account11_only',reporting_enrolled_at=now)
  template['options'].update(source_thread_id=TID,request_text='Adicionar esta conta ao cron Intraday existente, nesta thread, preservando horários e modelo vigentes.')
  cfg['account_report_overrides'][AID]=template
  budget=copy.deepcopy(cfg['account_budget_display_overrides']['1663268201836138']);budget.update(account_name=NAME,source_thread_id=TID,authorization_source_thread_id=TID,confirmation_request_message_id=AUTH,effective_from_report_date=datetime.now().astimezone().date().isoformat(),effective_from_financial_snapshot=now,scope='same_existing_SHEIN_report_layout_account11_only',reporting_enrolled_at=now)
  cfg['account_budget_display_overrides'][AID]=budget
  for rule in [cfg['format_profiles']['SHEIN_ALL36_UNIFORM_G001_CAPS_V1'],cfg['budget_used_standard'],cfg['compact_identity_standard']]:
   if AID not in rule['account_ids']:rule['account_ids'].append(AID)
  if TID not in cfg['budget_used_standard']['thread_ids']:cfg['budget_used_standard']['thread_ids'].append(TID)
  cfg['compact_identity_standard']['account_bindings'][AID]={'account_name':NAME,'thread_id':TID,'manager_code':'g003'}
  save(CPATH,cat);save(OPATH,op);save(BPATH,bd)
  assert digest(IPATH)==next(x['sha256'] for x in manifest if x['path']==str(IPATH));assert digest(DPATH)==next(x['sha256'] for x in manifest if x['path']==str(DPATH))
  save(ROOT/'prepared.json',{'status':'REPORT_ONLY_PREPARED_NO_CRON_MEMBERSHIP','reporting_enrolled_at':now,'account_id':AID,'thread_id':TID,'files':[str(CPATH),str(OPATH),str(BPATH)]})
  print('REPORT_ONLY_PREPARED_NO_CRON_MEMBERSHIP')
 else:
  valid=load(ROOT/'live-smoke-final/validation.json');assert valid['status']=='LIVE_SMOKE_RENDER_VALIDATED' and valid['account_id']==AID and valid['thread_id']==TID and valid['published'] is False and valid['wrong_thread_rejected'] and valid['wrong_account_rejected']
  policy=load(IPATH);d1hash=digest(DPATH);schedule_before={k:copy.deepcopy(policy[k]) for k in ['slots','schedules','timeout_seconds','stagger_seconds','lock','runner','cron_runner']}
  assert policy['enabled'] and not policy.get('temporary_suspension',{}).get('active')
  assert AID not in policy['account_ids'] and TID not in policy['thread_ids']
  policy['account_ids'].append(AID);policy['thread_ids'].append(TID)
  policy.setdefault('intraday_only_bindings',[]).append({'account_id':AID,'thread_id':TID,'authorized_by_discord_id':'344196393512075265','source_message_id':AUTH,'permission_approval_message_id':APPROVAL,'daily_d1_change_authorized':False})
  policy['expected_reports']=len(policy['account_ids']);bindings=load(BPATH)['bindings'];chosen=[b for b in bindings if b['account_id'] in set(policy['account_ids'])]
  policy['expected_reports_by_manager']=dict(Counter(b['manager_code'].casefold() for b in chosen))
  assert len(chosen)==policy['expected_reports'] and len(set(policy['account_ids']))==len(policy['account_ids']) and len(set(policy['thread_ids']))==len(policy['thread_ids'])
  policy.setdefault('membership_extensions',{})[AID]={'thread_id':TID,'manager_code':'g003','authorized_by_discord_id':'344196393512075265','source_message_id':AUTH,'permission_approval_message_id':APPROVAL,'evidence':str(ROOT/'live-smoke-final/validation.json').removeprefix(str(BASE)+'/'),'reporting_enrolled_at':load(ROOT/'prepared.json')['reporting_enrolled_at'],'activated_at':datetime.now(timezone.utc).isoformat()}
  save(IPATH,policy)
  assert digest(DPATH)==d1hash and all(load(IPATH)[k]==v for k,v in schedule_before.items())
  assert subprocess.check_output(['crontab','-l'],text=True)==(ROOT/'crontab-before.txt').read_text(),'Concurrent crontab change requires review, no restoration'
  print(json.dumps({'status':'INTRADAY_MEMBERSHIP_ACTIVATED','account_id':AID,'thread_id':TID,'expected_reports':policy['expected_reports'],'D1_unchanged':True,'root_crontab_unchanged':True,'slots':policy['slots']}))
