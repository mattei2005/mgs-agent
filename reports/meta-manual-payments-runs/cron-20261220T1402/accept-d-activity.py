import json,os,sys,re
from pathlib import Path
from datetime import datetime
from decimal import Decimal
os.umask(0o077)
b=Path(__file__).parent
load=lambda p:json.loads(p.read_text())
date_filter,bm,aid,payment,selector,observed=json.load(sys.stdin)
c=load(b/'contract-before.json'); pending={r['account_id']:r['name'] for r in load(b/'refresh_workbook.log')['pending_ui']}
assert bm==c['business_id'] and aid==payment and pending[aid]==selector and aid in c['account_ids']
d=b/'d'/aid/'activity'; initial=d/'original.json'; failure=load(initial)
assert failure['status']=='blocked' and failure['reason']=='billing_page_not_verified'
ax=d/(aid+'-elements.json'); pic=d/(aid+'.png')
assert pic.stat().st_mtime_ns==Path(failure['screenshot']).stat().st_mtime_ns
read_at=datetime.fromtimestamp(pic.stat().st_mtime).astimezone()
assert read_at > datetime.fromisoformat(load(b/'job-before.json')['last_dispatch']['scheduled_at'])
es=load(ax)['elements']
assert sum(e['role']=='ComboBox' and e['label']==f'{selector} ({aid})' for e in es)==1
assert sum(e['role']=='Button' and e['label']==date_filter for e in es)==1
positions=(779,1546,1163,1930); grid={}
for e in es:
    if e['role']!='DataItem' or not e.get('bounds'): continue
    x,y,w,h=e['bounds']
    if x not in positions or not 500<y or y+h>1390: continue
    row=grid.setdefault(y,{})
    assert x not in row
    label=e['label'].replace('\xa0',' ')
    if x==1546: label=re.sub(r'(?<=\d{4}) [A-Z0-9]{5,}$','',label)
    row[x]=label
rows=[[grid[y][x] for x in positions] for y in sorted(grid)]
assert rows==observed
card=next(r for r in rows if r[3]=='Paid' and re.fullmatch(r'(MasterCard|Mastercard|American Express|Visa|Discover) ·+ \d{4}',r[1]))
text=d/'activity-projection.txt'; receipt=d/'verified-receipt.json'
with text.open('x') as f:f.write('\nDate\nPayment method\nAmount\nStatus\n'+'\n'.join(z for r in rows for z in r))
with receipt.open('x') as f:json.dump({'status':'read','read_at':read_at.isoformat(),'screenshot':str(pic),'text_path':str(text),'elements_path':str(ax),'account_requested':aid,'original_receipt':str(initial),'no_recent_spending_message':False,'source':'payment_activity_grid_ax_pixels','time_source':'preserved capture timestamp','original_worker_terminal_status':failure['status']},f,ensure_ascii=False)
keys=('date','method','amount','status')
with (d/'visual.json').open('x') as f:json.dump({'business_id':bm,'asset_id':aid,'payment_account_id':payment,'date_filter':date_filter,'transactions':[dict(zip(keys,r)) for r in rows],'latest_paid_card':dict(zip(keys,card))|{'amount':str(Decimal(card[2].replace('$','').replace(',','')))},'receipt':str(receipt)},f,ensure_ascii=False)
print('activity selector, period, identity and full on-screen grid validated')
