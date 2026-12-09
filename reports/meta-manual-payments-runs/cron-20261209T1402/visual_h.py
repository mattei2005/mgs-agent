import json, os, sys
from decimal import Decimal
from pathlib import Path
B=Path(__file__).resolve().parent
load=lambda p:json.loads(p.read_text())
H=Path(load(B/'h_prepare.log')['run_dir'])
M=H/'visual-verification.json'
m=load(M) if M.exists() else {'verified_account_ids':[],'accounts_list_checks':{}}
checks=m['accounts_list_checks']; targets={x['account_id']:x['name'] for x in load(H/'targets.json')}
for arg in sys.argv[1:]:
    aid,name,value=arg.split('|'); r=load(H/(aid+'-receipt.json')); amount=Decimal(value.replace(',','').removeprefix('$'))
    assert aid==r['account_id'] and targets[aid]==name==r['name'] and amount==Decimal(r['amount']) and r['business_id']=='155263197283282'
    assert Path(r['screenshot']).is_file() and Path(r['text_path']).is_file() and r['source']=='accounts_list_outstanding_balance'
    check={'valid_billing_list':True,'business_id':'155263197283282','row_account_id':aid,'name':name,'balance_usd':str(amount),'balance_label':'Outstanding balance','authority_message_id':'1570815017794674749'}
    assert aid not in checks or checks[aid]==check
    checks[aid]=check
m['verified_account_ids']=[x for x in targets if x in checks]
os.umask(0o077); tmp=M.with_suffix('.next'); tmp.write_text(json.dumps(m,ensure_ascii=False,indent=2)); tmp.replace(M)
print(json.dumps({'verified':len(checks),'total':len(targets),'missing':list(targets.keys()-checks.keys())}))
