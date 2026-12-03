import fcntl, hashlib, importlib.util, json, os, re, subprocess, sys, urllib.request
from datetime import datetime
from pathlib import Path

os.umask(0o077)
B=Path(__file__).resolve().parent
ROOT=Path('/root/mgs-agent'); DATA=ROOT/'data'; H=DATA/'meta-manual-payments'
IP=DATA/'infra-inventory.json'; C=H/'digital-trust-workbook-contract.json'
INV='meta-manual-payments-manual-1578146776534356150'; CID='meta-manual-payments-digital-trust'
REF='ops/meta-manual-payments-planning/references/collection-and-workbook.md'
LIVE=Path('/root/.hermes/profiles/zeus/skills')/REF; MIRROR=ROOT/'profiles/zeus-skills'/REF
CH='1498132022634483894'

def load(p):return json.loads(p.read_text())
def new(p,v):
    with p.open('x') as f:json.dump(v,f,ensure_ascii=False,indent=2)
    assert load(p)==v

def atomic(p,d):
    t=p.with_name(p.name+'.'+INV+'.next')
    new(t,d); os.chmod(t,p.stat().st_mode & 0o777); os.replace(t,p); assert load(p)==d

def backup(p,name):
    with (B/name).open('xb') as f:f.write(p.read_bytes())

def now():return datetime.now().astimezone().isoformat()

def inventory_row(data):
    a=[i for i in data['runtime_artifacts'] if i.get('id')==INV]; assert len(a)==1; return a[0]

r=load(B/'financial-validation.json'); c0=load(B/'contract-before.json')
assert r['status']=='completed_validated' and r['business_refresh_complete'] and r['source_message_id']=='1578146776534356150'
assert not r['pending_ui'] and r['other_sheet_data_unchanged'] and r['browser_tabs_preserved'] and r['outside_write_masks_preserved']
assert r['payments_executed']==r['meta_writes']==r['billing_changes']==0 and not r['cron_changed']
assert r['accounts']==r['fresh_metrics_count']==len(c0['account_ids']) and r['fresh_h_count']==len(c0['pay_now_account_ids'])
sha=hashlib.sha256(LIVE.read_bytes()).hexdigest(); assert LIVE.read_bytes()==MIRROR.read_bytes() and sha!=hashlib.sha256((B/'collection-and-workbook.before.md').read_bytes()).hexdigest()
if sys.argv[1]=='state':
    q='Aguardar o próximo tick no mesmo job. Revalidar a superfície real quando necessário, sem repetir as nove evidências já reconciliadas. Vazios históricos de D não são zero.'
    state=f"Retomada {r['source_message_id']} validada para a rodada {r['recovered_scheduled_at']}. Meta autenticada no Chrome PC1; {r['accounts']} métricas, {r['fresh_h_count']} saldos H e {r['renewed_d_count']} provas de cartão D; nenhum evento atual pendente. Invoices reconciliadas ao snapshot original. Sem pagamentos ou mudança de billing/cron."
    with (H/'writer.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB)
        c=load(C); assert c==c0 and c['general_refresh_blocker']['status']=='waiting_human'; backup(C,'contract-pre-completion.json')
        c['previous_refresh_qualification']=c['latest_refresh_qualification']; c['latest_refresh_qualification']=r
        c['pending_card_history']={'status':'resolved_current_event_pending_ui_empty','account_ids':[],'pending_ui':[],'resolved_account_ids':r['renewed_d_ids'],'evidence':r['evidence'],'verified_at':r['verified_at'],'historical_blank_count':len(r['historical_blank_d']),'history_gaps_are_not_zero':True,'prior_evidence':c['pending_card_history'].get('evidence'),'next_step':q}
        c['general_refresh_blocker']={'status':'resolved','reason':'facebook_passkey_reauthentication_completed_and_validated','prior_blocker':c['general_refresh_blocker'],'evidence':r['evidence'],'verified_at':r['verified_at'],'owner':'zeus'}
        assert c['next_run_at']==r['next_run_at']; atomic(C,c)
    entry={'id':INV,'agent':'zeus','type':'manual_financial_refresh_continuation','source_message_id':r['source_message_id'],'recovered_scheduled_at':r['recovered_scheduled_at'],'evidence':r['evidence'],'status':r['status'],'updated_at':now(),'report_infra_status':'pending','skill_reference':REF,'skill_sha256':sha,'verification':{k:r[k] for k in ('accounts','fresh_metrics_count','fresh_h_count','renewed_d_count','other_sheet_data_unchanged','browser_tabs_preserved','lease_free','payments_executed','meta_writes','billing_changes','cron_changed')}}
    with (DATA/'.meta-manual-inventory.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX)
        d=load(IP); assert not any(x.get('id')==INV for x in d['runtime_artifacts']); backup(IP,'inventory-before-completion.json'); d['runtime_artifacts'].append(entry); atomic(IP,d); assert inventory_row(load(IP))==entry
    subprocess.run([sys.executable,str(ROOT/'scripts/mgs-knowledge-control.py'),'checkpoint-upsert','--id',CID,'--agent','zeus','--thread-id',c['thread_id'],'--objective','Atualização financeira recorrente: Digital Trust, mesmo workbook e job','--state',state,'--next-step',q,'--source',r['evidence']],check=True,capture_output=True,text=True)
    assert next(x for x in load(DATA/'agent-checkpoints.json')['checkpoints'] if x.get('id')==CID)['source']==r['evidence']
    e={'at':now(),'agent':'zeus','event':'meta_manual_payments_manual_auth_continuation_verified','job_id':c['cron_job_id'],'source_message_id':r['source_message_id'],'source_thread_id':c['thread_id'],'inventory_id':INV,'evidence':r['evidence'],'skill_sha256':sha,'verification':entry['verification']}
    with (ROOT/'logs/events-audit.jsonl').open('a+') as f:
        fcntl.flock(f,fcntl.LOCK_EX); f.write(json.dumps(e,ensure_ascii=False)+'\n'); f.flush();os.fsync(f.fileno());f.seek(0); last=None
        for line in f:
            if line.strip():last=line
        assert json.loads(last)==e
    new(B/'closure-state-readback.json',{'status':'verified','inventory_id':INV,'checkpoint':CID,'audit_event':e['event'],'skill_mirror_equal':True,'report_infra':'pending'})
    print('contract, inventory, checkpoint, audit and skill mirror verified')
elif sys.argv[1]=='report':
    assert load(B/'closure-state-readback.json')['status']=='verified'
    reason='Retomada da Digital Trust após confirmação humana no Chrome PC1; encerra bloqueio de passkey e documenta a proteção da reconciliação Graph em lote somente GET. Cron inalterado.'
    evidence=f"{r['evidence']}; 52 contas, 35 saldos e 9 provas históricas atuais validados, zero eventos pendentes, três abas alheias intactas. Sem pagamentos nem alterações de billing. Espelho da skill conferido."
    rp=B/'report-infra-accepted.json'; attempt=B/'report-infra-attempt.json'
    if not rp.exists():
        assert not attempt.exists(),'prior_ambiguous_post_reconcile_without_resend'
        new(attempt,{'at':now(),'channel_id':CH})
        cmd=[str(ROOT/'scripts/send-report-infra-embed.sh'),'--action','modificada','--type','data/skill','--path','data/meta-manual-payments/digital-trust-workbook-contract.json; data/agent-checkpoints.json; data/infra-inventory.json; '+REF,'--reason',reason,'--evidence',evidence]
        z=subprocess.run(cmd,capture_output=True,text=True,timeout=75); (B/'report-infra-post.log').write_text(z.stdout+z.stderr)
        m=re.search(r'message_id=(\d+)',z.stdout); assert z.returncode==0 and m,'post_unverified'
        new(rp,{'channel_id':CH,'message_id':m[1]})
    rid=load(rp)['message_id']
    spec=importlib.util.spec_from_file_location('mgs_discord_poster',ROOT/'scripts/discord-bot-post.py'); assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); mod.load_env(mod.DEFAULT_ENV)
    token=os.environ.get('MGS_DISCORD_BOT_TOKEN_OVERRIDE') or os.environ['DISCORD_BOT_TOKEN']
    request=urllib.request.Request(f'https://discord.com/api/v10/channels/{CH}/messages/{rid}',headers={'Authorization':'Bot '+token,'Content-Type':'application/json','User-Agent':'MGS-Zeus/1.0'})
    import time, urllib.error
    for n in range(3):
        try:
            with urllib.request.urlopen(request,timeout=30) as response:msg=json.load(response)
            break
        except urllib.error.HTTPError as exc:
            if exc.code!=429 or n==2:raise
            retry_after=exc.headers.get('Retry-After','')
            delay=float(retry_after) if re.fullmatch(r'\d+(\.\d+)?',retry_after) else 8*(n+1)
            if delay>45:raise RuntimeError('discord_readback_rate_limit_wait_over_45s') from exc
            time.sleep(max(delay,2)+1)
    assert msg['id']==rid and msg['channel_id']==CH and msg['author']['id']=='1496296175014252634'
    assert msg['content']=='' and not msg['mentions'] and not msg['mention_roles'] and not msg['mention_everyone'] and not msg.get('thread') and len(msg['embeds'])==1
    fields={f['name']:f['value'] for f in msg['embeds'][0]['fields']}; assert fields['Motivo']==reason and fields['Evidência']==evidence
    with (DATA/'.meta-manual-inventory.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX); d=load(IP); i=inventory_row(d); assert i['evidence']==r['evidence']; i['report_infra_status']='posted_readback_verified'; i['report_infra_message_id']=rid; atomic(IP,d)
    with (H/'writer.lock').open('a') as l:
        fcntl.flock(l,fcntl.LOCK_EX|fcntl.LOCK_NB); c=load(C); assert c['latest_refresh_qualification']['evidence']==r['evidence']; c['latest_refresh_qualification']['report_infra_status']='posted_readback_verified'; c['latest_refresh_qualification']['report_infra_message_id']=rid; atomic(C,c)
    new(B/'report-infra-readback.json',{'status':'posted_readback_verified','message_id':rid,'channel_id':CH,'empty_content':True,'one_embed':True,'no_mentions':True,'fields_verified':True})
    print('REPORT-INFRA read back:',rid)
else: raise ValueError('unknown close phase')
