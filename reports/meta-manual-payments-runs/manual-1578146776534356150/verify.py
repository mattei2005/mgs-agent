import copy, fcntl, json, os, re, shutil, subprocess, sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

os.umask(0o077)
B=Path(__file__).resolve().parent
ROOT=Path('/root/mgs-agent')
H=ROOT/'data/meta-manual-payments'
runtime=Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0,str(runtime))
from pm.environments import activate_dependencies
activate_dependencies(runtime)
sys.path.insert(0,str(ROOT/'scripts'))
import mgs_google_workspace_auth as g
sys.path.insert(0,'/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts')
from refresh_workbook import zone

def load(p): return json.loads(Path(p).read_text())
def save(name,obj):
    with (B/name).open('x') as f: json.dump(obj,f,ensure_ascii=False,indent=2)
def job(c): return next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==c['cron_job_id'])
def index(sheet):
    out={}
    for block in sheet.get('data',[]):
        for i,row in enumerate(block.get('rowData',[]),block.get('startRow',0)):
            vs=row.get('values',[])
            if vs and (m:=re.match(r'^ID da conta: (\d+)\b',vs[0].get('note',''))):
                assert m[1] not in out
                out[m[1]]=(i,vs)
    return out

def val(cell): return cell.get('userEnteredValue',{})
def num(cell): return Decimal(str(val(cell)['numberValue']))
def tabs(p): return [e.get('label','').split(' - Memory usage')[0] for e in load(p)['elements'] if e['role']=='TabItem' and e.get('bounds',[0,9999])[1]<50]

c=load(H/'digital-trust-workbook-contract.json')
assert c==load(B/'contract-before.json'),'contract_drift'
j=job(c); j0=load(B/'job-before.json')
assert not j.get('fire_claim') and j['enabled'] and all(j[k]==j0[k] for k in ('last_dispatch','schedule','timezone','next_run_at'))
assert datetime.fromisoformat(j['next_run_at'])>datetime.now().astimezone()
req=load(B/'request.json'); assert req['prior_scheduled_at']==j['last_dispatch']['scheduled_at']
api_dir=Path(load(B/'api-final-retry.log')['run_dir']); p=load(api_dir/'plan.json'); api=load(api_dir/'receipt.json')
assert api['status']=='updated_validated' and api['full_grid_exact_readback'] and not api['pending_ui'] and api['meta_writes']==api['payment_actions']==0
struct=load(B/'structural-validation.log'); assert struct['status']=='snapshot_readback_pass' and struct['accounts']==api['accounts']==len(c['account_ids'])
invdir=Path(load(B/'invoices.log')['run_dir']); inv=load(invdir/'invoice-collection.json')
assert inv==load(H/'september-invoice-ledger.json') and inv['invoice_period']==c['invoice_current_period']
hd=B/'h'; hp=load(B/'h-publish.log'); hv=load(hd/'visual-verification.json'); dv=load(B/'visual/d-verified.json'); d_ids=set(dv)
assert d_ids=={x['account_id'] for x in load(B/'api.log')['pending_ui']}
assert hp['full_grid_readback'] and hp['payments_executed']==0 and set(hv['verified_account_ids'])==set(c['pay_now_account_ids']) and hp['accounts']==len(c['pay_now_account_ids'])
assert not load(B/'final-surface/probe.log'.replace('probe.log','surface.json')).get('error')
orig_tabs=tabs(B/'surface-elements.json'); assert orig_tabs and orig_tabs==tabs(B/'final-surface/surface-elements.json')
lease=json.loads(subprocess.run([sys.executable,str(ROOT/'scripts/mgs-pc1-computer-use-lock.py'),'status'],check=True,capture_output=True,text=True).stdout); assert not lease['locked']
with (H/'writer.lock').open('a') as l:
    fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB)
    g.load_env(); assert all(os.getenv(k)=='service_account' for k in ('ARES_DRIVE_AUTH_MODE','MGS_DRIVE_AUTH_PRIMARY','MGS_GOOGLE_SHEETS_AUTH_MODE','MGS_META_APP_ROLES_GOOGLE_AUTH_MODE'))
    sa=g.load_service_account(); assert sa['project_id']=='mgs-core-prod' and sa['client_email']=='mgsagent@mgs-core-prod.iam.gserviceaccount.com'
    token=g.service_account_access_token(); code,w=g.api_json('GET','https://sheets.googleapis.com/v4/spreadsheets/'+c['spreadsheet_id']+'?includeGridData=true',token,quota_project='mgs-core-prod'); assert code==200
    save('full-workbook-readback.json',w)
    hl=load(H/'pc1-pay-now-ledger.json')['accounts']; dl=load(H/'pc1-card-ledger.json')['accounts']
old={s['properties']['sheetId']:s for s in load(B/'workbook-before.json')['sheets']}
new={s['properties']['sheetId']:s for s in w['sheets']}; sid=c['sheet_id']
assert set(old)==set(new)
assert all(old[k]==new[k] for k in old if k!=sid),'other_sheet_data_changed'
a=index(new[sid]); b=index(old[sid]); assert set(a)==set(b)==set(c['account_ids'])=={x['id'] for x in p['planned']}
assert all(a[k][0]==b[k][0] for k in a),'active_rows_reordered'
assert val(new[sid]['data'][0]['rowData'][0]['values'][7])=={'stringValue':c['pay_now_column']}
blanks=[]; h_times=[]
for row in p['planned']:
    k=row['id']; ri,vs=a[k]; oldvs=b[k][1]
    assert [val(vs[i]).get('stringValue','') for i in range(3)]==[row['name'],row['method'],row['default']],k
    for i,f in ((6,'average_daily'),(8,'balance'),(9,'month_spend')):
        assert num(vs[i])==Decimal(row[f]) and p['collected_at'] in vs[i]['note'] and row['timezone'] in vs[i]['note'],(k,f)
    today=datetime.fromisoformat(p['collected_at']).astimezone(zone(row['timezone'])).date()
    assert row['average_period']=={'since':str(today-timedelta(days=3)),'until':str(today-timedelta(days=1))}
    assert row['month_period']=={'since':c['month_since'],'until':str(min(today,date.fromisoformat(c['month_until'])))}
    iv=inv['by_account'].get(k)
    assert vs[4:6]==oldvs[4:6],'continuation_changed_invoice_'+k
    if iv:
        expected=iv['invoice'] if Decimal(iv['due'])>0 and iv['status']!='Paid' else None
        assert val(vs[4]).get('stringValue')==expected and num(vs[5])==Decimal(iv['due']),k
    else:
        assert not val(vs[4]) and val(vs[5])==({'numberValue':0} if row['method']=='Linha de crédito' else {}),k
    if k in c['pay_now_account_ids']:
        h=hl[k]; rr=load(hd/(k+'-receipt.json')); v=hv['accounts_list_checks'][k]
        assert Path(h['receipt'])==hd/(k+'-receipt.json') and h['read_at']==rr['read_at'] and h['source']==c['h_source']
        assert h['read_at'] in vs[7]['note'] and h['source'] in vs[7]['note'] and num(vs[7])==Decimal(h['amount'])==Decimal(rr['amount'])==Decimal(v['balance_usd']),k
        h_times.append(h['read_at'])
    else: assert vs[7]==oldvs[7],k
    d=dl.get(k,{})
    if val(vs[3]):
        lc=d['latest_card']; assert lc['status']=='Paid' and num(vs[3])==Decimal(lc['amount']) and all(x in vs[3]['note'] for x in (d['read_at'],lc['date'],lc['method'])),k
    else:
        assert not d.get('latest_card'),k
        blanks.append({'name':row['name'],'account_id':k,'status':d.get('status','no_historical_instrument_proof')})
    if k in d_ids:
        assert d['receipt']==dv[k]['receipt'] and all(d['latest_card'][f]==dv[k][f] for f in ('date','method','status')),k
        assert Decimal(d['latest_card']['amount'])==Decimal(dv[k]['amount'])
        rr=load(B/f'd-{k}-publish.log'); assert rr['status']=='pc1_proof_recorded_and_sheet_readback_pass' and rr['payments_executed']==rr['meta_writes']==0
    else: assert vs[3]==oldvs[3],k

def authored(sh):
    sh=copy.deepcopy(sh); ar={v[0] for v in a.values()}; dr={a[k][0] for k in d_ids}; hr={a[k][0] for k in c['pay_now_account_ids']}
    for block in sh['data']:
        for i,row in enumerate(block.get('rowData',[]),block.get('startRow',0)):
            for col,cell in enumerate(row.get('values',[]),block.get('startColumn',0)):
                fields={'effectiveValue','formattedValue','effectiveFormat'}
                if i in ar and col==2:fields.add('userEnteredValue')
                if (i in ar or i==0) and col in (6,8,9):fields|={'userEnteredValue','note'}
                if (i in hr and col==7) or (i in dr and col==3):fields|={'userEnteredValue','note','userEnteredFormat'}
                for f in fields:cell.pop(f,None)
    return sh
assert authored(old[sid])==authored(new[sid]),'unexpected_authored_change'
r={'status':'completed_validated','business_refresh_complete':True,'execution_mode':'manual_continuation','source_message_id':req['source_message_id'],'requested_at':req['requested_at'],'recovered_scheduled_at':req['prior_scheduled_at'],'verified_at':datetime.now().astimezone().isoformat(),'evidence':str(B/'financial-validation.json'),'accounts':len(a),'groups':struct['groups'],'fresh_metrics_count':len(a),'api_run_dir':str(api_dir),'api_collected_at':p['collected_at'],'invoice_run_dir':str(invdir),'invoice_collected_at':inv['collected_at'],'invoice_period':inv['invoice_period'],'invoice_pending':inv['unpaid_in_current_tab'],'invoice_due_usd':inv['tab_total_usd'],'invoice_outside':inv['outside_current_tab'],'fresh_h_count':len(h_times),'h_run_dir':str(hd),'h_source':c['h_source'],'h_usd':hp['sum_usd'],'h_times':sorted(h_times),'renewed_d_ids':sorted(d_ids),'renewed_d_count':len(d_ids),'historical_blank_d':blanks,'pending_ui':[],'source_parity_cgij':True,'invoice_source_to_live_sheet_exact':True,'h_ledger_to_live_sheet_exact':True,'d_ledger_to_live_sheet_exact':True,'other_sheet_data_unchanged':True,'other_sheets_count':len(new)-1,'outside_write_masks_preserved':True,'browser_tabs_preserved':True,'browser_tabs_count':len(orig_tabs),'lease_free':True,'payments_executed':0,'meta_writes':0,'billing_changes':0,'cron_changed':False,'next_run_at':j['next_run_at'],'report_infra_status':'pending','average_periods':sorted({(x['average_period']['since'],x['average_period']['until']) for x in p['planned']}),'month_periods':sorted({(x['month_period']['since'],x['month_period']['until']) for x in p['planned']})}
save('financial-validation.json',r)
print(json.dumps({k:v for k,v in r.items() if k not in ('h_times','renewed_d_ids')},ensure_ascii=False))
