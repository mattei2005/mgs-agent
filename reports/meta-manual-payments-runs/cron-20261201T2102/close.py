import json,os,fcntl,subprocess
from pathlib import Path
from datetime import datetime
os.umask(0o077)
B=Path(__file__).parent;ROOT=Path('/root/mgs-agent');H=ROOT/'data/meta-manual-payments'
def load(p):return json.loads(p.read_text())
def save(p,d):
 tmp=p.with_suffix(p.suffix+'.next');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');tmp.chmod(0o600);os.replace(tmp,p);assert load(p)==d
def backup(p,name):
 target=B/name;assert not target.exists();target.write_bytes(p.read_bytes());target.chmod(0o600)
r=load(B/'financial-validation.json');c=load(H/'digital-trust-workbook-contract.json');original=load(B/'contract-before.json');j=next(x for x in load(Path('/root/.hermes/profiles/zeus/cron/jobs.json'))['jobs']if x['id']==c['cron_job_id']);bj=load(B/'job-before.json')
assert r['status']=='completed_validated' and r['business_refresh_complete'] and not r['pending_ui'] and r['fresh_h_count']==len(c['pay_now_account_ids']) and r['fresh_metrics_count']==len(c['account_ids'])
assert j['fire_claim']['by']==bj['fire_claim']['by']==r['fire_claim_by'] and j['last_dispatch']==bj['last_dispatch'] and r['scheduled_at']==j['last_dispatch']['scheduled_at']
assert r['other_sheet_data_unchanged'] and r['outside_write_masks_preserved'] and r['browser_tabs_preserved'] and r['lease_free']
for key in ['account_ids','pay_now_account_ids','business_id','spreadsheet_id','sheet_id','month_since','month_until','cron_job_id','cron_expression','h_source','payments_authorized','archived_account_ids','recurring_scope','balance_views']:assert c[key]==original[key],key
now=datetime.now().astimezone().isoformat();pending_status='pending_due_to_cron_no_manual_delivery'
with(H/'writer.lock').open('a')as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);p=H/'digital-trust-workbook-contract.json';assert load(p)==c;backup(p,'contract-pre-closure.json');c['previous_refresh_qualification']=c.get('latest_refresh_qualification');c['latest_refresh_qualification']=r
 old=c.get('pending_card_history',{});c['pending_card_history']={'status':'resolved_current_event_pending_ui_empty','account_ids':[],'pending_ui':[],'resolved_account_ids':r['renewed_d_ids'],'evidence':r['evidence'],'verified_at':r['verified_at'],'historical_blank_count':len(r['historical_blank_d']),'history_gaps_are_not_zero':True,'prior_evidence':old.get('evidence'),'next_step':'Existing next scheduled tick; new approved-scope collection and only new D events. Historical blanks remain qualified, not zero.'}
 c['pay_now_last_publication_report']=r['h_run_dir'];c['general_refresh_blocker']=None;c['next_run_at']=j['next_run_at']
 pending=c.get('pending_new_account_fields',{});pending['D_account_ids']=[i for i in pending.get('D_account_ids',[]) if i not in set(r['renewed_d_ids'])];pending['H_account_ids']=[i for i in pending.get('H_account_ids',[]) if i not in set(c['pay_now_account_ids'])];pending['resolution_evidence']=r['evidence'];pending['resolution_qualification']=f"{r['renewed_d_count']} current events independently verified in Paid card history; H all active line targets current. Historical evidence retains original timestamps and qualified blanks are not zero.";save(p,c)
ident='meta-manual-payments-cron-20261201T2102'
with(ROOT/'data/.meta-manual-inventory.lock').open('a')as lock:
 fcntl.flock(lock,fcntl.LOCK_EX);p=ROOT/'data/infra-inventory.json';inventory=load(p);backup(p,'inventory-pre-closure.json');entries=inventory.setdefault('runtime_artifacts',[]);assert not any(isinstance(x,dict)and x.get('id')==ident for x in entries)
 entry={'id':ident,'agent':'zeus','type':'scheduled_financial_refresh','status':r['status'],'scheduled_at':r['scheduled_at'],'updated_at':now,'evidence':r['evidence'],'report_infra_status':pending_status,'verification':{'accounts':r['accounts'],'fresh_metrics':r['fresh_metrics_count'],'fresh_h':r['fresh_h_count'],'renewed_d':r['renewed_d_count'],'pending_ui':0,'historical_blank_d':len(r['historical_blank_d']),'source_parity_cgij_ef_h_d':True,'other_sheet_data_unchanged':True,'other_sheets_count':r['other_sheets_count'],'browser_tabs_preserved':True,'lease_free':True,'payments':0,'billing_changes':0,'cron_changes':0}}
 entries.append(entry);save(p,inventory);assert [x for x in load(p)['runtime_artifacts']if isinstance(x,dict)and x.get('id')==ident]==[entry]
state=f"Refresh01dez21:02ET completed_validated: {r['accounts']} active accounts API; {r['fresh_h_count']} H Outstanding balance pixels+AX+ledger USD{r['h_usd']}; {r['renewed_d_count']} new D paid-card events resolved; pending_ui empty; {len(r['historical_blank_d'])} historical D blanks qualified across all active accounts; October invoices {r['invoice_pending']} USD{r['invoice_due_usd']}; {r['other_sheets_count']} other sheets and {r['browser_tabs_original_count']} browser tabs unchanged; no payments/billing."
next_step=f"Same job and active scope; next tick {j['next_run_at']}. Revalidate target surface and only new D events; archived accounts frozen. REPORT-INFRA pending due to this cron's no-manual-delivery restriction; do not duplicate business delivery."
q=subprocess.run(['python3',str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id','meta-manual-payments-digital-trust','--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente ativa, mesmo workbook e job','--state',state,'--next-step',next_step,'--source',r['evidence']],capture_output=True,text=True);assert q.returncode==0,q.stderr
assert next(x for x in load(ROOT/'data/agent-checkpoints.json')['checkpoints']if x.get('id')=='meta-manual-payments-digital-trust')['source']==r['evidence']
event={'at':now,'agent':'zeus','event':'meta_manual_payments_scheduled_refresh_completed','job_id':c['cron_job_id'],'scheduled_at':r['scheduled_at'],'status':r['status'],'evidence':r['evidence'],'accounts':r['accounts'],'fresh_h':r['fresh_h_count'],'renewed_d':r['renewed_d_ids'],'historical_blank_d':len(r['historical_blank_d']),'pending_ui':[],'other_sheet_data_unchanged':True,'lease_free':True,'payments':0,'billing_changes':0,'meta_writes':0,'cron_changes':0,'report_infra_status':pending_status}
with(ROOT/'logs/events-audit.jsonl').open('a+')as f:
 fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(event,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());f.seek(0);last=None
 for line in f:
  if line.strip():last=line
 assert json.loads(last)==event
save(B/'report-infra-pending.json',{'status':pending_status,'destination':'1498132022634483894','helper':str(ROOT/'scripts/send-report-infra-embed.sh'),'evidence':r['evidence'],'summary':state,'no_manual_message_sent':True})
closure={'status':'contract_inventory_checkpoint_audit_readback_pass','evidence':r['evidence'],'inventory_id':ident,'accounts':r['accounts'],'fresh_h':r['fresh_h_count'],'renewed_d':r['renewed_d_count'],'pending_ui':0,'report_infra_status':pending_status,'payments':0,'billing_changes':0,'cron_changes':0,'closed_at':now};save(B/'closure-state-readback.json',closure);print(json.dumps(closure))
