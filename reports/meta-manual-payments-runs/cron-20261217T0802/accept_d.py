import json, os, re, sys
from pathlib import Path
from datetime import datetime
from decimal import Decimal
os.umask(0o077)
b = Path(__file__).resolve().parent
load = lambda p: json.loads(p.read_text())
visual = json.load(sys.stdin)
pending = {v['account_id']: v['name'] for v in load(b/'api-initial.log')['pending_ui']}
for bm, asset, pay, selector, rows in visual:
    assert bm == '155263197283282' and asset == pay and asset in pending
    d = b/'d'/asset
    assert pending[asset].startswith(selector)
    def new(name, data, text=False):
        with (d/name).open('x') as f:
            if text: f.write(data)
            else: json.dump(data, f, ensure_ascii=False, indent=2)
    rp = d/(asset+'-receipt.json')
    prior = load(rp)
    assert prior['account_requested'] == asset and prior['status'] == 'read'
    assert datetime.fromisoformat(prior['read_at']) > datetime.fromisoformat('2026-12-17T08:02:00-05:00')
    ax = load(d/'activity-ax.json')['elements']
    assert sum(e.get('role')=='ComboBox' and e['label']==f'{pending[asset]} ({asset})' for e in ax)==1
    dates = 'Dec 11, 2026 – Dec 17, 2026'
    assert sum(e.get('role')=='Button' and e['label']==dates for e in ax)==1
    columns = (779, 1546, 1163, 1930)
    grid = {}
    for e in ax:
        if e.get('role')!='DataItem' or not e.get('bounds'): continue
        x,y,w,h = e['bounds']
        if x in columns and 500<y and y+h<=1390:
            cells = grid.setdefault(y,{})
            assert x not in cells
            label = e['label'].replace('\xa0',' ')
            if x==1546: label=re.sub(r'(?<=\d{4}) [A-Z0-9]{5,}$','',label)
            cells[x]=label
    assert [ [grid[y][x] for x in columns] for y in sorted(grid) ] == rows
    card = next((r for r in rows if r[3]=='Paid' and re.fullmatch(r'(MasterCard|Mastercard|American Express|Visa|Discover) ·+ \d{4}',r[1])),None)
    assert card is not None
    names = ('date','method','amount','status')
    latest = dict(zip(names,card)); latest['amount']=str(Decimal(latest['amount'].replace('$','').replace(',','')))
    new('sanitized-activity-projection.txt','\nDate\nPayment method\nAmount\nStatus\n'+'\n'.join(z for r in rows for z in r),text=True)
    verified = d/'verified-activity-receipt.json'
    new(verified.name,prior|{'text_path':str(d/'sanitized-activity-projection.txt'),'elements_path':str(d/'activity-ax.json'),'screenshot':str(d/'activity.png'),'no_recent_spending_message':False,'source':'payment_activity_grid_ax_pixels','original_receipt':str(rp)})
    new('visual.json',{'business_id':bm,'asset_id':asset,'payment_account_id':pay,'account_name':pending[asset],'account_selector_pixels':selector,'date_range_literal':dates,'transactions':[dict(zip(names,r)) for r in rows],'latest_paid_card':latest,'authentication_gate':False,'page_error':False,'receipt':str(verified)})
    print(asset, 'visual_ax_parity', len(rows))
