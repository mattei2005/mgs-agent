import json, os, sys, re, hashlib, shutil, subprocess
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from collections import Counter
os.umask(0o077)
b=Path(__file__).parent
base=Path('/root/mgs-agent')
state=base/'data/meta-manual-payments'
repo=Path(shutil.which('hermes')).resolve().parents[2]
sys.path[:0]=[str(repo),str(base/'scripts')]
from pm.environments import activate_dependencies
activate_dependencies(repo)
from mgs_finance_continuity import account_rows,read_workbook
load=lambda p:json.loads(Path(p).read_text())
contract=load(state/'digital-trust-workbook-contract.json'); old=load(b/'contract-before.json')
for k in ('spreadsheet_id','business_id','sheet_id','recurring_scope','balance_views','account_ids','pay_now_account_ids','archived_account_ids','payments_authorized','month_since','month_until','h_source'):
 assert old[k]==contract[k], k
gid=contract['sheet_id']; active=set(contract['account_ids']); line=set(contract['pay_now_account_ids']); archived=set(contract['archived_account_ids']); slot=datetime.fromisoformat('2026-12-24T14:02:00-05:00')
j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==contract['cron_job_id']); j0=load(b/'job-before.json')
assert j['fire_claim']['by']==j0['fire_claim']['by'] and j['last_dispatch']==j0['last_dispatch'] and datetime.fromisoformat(j['last_dispatch']['scheduled_at'])==slot
assert j['enabled'] and j['schedule']==j0['schedule'] and j['deliver']==j0['deliver'] and j['timezone']==j0['timezone']; assert datetime.fromisoformat(j['next_run_at'])>datetime.now().astimezone()
struct=load(b/'structural-final.json'); assert struct['status']=='snapshot_readback_pass' and struct['sheet_id']==gid and struct['currency']=='USD' and struct['totals_validated_columns']==list('FGHIJ') and struct['accounts']==len(active) and struct['pay_now_values_present']==len(line) and struct['all_account_billing_links_checked']
assert not any(struct[k] for k in ('google_write_calls','meta_calls','payments_executed','pending_new_h_rows'))
snapshot=read_workbook(contract,require_edit=True)
with (b/'workbook-final.json').open('x') as f:json.dump(snapshot,f,ensure_ascii=False)
old_book=load(b/'workbook-before.json'); mapping=lambda z:{s['properties']['sheetId']:s for s in z['sheets']}
prev,live=mapping(old_book),mapping(snapshot); assert set(prev)==set(live)
frozen=set(live)-{gid}; assert set(contract['recurring_scope']['frozen_sheet_ids'])<=frozen
untouched=[i for i in frozen if live[i]==prev[i]]
assert set(untouched)==frozen, ('frozen data drift',sorted(frozen-set(untouched)))
assert set(account_rows(live[contract['recurring_scope']['archive_sheet_id']]))==archived
rows=account_rows(live[gid]); prior=account_rows(prev[gid]); assert set(rows)==set(prior)==active
ph=lambda f:Path(load(b/f)['run_dir'])
met=ph('api-final.log'); plan=load(met/'plan.json'); mr=load(met/'receipt.json'); assert mr['status']=='updated_validated' and mr['pending_ui']==plan['pending_ui']==[] and mr['full_grid_exact_readback'] and not (mr['meta_writes'] or mr['payment_actions'])
when=datetime.fromisoformat(mr['collected_at']); assert when>=slot
planned={p['id']:p for p in plan['planned']}; assert set(planned)==active and len(plan['planned'])==len(active)
inv_dir=ph('refresh_september_invoices.log'); ir=load(inv_dir/'receipt.json'); inv=load(inv_dir/'invoice-collection.json'); il=load(state/'september-invoice-ledger.json'); assert ir['full_grid_readback'] and ir['prior_cells_preserved'] and not ir['payments_executed']; assert inv=={k:il[k] for k in inv} and inv['invoice_period']==contract['invoice_current_period']
hdir=ph('h-published.log'); hp=load(b/'h-published.log'); hl=load(state/'pc1-pay-now-ledger.json'); vm=load(hdir/'visual-verification.json'); assert hp['status']=='pay_now_updated_validated' and hp['full_grid_readback'] and not hp['payments_executed'] and hl['run_dir']==str(hdir)
assert set(hl['fresh_account_ids'])==set(hl['accounts'])==set(vm['verified_account_ids'])==set(vm['accounts_list_checks'])==line
assert all(load(s)['cleanup_ok'] and load(s)['lease_free'] for s in hdir.glob('batch-*-status.json')) and load(b/'first-h-cleanup.json')['original_tabs_equal']
assert load(b/'first-h-cleanup.json')['observation']['accounts']
pc1=json.loads(subprocess.check_output([str(base/'scripts/mgs-pc1-computer-use-lock.py'),'status'],text=True)); assert pc1.get('locked') is False
cards=load(state/'pc1-card-ledger.json')['accounts']
val=lambda cells,i:cells[i].get('userEnteredValue',{})
num=lambda cells,i:Decimal(str(val(cells,i)['numberValue']))
blanks=[]; windows=set(); months=set(); times=[]; groups=Counter(); inv_due=[]
for aid, cells in rows.items():
 p=planned[aid]; card=cards.get(aid,{}); hp0=hl['accounts'].get(aid)
 assert all(val(cells,i).get('stringValue')==p[k] for i,k in [(0,'name'),(1,'method'),(2,'default')]), ('ABC',aid)
 assert cells[1].get('note')==prior[aid][1].get('note'), ('B note',aid)
 groups[p['method']]+=1; assert (p['method']=='Linha de crédito')==(aid in line)
 assert all(num(cells,i)==Decimal(p[k]) for i,k in [(6,'average_daily'),(8,'balance'),(9,'month_spend')]), ('GIJ',aid)
 day=when.astimezone(ZoneInfo(p['timezone'])).date(); avg=p['average_period']; monthly=p['month_period']; assert (avg['since'],avg['until'])==((day-timedelta(days=3)).isoformat(),(day-timedelta(days=1)).isoformat())
 assert (monthly['since'],monthly['until'])==(contract['month_since'],min(contract['month_until'],day.isoformat()))
 assert f"Média de {avg['since']} a {avg['until']}" in cells[6]['note'] and f"Gasto de {monthly['since']} a {monthly['until']}" in cells[9]['note']
 windows.add((avg['since'],avg['until'])); months.add((monthly['since'],monthly['until']))
 i=inv['by_account'].get(aid)
 if i:
  due=Decimal(i['due']); expected=i['invoice'] if due>0 and i['status']!='Paid' else None
  assert val(cells,4).get('stringValue')==expected and num(cells,5)==due and inv['collected_at'] in cells[5]['note'], ('EF',aid)
  if expected:inv_due.append(due)
 else:
  assert not val(cells,4) and val(cells,5)==({'numberValue':0} if aid in line else {}), ('EF absent',aid)
 if aid in line:
  checked=vm['accounts_list_checks'][aid]; receipt=load(hdir/(aid+'-receipt.json'))
  assert checked['row_account_id']==aid and checked['name']==p['name'] and checked['authority_message_id']=='1570815017794674749' and checked['balance_label']=='Outstanding balance' and checked['valid_billing_list']
  assert checked['business_id']==receipt['business_id']==contract['business_id'] and receipt['read_at']==hp0['read_at']; t=datetime.fromisoformat(receipt['read_at']); assert slot<=t<=when; times.append(t)
  assert num(cells,7)==Decimal(hp0['amount'])==Decimal(receipt['amount'])==Decimal(checked['balance_usd']) and hp0['source']==receipt['source']==contract['h_source']
  assert all(x in cells[7]['note'] for x in (aid,hp0['read_at'],hp0['source'],contract['business_id']))
  for fn,digest in vm['artifact_sha256'][aid].items():assert hashlib.sha256((hdir/fn).read_bytes()).hexdigest()==digest
 else:assert not val(cells,7) and hp0 is None
 last=card.get('latest_card'); assert val(cells,3)==val(prior[aid],3) and cells[3].get('note')==prior[aid][3].get('note'), ('D changed',aid)
 if val(cells,3):
  assert last and last['status']=='Paid' and num(cells,3)==Decimal(last['amount']) and all(x in cells[3]['note'] for x in (card['read_at'],last['date'],last['method'])), ('D proof',aid)
 else:
  assert not last, ('D blank conflicts with ledger',aid)
  blanks.append({'name':p['name'],'account_id':aid,'reason':card.get('status','no_instrument_proof')})
assert dict(groups)==struct['groups'] and sum(inv_due)==Decimal(inv['tab_total_usd']) and len(inv_due)==inv['unpaid_in_current_tab']
result=dict(status='validated_native_refresh',scheduled_at=slot.isoformat(),source_key=f'native:zeus:{j["id"]}:20261224T1402',verified_at=datetime.now().astimezone().isoformat(),business_refresh_complete=True,accounts=len(active),groups=dict(groups),fresh_metrics_count=len(rows),fresh_h_count=len(line),h_sum_usd=hp['sum_usd'],h_earliest=min(times).isoformat(),h_latest=max(times).isoformat(),pending_ui=[],historical_blank_d=blanks,average_periods=sorted(windows),month_periods=sorted(months),invoice_period=inv['invoice_period'],invoices_pending=len(inv_due),invoice_due_usd=str(sum(inv_due)),invoices_outside=inv['outside_current_tab'],archived_accounts_preserved=len(archived),untouched_tabs=len(frozen),other_sheet_data_unchanged=True,pc1_lease_free=True,metrics_run=str(met),invoice_run=str(inv_dir),h_run=str(hdir),next_run_at=j['next_run_at'],payments_executed=0,billing_changes=0,cron_changes=0)
with (b/'financial-validation.json').open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps(result,ensure_ascii=False))
