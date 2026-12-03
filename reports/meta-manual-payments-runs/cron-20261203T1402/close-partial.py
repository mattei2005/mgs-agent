import os,json,fcntl,subprocess
from pathlib import Path
from datetime import datetime
os.umask(0o077)
B=Path(__file__).resolve().parent; ROOT=Path('/root/mgs-agent'); H=ROOT/'data/meta-manual-payments'; ident='meta-manual-payments-cron-20261203T1402'
def load(p):return json.loads(p.read_text())
def save(p,d):
 tmp=p.with_suffix(p.suffix+'.next');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');tmp.chmod(0o600);os.replace(tmp,p);assert load(p)==d
def backup(p,name):
 with (B/name).open('xb') as f:f.write(p.read_bytes())
r=load(B/'partial-financial-validation.json'); c0=load(B/'contract-before.json'); bj=load(B/'job-before.json'); jd=Path('/root/.hermes/profiles/zeus/cron/jobs.json'); j=next(x for x in load(jd)['jobs'] if x['id']==c0['cron_job_id']);assert j['fire_claim']['by']==bj['fire_claim']['by']==r['fire_claim_by'] and j['last_dispatch']==bj['last_dispatch'] and r['scheduled_at']==j['last_dispatch']['scheduled_at'];assert j['enabled'] and j['timezone']==bj['timezone'] and j['schedule']==bj['schedule'] and j['next_run_at']==bj['next_run_at']
assert r['status']=='partial_validated_waiting_human_meta_passkey' and not r['business_refresh_complete'] and r['authentication_gate_proven'] and r['lease_free'] and r['other_sheet_data_unchanged'] and r['browser_tabs_preserved'] and r['outside_write_masks_preserved'];assert r['fresh_h_count']==0 and r['renewed_d_count']==0
now=datetime.now().astimezone().isoformat()
report='pending_post'
compat=load(B/'skill-compatibility.json');assert compat['workers_cli_boot_pass']==4 and compat['tests_passed']==22 and compat['mirror_parity'] and compat['live_capture_readonly']
pending_ids=[p['account_id'] for p in r['pending_ui']]
with (H/'writer.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);p=H/'digital-trust-workbook-contract.json';c=load(p)
 for k in ('spreadsheet_id','sheet_id','sheet_title','business_id','account_ids','pay_now_account_ids','recurring_scope','archived_account_ids','balance_views','month_since','month_until','payments_authorized','h_source'):assert c[k]==c0[k],k
 assert set(r['pending_h_ids'])==set(c['pay_now_account_ids']) and set(pending_ids)<=set(c['account_ids']) and r['accounts']==len(c['account_ids']);assert c['invoice_current_period']==r['invoice_period']
 backup(p,'contract-pre-partial-closure.json');old_d=c.get('pending_card_history',{});c['previous_refresh_qualification']=c.get('latest_refresh_qualification');c['latest_refresh_qualification']=r
 c['pending_card_history']={'status':'waiting_human_meta_passkey','account_ids':pending_ids,'pending_ui':r['pending_ui'],'evidence':r['evidence'],'verified_at':r['verified_at'],'prior_evidence':old_d.get('evidence'),'historical_blank_count':len(r['historical_blank_d']),'history_gaps_are_not_zero':True,'next_step':'After positive verification of the same PC1 Chrome target, reconcile pending events before collecting D; do not replay metrics or invoices from this slot to finish its UI stages.'}
 c['general_refresh_blocker']={'status':'waiting_human','reason':'facebook_passkey_reauthentication_required','evidence':r['authentication_evidence'],'receipt':r['evidence'],'owner':'zeus','pending_h_count':len(r['pending_h_ids']),'pending_d_count':len(pending_ids),'next_step':'Human authentication in approved Chrome PC1; then verify the target surface and reconcile only missing layers for this occurrence or run a full refresh under a new authorized tick.'};c['next_run_at']=j['next_run_at'];save(p,c)
with (ROOT/'data/.meta-manual-inventory.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);p=ROOT/'data/infra-inventory.json';d=load(p);backup(p,'inventory-pre-partial-closure.json');entries=d.setdefault('runtime_artifacts',[]);assert not any(isinstance(x,dict) and x.get('id')==ident for x in entries)
 entry={'id':ident,'agent':'zeus','type':'scheduled_financial_refresh','status':r['status'],'scheduled_at':r['scheduled_at'],'updated_at':now,'evidence':r['evidence'],'report_infra_status':report,'skill_compatibility_evidence':str(B/'skill-compatibility.json'),'verification':{'accounts':r['accounts'],'fresh_metrics':r['fresh_metrics_count'],'invoice_period':r['invoice_period'],'fresh_h':0,'retained_h':r['retained_h_count'],'pending_d':len(pending_ids),'other_sheets_count':r['other_sheets_count'],'other_sheet_data_unchanged':True,'browser_tabs_preserved':True,'lease_free':True,'payments':0,'billing_changes':0,'cron_changes':0}};entries.append(entry);save(p,d)
state=f"Scheduled {r['scheduled_at']} partial, waiting for confirmed Meta passkey in approved Chrome/PC1. Validated active scope {r['accounts']} and C/G/I/J; live closed generated invoice period {r['invoice_period']} confirmed, {r['invoice_pending']} pending in scope; 0 fresh H, {r['retained_h_count']} historical H preserved; {len(pending_ids)} current D events await proof. Other tabs and browser tabs unchanged, no payment/billing."
next_step='Await human authentication, then validate same target Chrome PC1 and reconcile only missing H/D for this slot under a single writer or collect fresh on the unchanged recurring job. Do not treat historical H/D as refreshed.'
q=subprocess.run(['python3',str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id','meta-manual-payments-digital-trust','--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente ativa, mesmo workbook e job','--state',state,'--next-step',next_step,'--source',r['evidence']],capture_output=True,text=True);assert q.returncode==0,'checkpoint_upsert_failed'
assert next(x for x in load(ROOT/'data/agent-checkpoints.json')['checkpoints'] if x.get('id')=='meta-manual-payments-digital-trust')['source']==r['evidence']
event={'at':now,'agent':'zeus','event':'meta_manual_payments_scheduled_refresh_partial','job_id':c['cron_job_id'],'scheduled_at':r['scheduled_at'],'status':r['status'],'evidence':r['evidence'],'invoices_period':r['invoice_period'],'fresh_metrics':r['fresh_metrics_count'],'fresh_h':0,'pending_d':len(pending_ids),'other_sheet_data_unchanged':True,'lease_free':True,'payments':0,'billing_changes':0,'cron_changes':0,'skill_compatibility_evidence':str(B/'skill-compatibility.json'),'report_infra_status':report}
with (ROOT/'logs/events-audit.jsonl').open('a+') as f:
 fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(event,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());f.seek(0);last=None
 for line in f:
  if line.strip():last=line
 assert json.loads(last)==event
save(B/'closure-state-readback.json',{'status':'partial_state_contract_inventory_checkpoint_audit_readback_pass','business_refresh_complete':False,'evidence':r['evidence'],'inventory_id':ident,'report_infra_status':report,'next_step':next_step});print('validated partial closure; owner gate retained')
