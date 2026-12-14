import json, os, re, sys
from decimal import Decimal
from datetime import datetime
from pathlib import Path
os.umask(0o077)
b=Path(__file__).resolve().parent
load=lambda p:json.loads(Path(p).read_text())
c=load(b/'contract-before.json'); job=load(b/'job-before.json'); aid=sys.argv[1]; folder=b/'d'/aid
pending={p['account_id'] for x in [b/'api-initial.log',*b.glob('api-final-pending-*.log')] for p in (load(x).get('pending_ui') or load(x).get('pending_ui_accounts') or [])}
assert aid in pending and aid in c['account_ids']
rp=folder/(aid+'-receipt.json'); r=load(rp); d=json.load(sys.stdin)
assert r['account_requested']==aid==d['asset_id']==d['payment_account_id'] and d['business_id']==c['business_id'] and not d['authentication_gate'] and not d['page_error']
assert datetime.fromisoformat(r['read_at'])>datetime.fromisoformat(job['last_dispatch']['scheduled_at']) and Path(r['screenshot']).is_file()
assert (folder/(aid+'-tabs-after.json')).is_file()
text=Path(r['text_path']).read_text(); marker='\nDate\nPayment method\nAmount\nStatus\n'; assert marker in text
# Chrome's AX capture exposes the address-bar control but not its URL value.
# The identifiers are reconciled above from the independently inspected pixels;
# the visible transactions must still match AX exactly below.
ls=[x.strip() for x in text.split(marker,1)[1].split('\nView all activity',1)[0].splitlines() if x.strip()]; ax=[]
def norm(row):
 dt,method,amt,st=[row[k] for k in ('date','method','amount','status')]; datetime.strptime(dt,'%b %d, %Y')
 assert re.fullmatch(r'\$[-0-9,.]+',amt)
 return {'date':dt,'method':method,'amount':str(Decimal(amt[1:].replace(',',''))),'status':st}
for i in range(0,len(ls)-3,4):
 dt,method,amount,status=ls[i:i+4]
 if not re.fullmatch(r'[A-Za-z]{3} \d{1,2}, \d{4}',dt):break
 ax.append(norm(dict(zip(('date','method','amount','status'),(dt,method,amount,status)))))
pixels=[norm(x) for x in d['transactions']]; assert pixels and pixels==ax[:len(pixels)], (pixels,ax)
first=lambda events:next((a for a in events if a['status']=='Paid' and re.fullmatch(r'(MasterCard|Mastercard|American Express|Visa|Discover)\s+·+\s+\d{4}',a['method'])),None)
assert first(pixels)==first(ax)==norm(d['latest_paid_card'])
d['latest_paid_card']=norm(d['latest_paid_card']); d['receipt']=str(rp)
with (folder/'visual.json').open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2)
assert load(folder/'visual.json')==d
print({'account_id':aid,'verified_visual_rows':len(pixels),'first_paid_card_verified':True})
