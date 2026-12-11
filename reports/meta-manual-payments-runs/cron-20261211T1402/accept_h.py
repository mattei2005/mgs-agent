import json, os, sys, re
from pathlib import Path
from decimal import Decimal
from datetime import datetime
os.umask(0o077)
b=Path(__file__).parent
h=Path(json.loads((b/'h_prepare.log').read_text())['run_dir'])
manifest=h/'visual-verification.json'
m=json.loads(manifest.read_text()) if manifest.exists() else {'verified_account_ids':[],'accounts_list_checks':{}}
for bm, header, aid, name, display in json.load(sys.stdin):
    assert bm=='155263197283282' and header=='Outstanding balance'
    assert re.fullmatch(r'[0-9]+',aid) and re.fullmatch(r'\$[0-9,]+\.\d{2}',display)
    t=next(x for x in json.loads((h/'targets.json').read_text()) if x['account_id']==aid)
    r=json.loads((h/(aid+'-receipt.json')).read_text()); ax=json.loads((h/(aid+'-elements.json')).read_text())
    value=display[1:].replace(',','')
    assert t['name']==r['name']==name and r['business_id']==bm and r['account_id']==aid and r['amount']==value
    assert r['source']=='accounts_list_outstanding_balance' and datetime.fromisoformat(r['read_at'])>datetime.fromisoformat('2026-12-11T14:02:00-05:00')
    assert sum(e['label']==r['row_label'] for e in ax['elements'] if e.get('role')=='DataItem')==1
    assert Path(r['screenshot']).is_file() and Decimal(value)>=0
    m['accounts_list_checks'][aid]={'valid_billing_list':True,'business_id':bm,'row_account_id':aid,'name':name,'balance_usd':value,'balance_label':header,'authority_message_id':'1570815017794674749'}
m['verified_account_ids']=sorted(m['accounts_list_checks']); tmp=manifest.with_suffix('.tmp'); tmp.write_text(json.dumps(m,ensure_ascii=False,indent=2)); os.replace(tmp,manifest); assert json.loads(manifest.read_text())==m; print({'H_pixels_ax_validated':len(m['verified_account_ids'])})
