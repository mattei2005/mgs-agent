import json,sys
from pathlib import Path
from decimal import Decimal
H=Path('/root/mgs-agent/reports/meta-manual-payments-runs/pay-now-20261130T092235046634')
p=H/'visual-verification.json'
v=json.loads(p.read_text()) if p.exists() else {'verified_account_ids':[],'accounts_list_checks':{}}
for aid,name,amount in json.loads(sys.argv[1]):
 r=json.loads((H/(aid+'-receipt.json')).read_text());assert r['account_id']==aid and r['name']==name and Decimal(r['amount'])==Decimal(amount)
 v['accounts_list_checks'][aid]={'valid_billing_list':True,'business_id':'155263197283282','row_account_id':aid,'name':name,'balance_usd':amount,'balance_label':'Outstanding balance','authority_message_id':'1570815017794674749'}
 if aid not in v['verified_account_ids']:v['verified_account_ids'].append(aid)
p.write_text(json.dumps(v,ensure_ascii=False,indent=2));p.chmod(0o600)
print(json.dumps({'persisted_verified_h':len(v['verified_account_ids'])}))
