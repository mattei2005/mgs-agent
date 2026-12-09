import json, os, shutil, subprocess, sys
from pathlib import Path
os.umask(0o077)
B=Path(__file__).resolve().parent
read=lambda p: json.loads(Path(p).read_text())
slot=read(B/'job-before.json')['last_dispatch']['scheduled_at']
b=read(B/'surface.log'); c=read(B/'contract-before.json'); assert b['profile_rodolfo'] and b['accounts'] and not b['passkey_gate'] and not b['native_gate']
assert read(B/'h-publish.log')['full_grid_readback']
aid=sys.argv[1]; ticks=int(sys.argv[2]); assert aid in c['account_ids']; assert aid in {x['account_id'] for p in [B/'api.log',*B.glob('api-final-pending-*.log')] for x in (read(p).get('pending_ui') or read(p).get('pending_ui_accounts') or [])}
d=B/'d'/aid/('scroll' if ticks else 'initial');d.mkdir(parents=True)
P=(B/'interpreter.txt').read_text().strip()
with (d/'worker.log').open('x') as lf,(d/'worker.stderr').open('x') as ef:
    rc=subprocess.run([P,str(B/'run.py'),'worker','read_pc1_billing_history.py','--mode','read','--pid',str(b['pid']),'--window-id',str(b['window_id']),'--account-id',aid,'--history-scroll-ticks',str(ticks)],stdout=lf,stderr=ef,timeout=230).returncode
r=read(d/'worker.log')
for k in ('receipt_path','text_path','elements_path','screenshot'):
    if r.get(k):
        p=Path(r[k]); dest=d/(('original-' if k=='receipt_path' else '')+p.name)
        if p.is_file():shutil.copy2(p,dest);r[k]=str(dest)
        else:assert rc, k
if not rc:
    assert r['account_requested']==aid and r['status']=='read' and r['screenshot'] and r['text_path'] and r['elements_path']
with (d/'receipt.json').open('x') as f:json.dump(r,f,ensure_ascii=False,indent=2)
print(json.dumps({k:r[k] for k in ('status','reason','screenshot','no_recent_spending_message') if k in r}|{'account_id':aid,'receipt':str(d/'receipt.json')},ensure_ascii=False))
sys.exit(rc)
