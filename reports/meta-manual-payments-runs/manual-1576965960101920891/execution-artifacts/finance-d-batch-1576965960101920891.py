import json,subprocess,sys,shutil,os
from pathlib import Path
os.umask(0o077)
B=Path('/root/mgs-agent/reports/meta-manual-payments-runs/manual-1576965960101920891');D=B/'card-history';D.mkdir(exist_ok=True)
for aid in sys.argv[1:]:
 assert not (D/(aid+'-receipt.json')).exists()
 cmd=['python3',str(B/'run.py'),'worker','read_pc1_billing_history.py','--pid','30276','--window-id','722154','--mode','read','--account-id',aid,'--history-scroll-ticks','5']
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=200);(B/('d-'+aid+'-read.log')).write_text(p.stdout+p.stderr)
 data=[json.loads(l)for l in p.stdout.splitlines()if l.startswith('{')][-1]
 for key,suffix in [('screenshot','.png'),('text_path','.txt'),('elements_path','-elements.json')]:
  if data.get(key) and Path(data[key]).exists():
   dest=D/(aid+suffix);shutil.copy2(data[key],dest);data[key]=str(dest)
 if p.returncode:
  (D/(aid+'-blocked.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2));print(json.dumps(data),flush=True);sys.exit(p.returncode)
 data['receipt_path']=str(D/(aid+'-receipt.json'));Path(data['receipt_path']).write_text(json.dumps(data,ensure_ascii=False,indent=2))
 print(json.dumps({k:data.get(k)for k in ['account_requested','read_at','receipt_path','screenshot','billing_excerpt','no_recent_spending_message']},ensure_ascii=False),flush=True)
