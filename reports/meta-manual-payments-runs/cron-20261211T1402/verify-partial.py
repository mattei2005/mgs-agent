import fcntl,json,os,re,shutil,sys
from datetime import datetime,date,timedelta
from decimal import Decimal
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent; ROOT=Path('/root/mgs-agent'); D=ROOT/'data/meta-manual-payments'; R=Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0,str(R)); from pm.environments import activate_dependencies
activate_dependencies(R); sys.path.insert(0,str(ROOT/'scripts'))
from mgs_finance_continuity import read_workbook, native_contract_hash
sys.path.insert(0,'/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts'); from refresh_workbook import zone

def load(p): return json.loads(Path(p).read_text())
def save(p,v):
    with p.open('x') as f: json.dump(v,f,ensure_ascii=False,indent=2)

def index(s):
    rows={}
    for grid in s.get('data',[]):
        for r in grid.get('rowData',[]):
            vs=r.get('values',[])
            if vs and (m:=re.match(r'^ID da conta: (\d+)\b',vs[0].get('note',''))):
                assert m[1] not in rows
                rows[m[1]]=vs
    return rows

def val(cell):return cell.get('userEnteredValue',{})
def num(cell):return Decimal(str(val(cell)['numberValue']))
c=load(D/'digital-trust-workbook-contract.json'); orig=load(B/'contract-before.json'); j0=load(B/'job-before.json'); j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==j0['id']); slot=j['last_dispatch']['scheduled_at']
assert j['last_dispatch']==j0['last_dispatch'] and j['state']=='paused' and not j.get('enabled') and not j.get('fire_claim') and native_contract_hash(j)==native_contract_hash(j0)
for k in ('account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views','sheet_id','spreadsheet_id','month_since','month_until','payments_authorized','h_source'): assert c[k]==orig[k],k
sid=c['sheet_id']; ids=set(c['account_ids']); hids=set(c['pay_now_account_ids']); arc=c['recurring_scope']['archive_sheet_id']
ap=load(B/'api-publish-attempt2.log'); p=Path(ap['run_dir']); plan=load(p/'plan.json'); ar=load(p/'receipt.json'); f=load(B/'funding.log'); invp=load(B/'invoices.log'); invoices=load(Path(invp['run_dir'])/'invoice-collection.json'); manifestdir=Path(load(B/'h_prepare.log')['run_dir']); manifest=load(manifestdir/'visual-verification.json'); fresh=set(manifest['verified_account_ids'])
assert ap['status']==ar['status']=='updated_partial_missing_meta_balance' and ar['full_grid_exact_readback'] and ar['meta_writes']==ar['payment_actions']==0 and not ar['pending_ui'] and not plan['pending_ui']; assert f['status']=='regroup_validated' and not f['changes'] and invp['full_grid_readback'] and invoices==load(D/'september-invoice-ledger.json')
assert fresh==set(manifest['accounts_list_checks']) and fresh<hids
capture_ids={p.name.split('-receipt')[0] for p in manifestdir.glob('*-receipt.json')}; cleanup=list(manifestdir.glob('owned-tab-cleanup-*.json')); assert fresh==capture_ids and len(cleanup)==3 and all(load(p)=={'closed_only_own_tab':True,'preserved_count':7} for p in cleanup)
assert not list(manifestdir.glob('publication-receipt-*.json'))
with (D/'writer.lock').open('r') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
    live=read_workbook(c)
    saves=load(B/'workbook-before.json')
    old={s['properties']['sheetId']:s for s in saves['sheets']}; new={s['properties']['sheetId']:s for s in live['sheets']}; assert set(old)==set(new)
    preserve=[k for k in old if k!=sid]; assert all(old[k]==new[k] for k in preserve),('other_tabs_changed',[k for k in preserve if old[k]!=new[k]])
    assert {1293802358,271321738}<=set(preserve) and sum(new[k]['properties']['title']=='Sheet1' for k in preserve)==1
    assert set(index(new[arc]))==set(c['archived_account_ids'])
    a=index(new[sid]); before=index(old[sid]); assert set(a)==set(before)==ids=={r['id'] for r in plan['planned']}
    gaps=[]; blanks=[]; averages=set(); time_month=set()
    for r in plan['planned']:
        aid=r['id']; cells=a[aid]; prev=before[aid]
        assert [val(cells[i]).get('stringValue','') for i in range(3)]==[r['name'],r['method'],r['default']],aid
        assert cells[:2]==prev[:2],aid
        for field,col in (('average_daily',6),('balance',8),('month_spend',9)):
            if r[field] is None:
                assert field=='balance' and cells[col]==prev[col],aid; gaps.append({'id':aid,'name':r['name']}); continue
            assert num(cells[col])==Decimal(r[field]) and plan['collected_at'] in cells[col]['note'] and r['timezone'] in cells[col]['note'],(aid,field)
        today=datetime.fromisoformat(plan['collected_at']).astimezone(zone(r['timezone'])).date(); avg=(str(today-timedelta(days=3)),str(today-timedelta(days=1))); month=(c['month_since'],str(min(today,date.fromisoformat(c['month_until']))))
        assert tuple(r['average_period'][k] for k in ('since','until'))==avg and tuple(r['month_period'][k] for k in ('since','until'))==month; averages.add(avg); time_month.add(month)
        v=invoices['by_account'].get(aid)
        if v:
            expected=v['invoice'] if Decimal(v['due'])>0 and v['status']!='Paid' else None
            assert val(cells[4]).get('stringValue')==expected and num(cells[5])==Decimal(v['due']) and invoices['collected_at'] in cells[5]['note'],aid
        else: assert not val(cells[4]) and val(cells[5])==({'numberValue':0} if r['method']=='Linha de crédito' else {}),aid
        assert cells[3]==prev[3] and cells[7]==prev[7],aid
        if not val(cells[3]):blanks.append(aid)
    assert {r['id'] for r in gaps}=={r['account_id'] for r in load(B/'api-balance-narrow.json')['missing_batch_balance'] if not (r['direct_balance_present'] or r['narrow_balance_present'])}
    save(B/'partial-workbook-readback.json',live)
struct=load(B/'partial-structural-validation.log'); assert struct['status']=='snapshot_readback_pass' and struct['accounts']==len(ids)
lease=load(B/'partial-final-lease.json'); assert lease['ok'] and not lease['locked']
receipt={'status':'blocked_native_scheduler_paused_partial_readback_verified','business_refresh_complete':False,'scheduled_at':slot,'verified_at':datetime.now().astimezone().isoformat(),'native_contract_hash':native_contract_hash(j),'native_job_state':j['state'],'job_disabled_readback':not j['enabled'],'next_run_at_in_job_not_promised':j['next_run_at'],'cause':'gateway_disconnected_unverified_native_admission','accounts':len(ids),'fresh_default_average_month_count':len(ids),'fresh_i_count':len(ids)-len(gaps),'i_gaps':gaps,'confirmed_h_not_published':sorted(fresh),'h_missing_collection':sorted(hids-fresh),'fresh_h_published_count':0,'h_preserved_count':len(hids),'d_history_pending_ui':[],'d_blanks_preserved_count':len(blanks),'groups':struct['groups'],'invoice_period':invoices['invoice_period'],'invoice_pending':invoices['unpaid_in_current_tab'],'invoice_due_usd':invoices['tab_total_usd'],'invoice_outside':invoices['outside_current_tab'],'average_periods':sorted(averages),'month_periods':sorted(time_month),'non_target_tabs_exact':len(preserve),'archive_ids_exact':len(c['archived_account_ids']),'lease_free':True,'payments':0,'meta_writes':0,'billing_changes':0,'api_plan':str(p/'plan.json'),'h_manifest':str(manifestdir/'visual-verification.json'),'next_step':'Reconciliar pausa nativa sem reativar pelo tick. No mesmo escopo, continuar apenas H faltantes, histórico D se houver evento novo e I da conta sem balance; não repetir invoices/métricas já publicadas salvo exigência da reconciliação final, não reutilizar hora antiga como nova.'}
save(B/'partial-validation.json',receipt)
print(json.dumps({k:v for k,v in receipt.items() if k not in ('confirmed_h_not_published','h_missing_collection','api_plan','h_manifest','native_contract_hash')},ensure_ascii=False))
