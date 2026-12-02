import os,sys,shutil,json,fcntl,subprocess
from pathlib import Path
from datetime import datetime
from decimal import Decimal
os.umask(0o077)
B=Path(__file__).parent;ROOT=Path('/root/mgs-agent');H=ROOT/'data/meta-manual-payments'
R=Path(shutil.which('hermes')).resolve().parents[2];sys.path.insert(0,str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
sys.path.insert(0,str(ROOT/'scripts'));import mgs_google_workspace_auth as g
import requests
c=json.loads((H/'digital-trust-workbook-contract.json').read_text());g.load_env();obj=g._op_item_json(c['meta_token_item_id'],'MGS Conteúdo');token=next(f['value']for label in ['credential','token']for f in obj.get('fields',[])if f.get('value')and(f.get('id','').lower()==label or f.get('label','').lower()==label))
def save(name,d):
 with(B/name).open('x')as f:json.dump(d,f,ensure_ascii=False,indent=2)
def graph(path,params):
 try:r=requests.get('https://graph.facebook.com/v26.0/'+path,params={**params,'access_token':token},timeout=60)
 except requests.RequestException as e:raise RuntimeError('meta_transport_'+type(e).__name__)from None
 d=r.json();assert r.status_code==200 and'error'not in d,'meta_read_failed';return d
assert graph('me',{'fields':'id'})['id']==c['meta_actor_id']
params={'fields':'id,invoice_id,ad_account_ids,currency,amount,amount_due,payment_status,invoice_date,billing_period,due_date','limit':100};invoices=[];pages=0
while True:
 d=graph(c['business_id']+'/business_invoices',params);invoices+=d.get('data',[]);pages+=1
 if not d.get('paging',{}).get('next'):break
 params['after']=d['paging']['cursors']['after'];assert pages<100
assert len(invoices)==len({x['id']for x in invoices})
# Persist only safe invoice index attributes; no protected invoice IDs/download URLs.
rows=[{k:x[k]for k in ['invoice_id','ad_account_ids','currency','amount','amount_due','payment_status','invoice_date','billing_period','due_date']if k in x}for x in invoices];save('invoice-index-diagnostic.json',{'collected_at':datetime.now().astimezone().isoformat(),'pages':pages,'invoices':rows})
month=datetime.now().astimezone().strftime('%Y-%m-01');selected=max(x['billing_period']for x in rows if x.get('billing_period','')<month)
older=[x for x in rows if x.get('billing_period','')<selected and Decimal(x.get('amount_due',{}).get('amount_in_hundredths','0'))>0];active=[x for x in older if set(x.get('ad_account_ids',[]))&set(c['account_ids'])]
assert older
summary={'status':'blocked_decision','reason':'older_open_invoices_require_reconciliation_before_period_roll','selected_generated_period':selected,'current_published_period':c['invoice_current_period'],'older_open_invoice_count':len(older),'older_open_active_invoice_count':len(active),'older_open_active_usd':str(sum((Decimal(x['amount_due']['amount_in_hundredths'])/100 for x in active),Decimal(0))),'older_open_periods':sorted({x['billing_period']for x in older}),'generated_selected_invoice_count':sum(x.get('billing_period')==selected for x in rows),'accounts':len(c['account_ids']),'fresh_metrics_count':0,'fresh_h_count':0,'invoices_updated':False,'payments_executed':0,'billing_changes':0,'meta_writes':0,'scheduled_at':json.loads((B/'job-before.json').read_text())['last_dispatch']['scheduled_at'],'evidence':str(B/'blocked-validation.json'),'verified_at':datetime.now().astimezone().isoformat(),'report_infra_status':'pending_due_to_cron_no_manual_delivery'}
with(H/'writer.lock').open('a')as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);gt=g.service_account_access_token();st,after=g.api_json('GET','https://sheets.googleapis.com/v4/spreadsheets/'+c['spreadsheet_id']+'?includeGridData=true',gt,quota_project='mgs-core-prod');assert st==200;save('blocked-workbook-readback.json',after)
 before=json.loads((B/'workbook-before.json').read_text());summary['all_workbook_data_unchanged']=before==after
 aa={s['properties']['sheetId']:s for s in after['sheets']};bb={s['properties']['sheetId']:s for s in before['sheets']};assert set(aa)==set(bb)
 summary['other_sheet_data_unchanged']=all(aa[k]==bb[k]for k in aa if k!=c['sheet_id']);summary['active_sheet_unchanged']=aa[c['sheet_id']]==bb[c['sheet_id']];assert summary['other_sheet_data_unchanged'] and summary['active_sheet_unchanged'],'workbook_diff_needs_reconciliation'
lease=json.loads(subprocess.run([sys.executable,str(ROOT/'scripts/mgs-pc1-computer-use-lock.py'),'status'],capture_output=True,text=True,check=True).stdout);summary['lease_free']=not lease['locked'];assert summary['lease_free']
save('blocked-validation.json',summary);print(json.dumps(summary,ensure_ascii=False))
