import hashlib, json, os, sys
from pathlib import Path
from decimal import Decimal
os.umask(0o077)
r=Path(__file__).parent
h=Path(json.loads((r/'prepare.log').read_text())['run_dir'])
c=json.loads((r/'contract-before.json').read_text())
m=h/'visual-verification.json'
v=json.loads(m.read_text()) if m.exists() else dict(verified_account_ids=[],accounts_list_checks={},artifact_sha256={})
t={a['account_id']:a for a in json.loads((h/'targets.json').read_text())}
assert set(t)==set(c['pay_now_account_ids'])
for aid,name,balance,bm,header in json.loads(sys.argv[1]):
 assert aid in t and name==t[aid]['name'] and aid not in v['verified_account_ids']
 x=json.loads((h/(aid+'-receipt.json')).read_text()); p=Path(x['screenshot']); a=Path(x['text_path'])
 assert p==h/(aid+'.png') and a==h/(aid+'.txt')
 assert (aid,name,balance.replace('$','').replace(',',''),bm,header)==(x['account_id'],x['name'],x['amount'],c['business_id'],'Outstanding balance')
 assert x['source']=='accounts_list_outstanding_balance' and x['row_label'] in a.read_text().splitlines() and x['row_label'].startswith(f'{name} ID: {aid} ') and x['row_label'].endswith(' '+balance)
 v['accounts_list_checks'][aid]=dict(valid_billing_list=True,business_id=bm,row_account_id=aid,name=name,balance_usd=x['amount'],balance_label=header,authority_message_id='1570815017794674749')
 v['artifact_sha256'][aid]={str(z.name):hashlib.sha256(z.read_bytes()).hexdigest() for z in (p,a)}
 v['verified_account_ids'].append(aid)
assert set(v['verified_account_ids'])==set(v['accounts_list_checks'])==set(v['artifact_sha256'])
for items in v['artifact_sha256'].values():
 for f,sum_ in items.items(): assert hashlib.sha256((h/f).read_bytes()).hexdigest()==sum_
q=m.with_suffix('.tmp');q.write_text(json.dumps(v,ensure_ascii=False,indent=2));q.replace(m)
print(dict(verified=len(v['verified_account_ids']),target=len(t),complete=set(t)==set(v['verified_account_ids'])))
