import json, os, subprocess, sys, time, hashlib
from pathlib import Path
from datetime import datetime
os.umask(0o077)
B=Path(__file__).resolve().parent
ROOT=Path('/root/mgs-agent')
sys.path.insert(0,str(ROOT/'scripts'))
from mgs_automation_continuity import Queue,native_contract_hash

def load(p): return json.loads(Path(p).read_text())
def save(name, obj):
    with (B/name).open('x') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
    assert load(B/name)==obj

def live_job():
    return next(j for j in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if j['id']==c['cron_job_id'])

c=load(B/'contract-before.json'); j0=load(B/'job-before.json'); r=load(B/'partial-financial-validation.json')
assert r['other_sheet_data_unchanged'] and r['all_h_and_d_preserved'] and r['business_refresh_complete'] is False
assert r['fresh_metrics_count']==len(c['account_ids']) and r['fresh_h_count']==0
assert set(r['pending_h_account_ids'])==set(c['pay_now_account_ids'])
d=sorted({x['account_id'] for x in r['pending_ui']}); assert set(d)<=set(c['account_ids'])
assert not c['payments_authorized']
busy=load(B/'surface-retry-lease-busy.json'); assert busy['reason'] in ('waiting_fifo_turn','lock_held')
j=live_job(); assert j['last_dispatch']==j0['last_dispatch'] and j['fire_claim']['by']==j0['fire_claim']['by'] and native_contract_hash(j)==native_contract_hash(j0)
assert j['origin']['user_id']=='344196393512075265' and j['origin']['thread_id']==c['thread_id'] and r['scheduled_at']==j['last_dispatch']['scheduled_at']
source_key='native:zeus:'+j['id']+':'+B.name.removeprefix('cron-')
steps=('Aguardar admissão FIFO e lease do PC1; revalidar o Chrome de Rodolfo e a superfície Meta, sem assumir autenticação. '
       'Retomar somente H e D do recibo, API final e readback. Não repetir funding/invoices/API inicial, não tocar abas congeladas nem certificar outro slot; '
       'se rodada mais nova já publicou dados, reconciliar frescor antes de qualquer escrita e não sobrescrever valores mais recentes.')
source={'kind':'native','profile':'zeus','job_id':j['id'],'contract_hash':native_contract_hash(j),'origin_thread_id':c['thread_id'],'thread_id':c['thread_id'],
        'resource':'pc1','scheduled_at':r['scheduled_at'],'checkpoint':str(B/'partial-financial-validation.json'),'responsible_agent':'zeus',
        'completed_layers':['funding','invoices','api_metrics','frozen_tabs_readback'],'pending_h_account_ids':r['pending_h_account_ids'],'pending_d_account_ids':d,
        'next_stage':steps,'delivery_policy':'original native final only for initial notice; no duplicate report','blocker_evidence':str(B/'surface-retry-lease-busy.json')}
cron=subprocess.run(['crontab','-l'],capture_output=True,text=True,check=True).stdout.splitlines()
assert [x.split()[:5] for x in cron if not x.lstrip().startswith('#') and 'alerts-infra-failed-alert-resolver.py' in x]==[['2-57/5','*','*','*','*']]
q=Queue(); now=time.time()
svc={k:json.loads(v) for k,v in q.db.execute("SELECT key,value FROM service WHERE key IN ('heartbeat','enabled','worker_failure_streak')")}
assert svc['enabled'] and now-svc['heartbeat']['at']<900 and svc['worker_failure_streak']<5
q.db.execute('BEGIN IMMEDIATE')
try:
    assert not q.db.execute('SELECT key FROM requests WHERE source_key=?',(source_key,)).fetchone(),'exact occurrence already queued; reconcile'
    fresh=live_job(); assert fresh['fire_claim']['by']==j['fire_claim']['by'] and fresh['last_dispatch']==j['last_dispatch'] and native_contract_hash(fresh)==source['contract_hash']
    key=hashlib.sha256((source_key+':'+str(now)).encode()).hexdigest()[:24]
    due=now+300
    q.db.execute('INSERT INTO requests(key,source_key,source,state,cause,created,updated,due,observation) VALUES(?,?,?,?,?,?,?,?,?)',
        (key,source_key,json.dumps(source,ensure_ascii=False,sort_keys=True),'waiting_resource','pc1_busy',now,now,due,steps))
    q._event(key,'enqueued',{'source_key':source_key,'cause':'pc1_busy'},now)
    q._event(key,'deferred',{'state':'waiting_resource','cause':'pc1_busy','due':due},now)
    q.db.execute('COMMIT')
except BaseException:
    q.db.execute('ROLLBACK'); raise
row=q.get(key); assert row['state']=='waiting_resource' and row['due']==due and not row['owner'] and not row['failures'] and json.loads(row['source'])==source
result={'key':key,'source_key':source_key,'state':row['state'],'due':datetime.fromtimestamp(due).astimezone().isoformat(),'checkpoint':source['checkpoint'],'supervisor_heartbeat':svc['heartbeat'],'consumer_cadence_verified':True,'pending_h':len(source['pending_h_account_ids']),'pending_d':len(d),'delivery':'cron_auto_final_only'}
save('continuity-readback.json',result)
print(json.dumps(result,ensure_ascii=False))
