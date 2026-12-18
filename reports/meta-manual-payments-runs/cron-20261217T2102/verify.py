import copy, fcntl, json, os, re, shutil, subprocess, sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent; ROOT=Path('/root/mgs-agent'); H=ROOT/'data/meta-manual-payments'; R=Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0,str(R)); from pm.environments import activate_dependencies
activate_dependencies(R); sys.path.insert(0,str(ROOT/'scripts')); import mgs_google_workspace_auth as g
sys.path.insert(0,'/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts'); from refresh_workbook import zone
load=lambda p: json.loads(Path(p).read_text())
def save(name,v):
    with (B/name).open('x') as f: json.dump(v,f,ensure_ascii=False,indent=2)
def index(sheet):
    out={}
    for block in sheet.get('data',[]):
        for ix,row in enumerate(block.get('rowData',[]),block.get('startRow',0)):
            vs=row.get('values',[])
            if vs and (m:=re.match(r'^ID da conta: (\d+)\b',vs[0].get('note',''))):
                assert m[1] not in out; out[m[1]]=(ix,vs)
    return out
def val(v):return v.get('userEnteredValue',{})
def money(v):return Decimal(str(val(v)['numberValue']))
def tabs(p):return [x['label'].split(' - Memory usage')[0] for x in load(p)['elements'] if x.get('role')=='TabItem' and (x.get('bounds') or [0,999])[1]<50]
C=load(H/'digital-trust-workbook-contract.json'); C0=load(B/'contract-before.json'); J0=load(B/'job-before.json')
J=next(j for j in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if j['id']==C['cron_job_id'])
assert J['enabled'] and J['fire_claim']['by']==J0['fire_claim']['by'] and all(J[k]==J0[k] for k in ('last_dispatch','schedule','timezone','next_run_at','deliver','origin','prompt'))
slot=J['last_dispatch']['scheduled_at']; assert datetime.fromisoformat(J['next_run_at'])>datetime.now().astimezone()
for k in ('recurring_scope','account_ids','archived_account_ids','pay_now_account_ids','balance_views','sheet_id','spreadsheet_id','month_since','month_until','payments_authorized','h_source'):assert C[k]==C0[k],k
F=load(B/'funding.log'); assert F['status']=='regroup_validated' and F['meta_writes']==F['payments_executed']==0
I=load(B/'invoices.log'); inv=load(Path(I['run_dir'])/'invoice-collection.json'); assert I['full_grid_readback'] and I['payments_executed']==0 and inv==load(H/'september-invoice-ledger.json') and inv['invoice_period']==C['invoice_current_period']
P=Path(load(B/'api-final.log')['run_dir']); api=load(P/'receipt.json'); plan=load(P/'plan.json'); assert api['full_grid_exact_readback'] and api['status']=='updated_validated' and not api['pending_ui'] and not plan['pending_ui'] and api['meta_writes']==api['payment_actions']==0
S=load(B/'structural-validation.log'); assert S['status']=='snapshot_readback_pass' and S['accounts']==F['accounts']==I['accounts']==api['accounts']==len(C['account_ids'])
HD=Path(load(B/'h_prepare.log')['run_dir']); hp=load(B/'h-publish.log'); hv=load(HD/'visual-verification.json'); fresh_h=set(hv['verified_account_ids']); h_pending=set(C['pay_now_account_ids'])-fresh_h; assert hp['full_grid_readback'] and not hp['payments_executed'] and hp['status']=='pay_now_updated_validated' and hp['target_accounts']==hp['accounts']==len(fresh_h)==len(C['pay_now_account_ids']) and hp['preserved_accounts']==0 and fresh_h==set(C['pay_now_account_ids'])
dlogs=[load(p) for p in B.glob('d-*-publish.log')]; dpub={x['account_id']:x for x in dlogs}; dids=set(dpub)
proofs={p.parent.name:load(p) for p in (B/'d').glob('*/visual.json')}
pending={x['account_id'] for p in [B/'api-initial.log',*B.glob('api-final-pending-*.log')] for x in (load(p).get('pending_ui') or load(p).get('pending_ui_accounts') or [])}
assert len(dlogs)==len(dids) and dids==pending==set(proofs)
assert all(x['status']=='pc1_proof_recorded_and_sheet_readback_pass' and x['meta_writes']==x['payments_executed']==0 for x in dpub.values())
for k,proof in proofs.items():
    repro=load(proof['receipt']); assert repro['account_requested']==k==proof['asset_id']==proof['payment_account_id'] and proof['business_id']==C['business_id']
orig=tabs(B/'surface-elements.json');
final_binding=load(B/'final-surface/probe.log'); final_handle=final_binding['window_id']
initial_binding=next(w for w in load(B/'window-discovery.json') if w['approved_handle']); assert final_binding['pid']==initial_binding['pid'] and final_handle==initial_binding['window_id']
for k in dids:
    artifact_dir=Path(proofs[k]['receipt']).parent; assert artifact_dir.is_relative_to(B/'d'/k); assert tabs(artifact_dir/(k+'-tabs-before.json'))==orig==tabs(artifact_dir/(k+'-tabs-after.json'));
assert orig and orig==tabs(B/'final-surface/surface-elements.json')
def last_status(p):
    return [r for line in p.read_text().splitlines() if line.strip() and 'status' in (r:=json.loads(line))][-1]
clean=list(HD.glob('owned-tab-cleanup-*.json')); h_batches=list(B.glob('h-batch*.log'))
assert len(clean)==len(h_batches) and all(load(p)=={'closed_only_own_tab':True,'preserved_count':len(orig)} for p in clean)
captured=[]
for p in h_batches:
    ls=[json.loads(x) for x in p.read_text().splitlines() if x.strip()]; result=last_status(p)
    assert result['status'] in ('account_search_batch_captured','blocked')
    ids=[x['account_id'] for x in ls if 'account_id' in x]; captured.extend(ids)
    if result['status']=='blocked':
        reason=result['reason']; assert result['completed']==len(ids) and Path(result['screenshot']).is_file()
        if reason.startswith('searched_row_not_ready_'):
            pending_id=reason.removeprefix('searched_row_not_ready_'); assert pending_id in fresh_h and pending_id not in ids
            assert any(pending_id in [r.get('account_id') for r in map(json.loads,q.read_text().splitlines())] for q in h_batches if q!=p)
        else: assert reason=='uia_owned_search_failed'
    else:assert result['accounts']==len(ids)
assert len(captured)==len(set(captured)) and set(captured)==fresh_h
final=load(B/'final-surface/probe.log'); fv=load(B/'final-surface/visual.json'); assert final['profile_rodolfo'] and final['accounts'] and not final['passkey_gate'] and not final['native_gate'] and not any(x['save_dialog'] or x['native_credential'] for x in final['windows']); assert fv['business_id']==C['business_id'] and fv['balance_header']=='Outstanding balance' and not fv['page_error'] and not fv['authentication_gate'] and fv['browser_tabs']==len(orig)
lease=load(B/'final-lease.json'); assert lease['ok'] and not lease['locked']
with (H/'writer.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    g.load_env(); assert all(os.getenv(k)=='service_account' for k in ('ARES_DRIVE_AUTH_MODE','MGS_DRIVE_AUTH_PRIMARY','MGS_GOOGLE_SHEETS_AUTH_MODE','MGS_META_APP_ROLES_GOOGLE_AUTH_MODE'))
    sa=g.load_service_account(); assert sa['project_id']=='mgs-core-prod' and sa['client_email']=='mgsagent@mgs-core-prod.iam.gserviceaccount.com'
    t=g.service_account_access_token(); st,w=g.api_json('GET','https://sheets.googleapis.com/v4/spreadsheets/'+C['spreadsheet_id']+'?includeGridData=true',t,quota_project='mgs-core-prod'); assert st==200 and w['spreadsheetId']==C['spreadsheet_id']; save('full-workbook-readback.json',w)
    hl=load(H/'pc1-pay-now-ledger.json')['accounts']; dl=load(H/'pc1-card-ledger.json')['accounts']
old={x['properties']['sheetId']:x for x in load(B/'workbook-before.json')['sheets']}; new={x['properties']['sheetId']:x for x in w['sheets']}; sid=C['sheet_id']; assert set(old)==set(new)
other=[k for k in old if k!=sid]; assert all(old[k]==new[k] for k in other),('other_sheet_data_changed',[k for k in other if old[k]!=new[k]])
assert set(C['recurring_scope']['frozen_sheet_ids'])<=set(other) and any(new[k]['properties']['title']=='Sheet1' for k in other)
arc=C['recurring_scope']['archive_sheet_id']; assert set(index(new[arc]))==set(C['archived_account_ids'])
a=index(new[sid]); b=index(old[sid]); assert set(a)==set(b)==set(C['account_ids'])=={r['id'] for r in plan['planned']}
assert val(new[sid]['data'][0]['rowData'][0]['values'][7])=={'stringValue':C['pay_now_column']}
blanks=[]; ht=[]; metrics=(('average_daily',6),('balance',8),('month_spend',9))
assert datetime.fromisoformat(plan['collected_at'])>datetime.fromisoformat(slot) and datetime.fromisoformat(inv['collected_at'])>datetime.fromisoformat(slot)
for r in plan['planned']:
    k=r['id']; row,vs=a[k]; ovs=b[k][1]; assert [val(vs[i]).get('stringValue','') for i in range(3)]==[r['name'],r['method'],r['default']],k
    if val(vs[1])==val(ovs[1]): assert vs[1].get('note')==ovs[1].get('note'),('funding_company_note_changed',k)
    else: assert val(ovs[1])=={'stringValue':'Linha de crédito'} and r['method']=='Cartão de crédito',('unapproved_funding_transition',k)
    for f,i in metrics:assert money(vs[i])==Decimal(r[f]) and plan['collected_at'] in vs[i]['note'] and r['timezone'] in vs[i]['note'],(k,f)
    today=datetime.fromisoformat(plan['collected_at']).astimezone(zone(r['timezone'])).date()
    assert r['average_period']=={'since':str(today-timedelta(days=3)),'until':str(today-timedelta(days=1))}
    assert r['month_period']=={'since':C['month_since'],'until':str(min(today,date.fromisoformat(C['month_until'])))}
    iv=inv['by_account'].get(k)
    if iv:
        expected=iv['invoice'] if Decimal(iv['due'])>0 and iv['status']!='Paid' else None
        assert val(vs[4]).get('stringValue')==expected and money(vs[5])==Decimal(iv['due']) and inv['collected_at'] in vs[5]['note'],k
    else:assert not val(vs[4]) and val(vs[5])==({'numberValue':0} if r['method']=='Linha de crédito' else {}),k
    if k in fresh_h:
        h=hl[k]; rr=load(HD/(k+'-receipt.json')); v=hv['accounts_list_checks'][k]
        assert Path(h['receipt'])==HD/(k+'-receipt.json') and h['read_at']==rr['read_at'] and h['source']==C['h_source']
        assert h['read_at'] in vs[7]['note'] and h['source'] in vs[7]['note'] and money(vs[7])==Decimal(h['amount'])==Decimal(rr['amount'])==Decimal(v['balance_usd']),k
        assert datetime.fromisoformat(h['read_at'])>datetime.fromisoformat(slot); ht.append(h['read_at'])
    else:assert not val(vs[7]) and val(vs[7])==val(ovs[7]),k
    d=dl.get(k,{})
    if val(vs[3]):
        card=d['latest_card']; assert card['status']=='Paid' and money(vs[3])==Decimal(card['amount']) and all(x in vs[3]['note'] for x in (d['read_at'],card['date'],card['method'])),k
    else:
        assert not d.get('latest_card'),k; blanks.append({'account_id':k,'name':r['name'],'method':r['method'],'status':d.get('status','no_historical_instrument_proof')})
    if k in dids:
        proof=proofs[k]['latest_paid_card']|{'receipt':proofs[k]['receipt']}
        assert Path(d['receipt']).resolve()==Path(proof['receipt']) and d['latest_card']==dpub[k]['latest_card']
        assert Decimal(proof['amount'])==money(vs[3]) and all(proof[f]==d['latest_card'][f] for f in ('status','method','date'))
    else:assert vs[3]==ovs[3],k
r={'status':'completed_validated','business_refresh_complete':True,'execution_mode':'scheduled','scheduled_at':slot,'verified_at':datetime.now().astimezone().isoformat(),'evidence':str(B/'financial-validation.json'),'accounts':len(a),'groups':S['groups'],'fresh_metrics_count':len(a),'api_run_dir':str(P),'api_collected_at':plan['collected_at'],'invoice_run_dir':I['run_dir'],'invoice_collected_at':inv['collected_at'],'invoice_period':inv['invoice_period'],'invoice_pending':inv['unpaid_in_current_tab'],'invoice_due_usd':inv['tab_total_usd'],'invoice_outside':inv['outside_current_tab'],'fresh_h_count':len(ht),'h_run_dir':str(HD),'h_source':C['h_source'],'fresh_h_subtotal_usd':hp['sum_usd'],'h_times':sorted(ht),'fresh_h_ids':sorted(fresh_h),'h_pending_ids':sorted(h_pending),'h_prior_cells_exact':True,'pc1_blocker':None,'authentication_gate_confirmed':False,'renewed_d_ids':sorted(dids),'renewed_d_count':len(dids),'historical_blank_d':blanks,'pending_ui':[],'source_parity_cgij':True,'invoice_source_to_live_sheet_exact':True,'fresh_h_ledger_to_live_sheet_exact':True,'d_ledger_to_live_sheet_exact':True,'other_sheet_data_unchanged':True,'other_sheets_count':len(other),'browser_tabs_preserved':True,'browser_tabs_count':len(orig),'lease_free':True,'payments_executed':0,'meta_writes':0,'billing_changes':0,'cron_changed':False,'next_run_at':J['next_run_at'],'average_periods':sorted({(x['average_period']['since'],x['average_period']['until']) for x in plan['planned']}),'month_periods':sorted({(x['month_period']['since'],x['month_period']['until']) for x in plan['planned']}),'delivery':'native_cron_final_only'}
save('financial-validation.json',r); print(json.dumps({k:v for k,v in r.items() if k not in ('h_times','renewed_d_ids','historical_blank_d')}|{'historical_blank_count':len(blanks)},ensure_ascii=False))