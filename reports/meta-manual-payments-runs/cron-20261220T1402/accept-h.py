import json, os, sys, re
from pathlib import Path
from datetime import datetime
os.umask(0o077)
b=Path(__file__).parent
h=Path(json.loads((b/'publish_pay_now.log').read_text())['run_dir'])
slot=datetime.fromisoformat(json.loads((b/'job-before.json').read_text())['last_dispatch']['scheduled_at'])
contract=json.loads((b/'contract-before.json').read_text())
targets={x['account_id']:x for x in json.loads((h/'targets.json').read_text())}
assert set(targets)==set(contract['pay_now_account_ids'])
manifest=h/'visual-verification.json'
m=json.loads(manifest.read_text()) if manifest.exists() else {'verified_account_ids':[],'accounts_list_checks':{}}
for bm, header, aid, name, display in json.load(sys.stdin):
    assert bm==contract['business_id'] and header=='Outstanding balance'
    assert re.fullmatch(r'[0-9]+',aid) and re.fullmatch(r'\$[0-9,]+\.\d{2}',display)
    r=json.loads((h/(aid+'-receipt.json')).read_text())
    value=display[1:].replace(',','')
    assert targets[aid]['name']==r['name']==name and r['business_id']==bm and r['account_id']==aid and r['amount']==value, (aid,name,value)
    assert r['source']=='accounts_list_outstanding_balance' and datetime.fromisoformat(r['read_at'])>slot
    ax=Path(r['text_path']); assert ax==h/(aid+'.txt') and ax.read_text().splitlines().count(r['row_label'])==1
    assert Path(r['screenshot'])==h/(aid+'.png') and Path(r['screenshot']).is_file()
    evidence={'valid_billing_list':True,'business_id':bm,'row_account_id':aid,'name':name,'balance_usd':value,'balance_label':header,'authority_message_id':'1570815017794674749'}
    assert aid not in m['accounts_list_checks'] or m['accounts_list_checks'][aid]==evidence
    m['accounts_list_checks'][aid]=evidence
m['verified_account_ids']=sorted(m['accounts_list_checks']); tmp=manifest.with_suffix('.tmp'); tmp.write_text(json.dumps(m,ensure_ascii=False,indent=2)); os.replace(tmp,manifest); assert json.loads(manifest.read_text())==m; print({'H_pixels_ax_validated':len(m['verified_account_ids'])})
