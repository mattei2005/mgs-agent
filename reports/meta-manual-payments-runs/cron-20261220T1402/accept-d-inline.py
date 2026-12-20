import json, os, re, sys
from pathlib import Path
from decimal import Decimal
from datetime import datetime
os.umask(0o077)
b=Path(__file__).parent
load=lambda p:json.loads(p.read_text())
slot=datetime.fromisoformat(load(b/'job-before.json')['last_dispatch']['scheduled_at'])
source=Path(os.getenv('MGS_D_PENDING_LOG',str(b/'refresh_workbook.log')))
pending={e['account_id'] for e in load(source).get('pending_ui',load(source).get('pending_ui_accounts',[]))}
variant=os.getenv('MGS_D_VARIANT','primary')
marker='\nDate\nPayment method\nAmount\nStatus\n'
keys=('date','method','amount','status')
for bm, aid, pay, observed in json.load(sys.stdin):
    assert bm=='155263197283282' and aid==pay and aid in pending
    d=b/'d'/aid/variant
    rp=d/'original.json'; r=load(rp)
    assert r['status']=='read' and r['account_requested']==aid and datetime.fromisoformat(r['read_at'])>slot
    text=d/(aid+'.txt'); ax=d/(aid+'-elements.json'); pic=d/(aid+'.png')
    assert text.is_file() and ax.is_file() and pic.is_file()
    payload=text.read_text()
    li=payload.split(marker,1)[1].split('\nView all activity',1)[0].splitlines()
    assert len(li)%4==0
    rows=[li[i:i+4] for i in range(0,len(li),4)]
    assert rows==observed, (aid, len(rows),len(observed))
    card=next(x for x in rows if x[3]=='Paid' and re.fullmatch(r'(MasterCard|Mastercard|American Express|Visa|Discover) ·+ \d{4}',x[1]))
    target=d/'verified-receipt.json'
    with target.open('x') as f: json.dump(r|{'screenshot':str(pic),'text_path':str(text),'elements_path':str(ax),'original_receipt':str(rp)},f,ensure_ascii=False)
    with (d/'visual.json').open('x') as f: json.dump({'business_id':bm,'asset_id':aid,'payment_account_id':pay,'transactions':[dict(zip(keys,x)) for x in rows],'latest_paid_card':dict(zip(keys,card))|{'amount':str(Decimal(card[2].replace('$','').replace(',','')))},'receipt':str(target)},f,ensure_ascii=False)
    print(aid, 'inline_ax_pixels_match', len(rows))
