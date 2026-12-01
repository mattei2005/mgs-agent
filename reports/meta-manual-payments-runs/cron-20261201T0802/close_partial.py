import os,sys,json,shutil,fcntl,subprocess,re
from pathlib import Path
from datetime import datetime
from decimal import Decimal
os.umask(0o077)
R=Path(shutil.which('hermes')).resolve().parents[2];sys.path.insert(0,str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
ROOT=Path('/root/mgs-agent');B=Path(__file__).parent;H=ROOT/'data/meta-manual-payments';sys.path.insert(0,str(ROOT/'scripts'));import mgs_google_workspace_auth as g
from mgs_automation_continuity import Queue,native_contract_hash
load=lambda p:json.loads(p.read_text())
def save(p,d):
 with p.open('x')as f:json.dump(d,f,ensure_ascii=False,indent=2)
def atomic(p,d):
 t=p.with_suffix('.closure-next');t.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');os.replace(t,p);assert load(p)==d
def log(n):return [json.loads(x)for x in(B/(n+'.log')).read_text().splitlines()if x.startswith('{')][-1]
def mapping(sh):
 out={}
 for block in sh.get('data',[]):
  for ri,row in enumerate(block.get('rowData',[]),block.get('startRow',0)):
   cs=row.get('values',[])
   if cs and(m:=re.search(r'^ID da conta: (\d+)\b',cs[0].get('note',''))):assert m[1]not in out;out[m[1]]=(ri,cs)
 return out
c=load(H/'digital-trust-workbook-contract.json');bc=load(B/'contract-before.json');j=next(x for x in load(Path('/root/.hermes/profiles/zeus/cron/jobs.json'))['jobs']if x['id']==c['cron_job_id']);bj=load(B/'job-before.json');assert j['fire_claim']['by']==bj['fire_claim']['by']and j['last_dispatch']==bj['last_dispatch']and j['last_dispatch']['scheduled_at']=='2026-12-01T08:02:00-05:00';assert j['schedule']==bj['schedule']and j['enabled']and datetime.fromisoformat(j['next_run_at'])>datetime.now().astimezone()
for k in ['account_ids','pay_now_account_ids','sheet_id','recurring_scope','archived_account_ids','balance_views']:assert c[k]==bc[k]
a=log('api');ad=Path(a['run_dir']);plan=load(ad/'plan.json');inv=load(Path(log('invoices')['run_dir'])/'invoice-collection.json');assert load(H/'september-invoice-ledger.json')==inv
with(H/'writer.lock').open('a')as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);g.load_env();t=g.service_account_access_token();st,after=g.api_json('GET','https://sheets.googleapis.com/v4/spreadsheets/'+c['spreadsheet_id']+'?includeGridData=true',t,quota_project='mgs-core-prod');assert st==200;save(B/'partial-full-workbook-readback.json',after)
 before=load(B/'workbook-before.json');aa={s['properties']['sheetId']:s for s in after['sheets']};bb={s['properties']['sheetId']:s for s in before['sheets']};sid=c['sheet_id'];assert set(aa)==set(bb)and all(aa[k]==bb[k]for k in aa if k!=sid),'other_sheet_changed';assert all(aa[k]['properties']==bb[k]['properties']for k in aa)
 am=mapping(aa[sid]);bm=mapping(bb[sid]);assert set(am)==set(bm)==set(c['account_ids'])=={p['id']for p in plan['planned']}
 for p in plan['planned']:
  aid=p['id'];ri,cs=am[aid];ori,old=bm[aid];assert ri==ori and cs[0]==old[0]and cs[1]==old[1]and cs[3]==old[3]and cs[7]==old[7]
  assert cs[2]['userEnteredValue']=={'stringValue':p['default']}
  for col,key in [(6,'average_daily'),(8,'balance'),(9,'month_spend')]:assert Decimal(str(cs[col]['userEnteredValue']['numberValue']))==Decimal(p[key])and plan['collected_at']in cs[col]['note']
  iv=inv['by_account'].get(aid)
  if iv:assert cs[4].get('userEnteredValue',{}).get('stringValue')==(iv['invoice']if Decimal(iv['due'])>0 and iv['status']!='Paid'else None)and Decimal(str(cs[5]['userEnteredValue']['numberValue']))==Decimal(iv['due'])
  else:assert not cs[4].get('userEnteredValue')and cs[5].get('userEnteredValue',{})==({'numberValue':0}if p['method']=='Linha de crédito'else{})
ls=json.loads(subprocess.run([sys.executable,str(ROOT/'scripts/mgs-pc1-computer-use-lock.py'),'status'],capture_output=True,text=True,check=True).stdout);assert not ls['locked'];struct=log('structural-validation');assert struct['status']=='snapshot_readback_pass'
now=datetime.now().astimezone().isoformat();evidence=str(B/'partial-financial-validation.json');receipt={'status':'blocked_pc1_billing_surface_unverified','business_refresh_complete':False,'execution_mode':'scheduled','scheduled_at':j['last_dispatch']['scheduled_at'],'fire_claim_by':j['fire_claim']['by'],'verified_at':now,'evidence':evidence,'accounts':len(c['account_ids']),'fresh_metrics_count':len(plan['planned']),'api_run_dir':str(ad),'api_collected_at':plan['collected_at'],'invoice_run_dir':log('invoices')['run_dir'],'invoice_period':inv['invoice_period'],'invoice_pending':inv['unpaid_in_current_tab'],'invoice_due_usd':inv['tab_total_usd'],'fresh_h_count':0,'h_run_dir':log('h_prepare')['run_dir'],'pending_h_account_ids':c['pay_now_account_ids'],'pending_ui':a['pending_ui'],'source_parity_cgij':True,'invoice_source_to_live_sheet_exact':True,'all_h_and_d_preserved':True,'other_sheet_data_unchanged':True,'other_sheets_count':len(aa)-1,'structural_validation':struct,'lease_free':True,'surface_evidence':str(B/'focused.png'),'surface_diagnosis':'Approved PID/handle now captures DevTools mobile emulation and public Meta landing. Profile/URL/BM/Billing not verifiable after fresh read-only window discovery, AX/pixel capture and exact Chrome focus. Not proof of Facebook logout. No tabs closed or navigation attempted.','authentication_gate_confirmed':False,'payments_executed':0,'billing_changes':0,'meta_writes':0,'next_run_at':j['next_run_at'],'report_infra_status':'pending_due_to_cron_no_manual_delivery','delivery':'cron_auto_final_only'};save(Path(evidence),receipt)
# Preserve this occurrence separately from older blocked recoveries. A surface-owner gate is not an authentication diagnosis.
q=Queue();key='native:zeus:'+c['cron_job_id']+':20261201T0802';source={'kind':'native','profile':'zeus','job_id':c['cron_job_id'],'thread_id':c['thread_id'],'resource':'pc1','contract_hash':native_contract_hash(j),'scheduled_at':j['last_dispatch']['scheduled_at'],'checkpoint':evidence,'completed_layers':['funding','invoices','api_metrics'],'pending_h_account_ids':c['pay_now_account_ids'],'pending_d_account_ids':[p['account_id']for p in a['pending_ui']]};row=q.enqueue(key,source,'approved_billing_surface_unverified');assert not row['owner'];q.defer(row['key'],'blocked_decision','pc1_surface_owner_restore_required',delay=3600,observation='Bloqueado: Chrome aprovado expõe somente DevTools/landing pública, sem perfil/URL/BM Billing verificáveis. Não é prova de logout. Preservar interfaces humanas. Após dono disponibilizar janela Billing, reconciliar recibo desta ocorrência e retomar apenas H/D faltantes, API final e validação. Nenhum replay de funding/invoices nem writer paralelo.');save(B/'continuity-gate-readback.json',q.get(row['key']))
with(H/'writer.lock').open('a')as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);assert load(H/'digital-trust-workbook-contract.json')==c;save(B/'contract-pre-closure.json',c);c['previous_refresh_qualification']=c.get('latest_refresh_qualification');c['latest_refresh_qualification']=receipt;c['general_refresh_blocker']={'status':'blocked_decision','reason':'pc1_surface_owner_restore_required','evidence':evidence,'authentication_gate_confirmed':False,'continuity_key':row['key'],'completed_layers':['funding','invoices','api_metrics'],'next_step':'Owner restore Billing surface in same Chrome; revalidate same profile/BM before H/D, then reconcile API and validate. Preserve human DevTools and tabs.'};c['pending_card_history']={'status':receipt['status'],'account_ids':[p['account_id']for p in a['pending_ui']],'pending_ui':a['pending_ui'],'evidence':evidence,'prior_evidence':c.get('pending_card_history',{}).get('evidence')};c['next_run_at']=j['next_run_at'];atomic(H/'digital-trust-workbook-contract.json',c)
ident='meta-manual-payments-cron-20261201T0802'
with(ROOT/'data/.meta-manual-inventory.lock').open('a')as f:
 fcntl.flock(f,fcntl.LOCK_EX);p=ROOT/'data/infra-inventory.json';d=load(p);save(B/'inventory-pre-closure.json',d);rows=d.setdefault('runtime_artifacts',[]);assert not any(isinstance(x,dict)and x.get('id')==ident for x in rows);rows.append({'id':ident,'agent':'zeus','type':'scheduled_financial_refresh','status':receipt['status'],'scheduled_at':receipt['scheduled_at'],'evidence':evidence,'updated_at':now,'verification':{'fresh_metrics':len(plan['planned']),'fresh_h':0,'pending_h':len(c['pay_now_account_ids']),'pending_d':len(a['pending_ui']),'other_sheet_data_unchanged':True,'lease_free':True,'authentication_gate_confirmed':False,'payments':0,'billing_changes':0},'report_infra_status':receipt['report_infra_status']});atomic(p,d)
state=f"Refresh01dez08:02ET parcial: métricas API de {len(plan['planned'])} IDs e {inv['unpaid_in_current_tab']} invoices {inv['invoice_period']} USD{inv['tab_total_usd']} atualizadas com readback. H{len(c['pay_now_account_ids'])} e D preservados; {len(a['pending_ui'])} eventosD novos pendentes. Descoberta fresca/AX/pixels e foco do Chrome aprovado mostram DevTools/landing pública sem perfil/URL/BM Billing verificáveis; autenticação não comprovada. Abas humanas preservadas; {len(aa)-1} abas não alvo intactas; lease livre; sem pagamento/billing."
nxt='Dono disponibilizar janela Billing no mesmo Chrome PC1; validar perfil/BM antes de retomar somente H/D faltantes e API final. Mesma ocorrência em fila bloqueada por superfície, sem novo job/cadência/writer. REPORT-INFRA pendente por restrição de entrega manual.'
r=subprocess.run(['python3',str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id','meta-manual-payments-digital-trust','--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente ativa; superfície Billing PC1 não verificável','--state',state,'--next-step',nxt,'--source',evidence],capture_output=True,text=True);assert r.returncode==0;assert next(x for x in load(ROOT/'data/agent-checkpoints.json')['checkpoints']if x.get('id')=='meta-manual-payments-digital-trust')['source']==evidence
event={'at':now,'agent':'zeus','event':'meta_manual_payments_scheduled_refresh_surface_blocked','job_id':c['cron_job_id'],'scheduled_at':receipt['scheduled_at'],'evidence':evidence,'fresh_metrics':len(plan['planned']),'fresh_h':0,'pending_ui':a['pending_ui'],'continuity_key':row['key'],'other_sheet_data_unchanged':True,'authentication_gate_confirmed':False,'payments':0,'billing_changes':0,'report_infra_status':receipt['report_infra_status']}
with(ROOT/'logs/events-audit.jsonl').open('a+')as f:
 fcntl.flock(f,fcntl.LOCK_EX);f.write(json.dumps(event,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno());f.seek(0);last=None
 for line in f:
  if line.strip():last=line
 assert json.loads(last)==event
save(B/'report-infra-pending.json',{'status':receipt['report_infra_status'],'destination':'1498132022634483894','helper':str(ROOT/'scripts/send-report-infra-embed.sh'),'evidence':evidence,'summary':state,'no_manual_message_sent':True})
closure={'status':'partial_contract_inventory_checkpoint_audit_readback_pass','evidence':evidence,'fresh_metrics':len(plan['planned']),'fresh_h':0,'pending_h':len(c['pay_now_account_ids']),'pending_d':len(a['pending_ui']),'other_sheets_exact':True,'continuity_state':q.get(row['key'])['state'],'report_infra_status':receipt['report_infra_status']};save(B/'closure-state-readback.json',closure);print(json.dumps(closure))
