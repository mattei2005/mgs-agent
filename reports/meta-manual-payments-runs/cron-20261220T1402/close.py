import fcntl, hashlib, json, os, subprocess, sys
from datetime import datetime
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent; ROOT=Path('/root/mgs-agent'); DATA=ROOT/'data'; H=DATA/'meta-manual-payments'; CP=H/'digital-trust-workbook-contract.json'; IP=DATA/'infra-inventory.json'
REF='ops/meta-manual-payments-planning/references/accounts-list-search.md'; LIVE=Path('/root/.hermes/profiles/zeus/skills')/REF; MIRROR=ROOT/'profiles/zeus-skills'/REF
KEY='meta-manual-payments-20261220T1402'
CK='meta-manual-payments-digital-trust'
load=lambda p:json.loads(Path(p).read_text()); now=lambda:datetime.now().astimezone().isoformat()
def new(p,x):
    with Path(p).open('x') as f:json.dump(x,f,ensure_ascii=False,indent=2)
    assert load(p)==x
def atomic(p,x):
    t=p.with_suffix('.'+KEY+'.next'); new(t,x); t.chmod(p.stat().st_mode&0o777); t.replace(p); assert load(p)==x
r=load(B/'financial-validation.json'); assert r['status']=='completed_validated' and r['business_refresh_complete'] and not r['pending_ui'] and r['other_sheet_data_unchanged'] and r['lease_free'] and r['payments_executed']==r['billing_changes']==r['meta_writes']==0
assert LIVE.read_bytes()==MIRROR.read_bytes(); sha=hashlib.sha256(LIVE.read_bytes()).hexdigest()
check={k:r[k] for k in ('accounts','fresh_metrics_count','fresh_h_count','renewed_d_count','other_sheet_data_unchanged','browser_tabs_preserved','lease_free','payments_executed','meta_writes','billing_changes','cron_changed')}
if sys.argv[1]=='state':
    j0=load(B/'job-before.json'); j=next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id']==j0['id']); assert j['fire_claim']['by']==j0['fire_claim']['by'] and j['last_dispatch']['scheduled_at']==r['scheduled_at'] and j['schedule']==j0['schedule'] and j['next_run_at']==r['next_run_at']
    with (H/'writer.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB); c=load(CP); c0=load(B/'contract-before.json')
        assert all(c[k]==c0[k] for k in ('account_ids','pay_now_account_ids','archived_account_ids','recurring_scope','balance_views','spreadsheet_id','sheet_id','period_policy','payments_authorized'))
        new(B/'contract-pre-closure.json',c); c['previous_refresh_qualification']=c['latest_refresh_qualification']; c['latest_refresh_qualification']={**r,'report_infra_status':'pending'}
        if c.get('general_refresh_blocker'):
            c['previous_general_refresh_blocker']=c['general_refresh_blocker']; c['general_refresh_blocker']=None
        prior=c['pending_card_history'].get('evidence'); c['pending_card_history']={'status':'resolved_current_event_pending_ui_empty','account_ids':[],'pending_ui':[],'resolved_account_ids':r['renewed_d_ids'],'evidence':r['evidence'],'verified_at':r['verified_at'],'historical_blank_count':len(r['historical_blank_d']),'history_gaps_are_not_zero':True,'prior_evidence':prior}
        nf=c.get('pending_new_account_fields',{}); nf['H_account_ids']=[k for k in nf.get('H_account_ids',[]) if k not in set(c['pay_now_account_ids'])]; nf['D_account_ids']=[k for k in nf.get('D_account_ids',[]) if k not in set(r['renewed_d_ids'])]; c['next_run_at']=r['next_run_at']; atomic(CP,c)
    entry={'id':KEY,'agent':'zeus','type':'scheduled_financial_refresh','status':r['status'],'scheduled_at':r['scheduled_at'],'evidence':r['evidence'],'updated_at':now(),'skill_reference':REF,'skill_sha256':sha,'skill_change':'Read-only Payment activity acceptance when the transaction ID heading is absent in AX','report_infra_status':'pending','verification':check,'pc1_surface_readback':str(B/'final-surface/surface.log'),'pc1_binding_changed':False}
    with (DATA/'.meta-manual-inventory.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX); d=load(IP); assert not any(x.get('id')==KEY for x in d['runtime_artifacts']); new(B/'inventory-before-closure.json',d);d['runtime_artifacts'].append(entry);atomic(IP,d)
    subprocess.run([sys.executable,str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',CK,'--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente: Digital Trust, mesmo workbook e job','--state',f"Rodada agendada {r['scheduled_at']} validada: {r['accounts']} contas ativas, {r['fresh_h_count']} H, {r['renewed_d_count']} D novo, nenhuma pendência de eventos atual. Arquivos congelados íntegros. Zero pagamentos ou alterações de billing.",'--next-step',f"Próximo tick no mesmo job: {r['next_run_at']}. Manter escopo da aba ativa; histórico sem prova permanece qualificado.",'--source',r['evidence']],check=True,capture_output=True,text=True)
    assert next(x for x in load(DATA/'agent-checkpoints.json')['checkpoints'] if x.get('id')==CK)['source']==r['evidence']
    e={'at':now(),'event':'meta_manual_payments_scheduled_refresh_validated','agent':'zeus','job_id':j['id'],'source_thread_id':c['thread_id'],'slot':r['scheduled_at'],'evidence':r['evidence'],'inventory_id':KEY,'skill_sha256':sha,'verification':check,'pc1_surface_readback':str(B/'final-surface/surface.log'),'pc1_binding_changed':False}
    with (ROOT/'logs/events-audit.jsonl').open('a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX); f.write(json.dumps(e,ensure_ascii=False)+'\n'); f.flush();os.fsync(f.fileno()); f.seek(0); last=None
        for l in f:
            if l.strip():last=l
        assert json.loads(last)==e
    new(B/'closure-state-readback.json',{'status':'verified','inventory_id':KEY,'checkpoint':CK,'audit_event':e['event'],'skill_sha256':sha,'skill_mirror_equal':True,'report_infra':'pending'})
    print('contract, inventory, checkpoint, audit and skill mirror verified')
elif sys.argv[1]=='mark-report':
    rep=load(B/'report-infra-readback.json'); rid=rep['message_id']; assert rep['status']=='posted_readback_verified'
    with (DATA/'.meta-manual-inventory.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX);d=load(IP); xs=[x for x in d['runtime_artifacts'] if x.get('id')==KEY and x.get('evidence')==r['evidence']];assert len(xs)==1; xs[0].update(report_infra_status=rep['status'],report_infra_message_id=rid);atomic(IP,d)
    with (H/'writer.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB);c=load(CP);x=c['latest_refresh_qualification'];assert x['evidence']==r['evidence'];x.update(report_infra_status=rep['status'],report_infra_message_id=rid);atomic(CP,c)
    print('REPORT-INFRA readback linked')
else: raise ValueError('unknown mode')