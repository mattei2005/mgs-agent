import json,os,re,subprocess,sys
from pathlib import Path
from decimal import Decimal
os.umask(0o077)
B=Path(__file__).resolve().parent
I=(B/'interpreter.txt').read_text().strip()
C=json.loads((B/'contract-before.json').read_text())
aid,route,bm,asset,payment,*lines=sys.argv[1:]
assert aid==asset==payment and aid in C['account_ids'] and bm==C['business_id']
P=B/'d'/aid/route/'receipt.json'; R=json.loads(P.read_text()); assert R['status']=='read' and R['account_requested']==aid and Path(R['screenshot']).is_file()
assert json.loads((P.parent/'tab-cleanup.json').read_text())['status']=='own_tab_closed'
t=Path(R['text_path']).read_text().split('\nDate\nPayment method\nAmount\nStatus\n',1)[1].split('\nView all activity',1)[0].strip().splitlines()
rows=[]
for i,line in enumerate(lines):
 date,method,amount,status=line.split('|'); chunk=t[i*4:i*4+4]; assert len(chunk)==4
 assert (date,method,status)==(chunk[0],chunk[1],chunk[3]) and Decimal(amount)==Decimal(chunk[2].replace('$','').replace(',',''))
 rows.append(dict(date=date,method=method,amount=amount,status=status))
axrows=[t[i:i+4] for i in range(0,len(t)-3,4)]
def card(m):return bool(re.fullmatch(r'(MasterCard|Mastercard|American Express|Visa|Discover)\s+·+\s+\d{4}',m))
p=next(v for v in rows if card(v['method']) and v['status']=='Paid'); first=next(v for v in axrows if card(v[1]) and v[3]=='Paid');assert p['date']==first[0] and p['method']==first[1] and Decimal(p['amount'])==Decimal(first[2].replace('$','').replace(',',''))
v={'business_id':bm,'asset_id':asset,'payment_account_id':payment,'receipt':str(P),'latest_paid_card':p,'transactions':rows,'authentication_gate':False,'page_error':False}
with (B/'d'/aid/'visual.json').open('x') as f:json.dump(v,f,ensure_ascii=False,indent=2)
with (B/f'd-{aid}-publish.log').open('x') as o,(B/f'd-{aid}-publish.stderr').open('x') as e:r=subprocess.run([I,str(B/'run.py'),'worker','record_pc1_proof.py','--receipt',str(P),'--verified-account-id',aid,'--verified-business-id',bm,'--visual-account-verified'],stdout=o,stderr=e,timeout=75)
print((B/f'd-{aid}-publish.log').read_text()); sys.exit(r.returncode)
