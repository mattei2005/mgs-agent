import json, os, sys, shutil, re
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal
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
from mgs_finance_continuity import account_rows, read_workbook
from mgs_automation_continuity import native_contract_hash
load=lambda p:json.loads(Path(p).read_text())
def save(name,obj):
 with (b/name).open('x') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
c=load(state/'digital-trust-workbook-contract.json'); c0=load(b/'contract-before.json')
for k in ('spreadsheet_id','business_id','sheet_id','recurring_scope','balance_views','account_ids','pay_now_account_ids','archived_account_ids','payments_authorized','month_since','month_until','h_source'):
 assert c[k]==c0[k],k
slot=datetime.fromisoformat(load(b/'job-before.json')['last_dispatch']['scheduled_at'])
j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==c['cron_job_id']); j0=load(b/'job-before.json')
assert j['fire_claim']['by']==j0['fire_claim']['by'] and j['last_dispatch']==j0['last_dispatch'] and datetime.fromisoformat(j['last_dispatch']['scheduled_at'])==slot
assert native_contract_hash(j)==native_contract_hash(j0)
assert datetime.fromisoformat(j['next_run_at'])>datetime.now().astimezone()
before=load(b/'workbook-before.json'); after=read_workbook(c,require_edit=True)
save('workbook-final-readback.json',after)
mp=lambda z:{s['properties']['sheetId']:s for s in z['sheets']}
prev,live=mp(before),mp(after); gid=c['sheet_id']; assert set(prev)==set(live)
frozen=set(live)-{gid}; assert set(c['recurring_scope']['frozen_sheet_ids'])<=frozen
assert {i for i in frozen if prev[i]!=live[i]}==set()
archived=set(c['archived_account_ids']); assert set(account_rows(live[c['recurring_scope']['archive_sheet_id']]))==archived
active=set(c['account_ids']); line=set(c['pay_now_account_ids']); old_rows=account_rows(prev[gid]); rows=account_rows(live[gid]);assert set(old_rows)==set(rows)==active
struct=load(b/'structural.json'); assert struct['status']=='snapshot_readback_pass' and struct['sheet_id']==gid and struct['currency']=='USD' and struct['totals_validated_columns']==list('FGHIJ') and struct['accounts']==len(active) and struct['pay_now_values_present']==len(line) and struct['all_account_billing_links_checked']
assert not any(struct[k] for k in ('google_write_calls','meta_calls','payments_executed','pending_new_h_rows'))
ph=lambda n:Path(load(b/n)['run_dir'])
met=ph('refresh_workbook-final.log'); plan=load(met/'plan.json'); mr=load(met/'receipt.json'); pending=plan['pending_ui']; assert mr['pending_ui']==pending and mr['full_grid_exact_readback'] and not (mr['meta_writes'] or mr['payment_actions'])
assert mr['status']=='updated_validated' and not pending
when=datetime.fromisoformat(mr['collected_at']); assert when>=slot
planned={p['id']:p for p in plan['planned']}; assert set(planned)==active and len(planned)==len(plan['planned'])
inv_dir=ph('refresh_september_invoices.log'); ir=load(inv_dir/'receipt.json'); inv=load(inv_dir/'invoice-collection.json'); il=load(state/'september-invoice-ledger.json'); assert ir['full_grid_readback'] and ir['prior_cells_preserved'] and not ir['payments_executed']; assert inv=={k:il[k] for k in inv} and inv['invoice_period']==c['invoice_current_period']
hdir=ph('prepare.log'); targets=load(hdir/'targets.json'); assert len(targets)==len(line) and {x['account_id'] for x in targets}==line
hl=load(state/'pc1-pay-now-ledger.json'); cards=load(state/'pc1-card-ledger.json')['accounts']
visual=load(hdir/'visual-verification.json'); pub=load(b/'h-publish.log'); assert pub['status']=='pay_now_updated_validated' and pub['full_grid_readback'] and not pub['payments_executed']
assert set(visual['verified_account_ids'])==set(visual['accounts_list_checks'])==set(hl['fresh_account_ids'])==line and not hl['preserved_account_ids'] and hl['run_dir']==str(hdir)
assert len([x for x in hdir.glob('*-receipt.json') if x.name.split('-')[0] in line])==len(line)
val=lambda cells,i:cells[i].get('userEnteredValue',{})
num=lambda cells,i:Decimal(str(val(cells,i)['numberValue']))
windows=set(); months=set(); historical_blanks=[]; groups=Counter(); due_list=[]
d_updates=load(b/'D/events-reconciled.json'); previous_pending={e['account_id'] for e in load(b/'refresh_workbook.log')['pending_ui']}; assert set(d_updates)==previous_pending<=active
for aid,e in d_updates.items():
 dpub=load(b/'D'/('published-'+aid+'.json')); assert dpub['status']=='pc1_proof_recorded_and_sheet_readback_pass' and dpub['account_id']==aid and dpub['latest_card']==cards[aid]['latest_card'] and e['read_at']==cards[aid]['read_at'] and not (dpub['meta_writes'] or dpub['payments_executed']); assert e['events']
 import hashlib
 assert all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==d for f,d in e['sha256'].items())
for aid,cells in rows.items():
 p=planned[aid]; prior=old_rows[aid]; h=hl['accounts'].get(aid); d=cards.get(aid,{})
 assert all(val(cells,i).get('stringValue')==p[k] for i,k in [(0,'name'),(1,'method'),(2,'default')]),('ABC',aid)
 assert cells[1].get('note')==prior[1].get('note'),('B note',aid)
 groups[p['method']]+=1; assert (p['method']=='Linha de crédito')==(aid in line)
 assert all(num(cells,i)==Decimal(p[k]) for i,k in [(6,'average_daily'),(8,'balance'),(9,'month_spend')]),('GIJ',aid)
 day=when.astimezone(ZoneInfo(p['timezone'])).date(); avg=p['average_period']; month=p['month_period']
 assert (avg['since'],avg['until'])==((day-timedelta(days=3)).isoformat(),(day-timedelta(days=1)).isoformat())
 assert (month['since'],month['until'])==(c['month_since'],min(c['month_until'],day.isoformat()))
 assert f"Média de {avg['since']} a {avg['until']}" in cells[6]['note'] and f"Gasto de {month['since']} a {month['until']}" in cells[9]['note']
 windows.add((avg['since'],avg['until'])); months.add((month['since'],month['until']))
 i=inv['by_account'].get(aid)
 if i:
  due=Decimal(i['due']); expected=i['invoice'] if due>0 and i['status']!='Paid' else None
  assert val(cells,4).get('stringValue')==expected and num(cells,5)==due and inv['collected_at'] in cells[5]['note'],('EF',aid)
  if expected:due_list.append(due)
 else:assert not val(cells,4) and val(cells,5)==({'numberValue':0} if aid in line else {}),('EF absent',aid)
 if aid not in d_updates: assert cells[3]==prior[3],('Historical D drift',aid)
 else: assert cells[3]!=prior[3] and str(b.resolve()/'D'/(aid+'-publish-input.json')) in cells[3]['note'],('D publication lineage',aid)
 if aid in line:
  assert h and num(cells,7)==Decimal(h['amount']) and h['source']==c['h_source'] and slot<=datetime.fromisoformat(h['read_at'])<=when
  assert h['run_dir']==str(hdir) if 'run_dir' in h else Path(h['receipt']).parent==hdir
  raw=load(h['receipt']); check=visual['accounts_list_checks'][aid]
  assert (raw['account_id'], raw['name'], Decimal(raw['amount']), raw['read_at'])==(aid,p['name'],num(cells,7),h['read_at'])
  assert check==dict(valid_billing_list=True,business_id=c['business_id'],row_account_id=aid,name=p['name'],balance_usd=raw['amount'],balance_label='Outstanding balance',authority_message_id='1570815017794674749')
  assert all(x in cells[7]['note'] for x in (aid,h['read_at'],h['source'],c['business_id']))
 else:assert not val(cells,7)
 last=d.get('latest_card')
 if val(cells,3):assert last and last['status']=='Paid' and num(cells,3)==Decimal(last['amount']) and all(x in cells[3]['note'] for x in (d['read_at'],last['date'],last['method'])),('D proof',aid)
 else:
  assert not last,('D blank conflicts with ledger',aid)
  historical_blanks.append({'account_id':aid,'name':p['name'],'reason':d.get('status','no_instrument_proof')})
assert dict(groups)==struct['groups'] and sum(due_list)==Decimal(inv['tab_total_usd']) and len(due_list)==inv['unpaid_in_current_tab']
assert sum(num(rows[aid],7) for aid in line)==Decimal(pub['sum_usd'])
assert plan['pending_ui']==[] and load(b/'pc1-close-readback.json')['browser_tab_identities_order_preserved']
assert set(load(b/'refresh_workbook.log')['pending_ui'])==set()
result=dict(status='updated_validated',source_key=f'native:zeus:{j["id"]}:{slot.strftime("%Y%m%dT%H%M")}',scheduled_at=slot.isoformat(),claim_owner=j['fire_claim']['by'],contract_hash=native_contract_hash(j),verified_at=datetime.now().astimezone().isoformat(),business_refresh_complete=True,accounts=len(active),groups=dict(groups),fresh_metrics_count=len(rows),fresh_h_count=len(line),pending_H_account_ids=[],pending_ui=pending,historical_blank_d=historical_blanks,average_periods=sorted(windows),month_periods=sorted(months),invoice_period=inv['invoice_period'],invoices_pending=len(due_list),invoice_due_usd=str(sum(due_list)),invoices_outside=inv['outside_current_tab'],archived_accounts_preserved=len(archived),untouched_tabs=len(frozen),other_sheet_data_unchanged=True,metrics_run=str(met),invoice_run=str(inv_dir),h_run=str(hdir),next_run_at=j['next_run_at'],payments_executed=0,billing_changes=0,cron_changes=0)
result['fresh_d_count']=len(d_updates); result['d_events_reconciled']=sum(len(v['events']) for v in d_updates.values())
result['totals_usd']={col:str(sum(num(cells,i) for cells in rows.values())) for col,i in [('G',6),('H',7),('I',8),('J',9)] if col!='H'}
result['totals_usd']['H']=pub['sum_usd']
save('financial-validation.json',result)
print({k:result[k] for k in ('status','accounts','fresh_metrics_count','fresh_h_count','invoice_period','invoices_pending','untouched_tabs')},'pending_H',0,'pending_D_events',len(pending))