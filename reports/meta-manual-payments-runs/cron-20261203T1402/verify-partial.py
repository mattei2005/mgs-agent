import copy, fcntl, json, os, re, shutil, subprocess, sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent; ROOT=Path('/root/mgs-agent'); H=ROOT/'data/meta-manual-payments'; S=Path('/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts')
R=Path(shutil.which('hermes')).resolve().parents[2];sys.path.insert(0,str(R))
from pm.environments import activate_dependencies
activate_dependencies(R);sys.path[:0]=[str(ROOT/'scripts'),str(S)]
import mgs_google_workspace_auth as g
from refresh_workbook import zone

def load(p): return json.loads(p.read_text())
def save(p,d):
 with p.open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def log(n):return [json.loads(x) for x in (B/(n+'.log')).read_text().splitlines() if x.startswith('{')][-1]
def uv(cell):return cell.get('userEnteredValue',{})
def dec(x):return Decimal(str(x))
def by_row(sh):
 return {i:row.get('values',[]) for block in sh.get('data',[]) for i,row in enumerate(block.get('rowData',[]),block.get('startRow',0))}
def by_id(sh):
 out={}
 for row,vs in by_row(sh).items():
  if vs and (m:=re.match(r'^ID da conta: (\d+)\b',vs[0].get('note',''))):
   assert m[1] not in out;out[m[1]]=(row,vs)
 return out
def trim(v):
 v=copy.deepcopy(v)
 for block in v['data']:
  for r in block.get('rowData',[]):
   cs=r.get('values',[])
   while cs and not cs[-1]:cs.pop()
   if not cs:r.pop('values',None)
 return v
c=load(H/'digital-trust-workbook-contract.json'); c0=load(B/'contract-before.json'); ids=set(c['account_ids']); hids=set(c['pay_now_account_ids']);sid=c['sheet_id']
for k in ('spreadsheet_id','sheet_id','sheet_title','business_id','account_ids','pay_now_account_ids','recurring_scope','archived_account_ids','balance_views','month_since','month_until','payments_authorized','h_source'):
 assert c[k]==c0[k],k
assert set(c['recurring_scope']['account_ids'])==ids and not ids&set(c['archived_account_ids'])
fund=log('funding');assert fund['status']=='regroup_validated' and fund['accounts']==len(ids) and not fund['changes']
i=log('invoices'); inv=load(Path(i['run_dir'])/'invoice-collection.json');assert i['status']=='september_invoices_updated_validated' and i['full_grid_readback'] and inv==load(H/'september-invoice-ledger.json') and i['invoice_period']==inv['invoice_period']==c['invoice_current_period']
a=log('api'); ad=Path(a['run_dir']); ar=load(ad/'receipt.json'); plan=load(ad/'plan.json');pending=plan['pending_ui']; pending_ids={p['account_id'] for p in pending};assert ar['status']=='updated_metrics_pending_card_history' and ar['full_grid_exact_readback'] and ar['pending_ui']==pending==a['pending_ui'] and len(pending_ids)==len(pending) and pending_ids<=ids
hp=log('h_prepare');hd=Path(hp['run_dir']);assert {x['account_id'] for x in load(hd/'targets.json')}==hids
assert not list(hd.glob('*-receipt.json'))
for capture in (B,B/'final-surface'):
 ws=load(capture/'window-discovery.json'); assert sum(w['approved_handle'] for w in ws)==1
 assert not any(w['save_dialog'] for w in ws)
 labels=[e.get('label','').lower() for e in load(capture/'surface-elements.json')['elements']]
 assert any('accounts.meta.com' in x and 'passkey' in x for x in labels)
 assert any('windows security' in x for x in labels) and any('timed out' in x for x in labels)
visual=load(B/'passkey-visual-inspection.json');assert visual['actual_document_passkey_gate'] and visual['main_document_is_meta_security_challenge'] and not visual['omnibox_is_suggestions_only'] and visual['actual_address_route_without_query']=='/security/twofactor/reauth/' and visual['native_passkey_rp']=='accounts.meta.com'
native=[w for w in load(B/'final-surface/window-discovery.json') if w['native_credential']]; assert len(native)==1
assert (B/'final-surface'/f"native-{native[0]['pid']}-{native[0]['window_id']}.png").is_file()
assert {w['window_id'] for w in load(B/'window-discovery.json') if w['approved_handle']}=={w['window_id'] for w in load(B/'final-surface/window-discovery.json') if w['approved_handle']}
before=load(B/'workbook-before.json')
with (H/'writer.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);g.load_env();sa=g.load_service_account();assert sa['project_id']=='mgs-core-prod' and sa['client_email']=='mgsagent@mgs-core-prod.iam.gserviceaccount.com';t=g.service_account_access_token()
 st,after=g.api_json('GET','https://sheets.googleapis.com/v4/spreadsheets/'+c['spreadsheet_id']+'?includeGridData=true',t,quota_project='mgs-core-prod');assert st==200;save(B/'partial-workbook-readback.json',after)
bs={s['properties']['sheetId']:s for s in before['sheets']}; ass={s['properties']['sheetId']:s for s in after['sheets']};assert set(bs)==set(ass) and all(bs[k]==ass[k] for k in bs if k!=sid)
old=by_id(bs[sid]); live=by_id(ass[sid]); pmap={p['id']:p for p in plan['planned']};assert set(old)==set(live)==set(pmap)==ids
header=by_row(ass[sid])[0];assert uv(header[5]).get('stringValue')==c['invoice_current_header'] and uv(header[7]).get('stringValue')==c['pay_now_column']
dl=load(H/'pc1-card-ledger.json')['accounts'];hl=load(H/'pc1-pay-now-ledger.json')['accounts'];d_blanks=[];h_times=[];d_populated=0
for aid,p in pmap.items():
 n,cs=live[aid];n0,cs0=old[aid];assert n==n0 and cs[3]==cs0[3] and cs[7]==cs0[7]
 for col,key in ((0,'name'),(1,'method'),(2,'default')):assert uv(cs[col])=={'stringValue':p[key]},(aid,key)
 today=datetime.fromisoformat(plan['collected_at']).astimezone(zone(p['timezone'])).date();assert p['average_period']=={'since':str(today-timedelta(days=3)),'until':str(today-timedelta(days=1))};assert p['month_period']=={'since':c['month_since'],'until':str(min(today,date.fromisoformat(c['month_until'])))}
 for col,k in ((6,'average_daily'),(8,'balance'),(9,'month_spend')):
  assert dec(uv(cs[col])['numberValue'])==dec(p[k]) and plan['collected_at'] in cs[col]['note'] and p['timezone'] in cs[col]['note'],(aid,k)
 iv=inv['by_account'].get(aid); expected_e=iv['invoice'] if iv and iv['status']!='Paid' and dec(iv['due'])>0 else None
 assert uv(cs[4]).get('stringValue')==expected_e
 if iv:assert dec(uv(cs[5])['numberValue'])==dec(iv['due']) and inv['collected_at'] in cs[5]['note']
 else:assert uv(cs[5])==({'numberValue':0} if aid in hids else {})
 if aid in hids:
  h=hl[aid];assert h['source']==c['h_source'] and dec(uv(cs[7])['numberValue'])==dec(h['amount']) and h['source'] in cs[7]['note'] and h['read_at'] in cs[7]['note'];h_times.append(h['read_at'])
 else:assert not uv(cs[7])
 proof=dl.get(aid,{})
 if uv(cs[3]):
  lc=proof['latest_card'];assert lc['status']=='Paid' and dec(uv(cs[3])['numberValue'])==dec(lc['amount']) and all(str(x) in cs[3]['note'] for x in (lc['date'],lc['method'],proof['read_at']));d_populated+=1
 else:d_blanks.append({'account_id':aid,'name':p['name'],'reason':'new_event_instrument_unverified' if aid in pending_ids else ('no_charge_located' if proof.get('status')=='no_charge_located' else 'no_historical_instrument_proof')})
for target in (bs[sid],ass[sid]):
 for row,cs in by_row(target).items():
  for col,cell in enumerate(cs):
   allow={'effectiveValue','effectiveFormat','formattedValue'}
   if col in (4,5):allow|={'userEnteredValue','userEnteredFormat','note'}
   if row in {v[0] for v in live.values()}:
    if col==2:allow.add('userEnteredValue')
    if col in (6,8,9):allow|={'userEnteredValue','note'}
   if row==0 and col in (6,8,9):allow.add('note')
   if row==0 and col==9:allow.add('userEnteredValue')
   for k in allow:cell.pop(k,None)
assert trim(bs[sid])==trim(ass[sid]),'outside_write_masks_changed'
struct=log('structural-validation');assert struct['status']=='snapshot_readback_pass' and struct['accounts']==len(ids) and dec(struct['september_due_usd'])==dec(inv['tab_total_usd']) and struct['totals_validated_columns']==list('FGHIJ')
# Native modal masks browser TabItem from AX. No inputs occurred; compare the browser's visible chrome pixels.
def chrome_strip(path):
 return subprocess.check_output(['/usr/bin/convert',str(path),'-crop','2558x130+0+0','+repage','-alpha','off','-depth','8','rgb:-'])
strip=chrome_strip(B/'surface.png'); assert len(strip)==2558*130*3 and strip==chrome_strip(B/'final-surface/surface.png')
lease=json.loads(subprocess.run([sys.executable,str(ROOT/'scripts/mgs-pc1-computer-use-lock.py'),'status'],capture_output=True,text=True,check=True).stdout);assert not lease['locked']
j0=load(B/'job-before.json');j=next(x for x in load(Path('/root/.hermes/profiles/zeus/cron/jobs.json'))['jobs'] if x['id']==c['cron_job_id']);assert j['last_dispatch']==j0['last_dispatch'] and j['fire_claim']['by']==j0['fire_claim']['by'] and j['enabled'] and j['schedule']==j0['schedule'] and j['timezone']==j0['timezone'] and j['next_run_at']==j0['next_run_at'] and datetime.fromisoformat(j['next_run_at'])>datetime.now().astimezone()
r={'status':'partial_validated_waiting_human_meta_passkey','business_refresh_complete':False,'execution_mode':'scheduled','scheduled_at':j['last_dispatch']['scheduled_at'],'fire_claim_by':j['fire_claim']['by'],'verified_at':datetime.now().astimezone().isoformat(),'evidence':str(B/'partial-financial-validation.json'),'accounts':len(ids),'groups':struct['groups'],'fresh_metrics_count':len(ids),'api_run_dir':str(ad),'api_collected_at':plan['collected_at'],'invoice_run_dir':str(Path(i['run_dir']).resolve()),'invoice_period':inv['invoice_period'],'previous_invoice_period':c0['invoice_current_period'],'invoice_pending':inv['unpaid_in_current_tab'],'invoice_due_usd':inv['tab_total_usd'],'invoice_outside':inv['outside_current_tab'],'invoice_source_parity':True,'metrics_source_parity':True,'fresh_h_count':0,'pending_h_ids':sorted(hids),'retained_h_count':len(h_times),'retained_h_timestamps':sorted(set(h_times)),'h_run_dir':str(hd),'renewed_d_count':0,'pending_ui':pending,'historical_blank_d':d_blanks,'retained_d_values_ledger_validated':d_populated,'authentication_gate_proven':True,'authentication_evidence':str(B/'passkey-visual-inspection.json'),'other_sheet_data_unchanged':True,'other_sheets_count':len(ass)-1,'outside_write_masks_preserved':True,'browser_tabs_preserved':True,'browser_tabs_original_count':None,'browser_tab_evidence':'no_inputs_and_exact_visible_chrome_strip_pixel_parity; AX limited to native dialog','lease_free':True,'payments_executed':0,'meta_writes':0,'billing_changes':0,'next_run_at':j['next_run_at'],'delivery':'cron_auto_final_only'}
save(B/'partial-financial-validation.json',r);print({k:r[k] for k in ('status','accounts','fresh_metrics_count','invoice_period','invoice_pending','fresh_h_count','retained_h_count','other_sheets_count','lease_free')}, 'D pending',len(pending))
