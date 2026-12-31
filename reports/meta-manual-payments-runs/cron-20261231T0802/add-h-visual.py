import json, os, sys
from decimal import Decimal
from pathlib import Path

os.umask(0o077)
root = Path(__file__).parent
prepared = Path(json.loads((root / 'prepare.log').read_text())['run_dir'])
manifest = prepared / 'visual-verification.json'
data = json.loads(manifest.read_text()) if manifest.exists() else {'verified_account_ids': [], 'accounts_list_checks': {}}
target = {x['account_id']: x for x in json.loads((prepared / 'targets.json').read_text())}
for line in sys.stdin:
    account, name, amount = line.rstrip('\n').split('|')
    r = json.loads((prepared / (account + '-receipt.json')).read_text())
    assert account == r['account_id'] and name == r['name'] == target[account]['name']
    assert r['source'] == 'accounts_list_outstanding_balance' and r['business_id'] == '155263197283282'
    assert Decimal(amount.replace(',', '').lstrip('$')) == Decimal(r['amount'])
    assert r['row_label'] in Path(r['text_path']).read_text() and Path(r['screenshot']).is_file()
    result = dict(valid_billing_list=True, business_id=r['business_id'], row_account_id=account, name=name, balance_usd=r['amount'], balance_label='Outstanding balance', authority_message_id='1570815017794674749')
    prev = data['accounts_list_checks'].setdefault(account, result)
    assert prev == result
    if account not in data['verified_account_ids']:
        data['verified_account_ids'].append(account)
assert set(data['verified_account_ids']) == set(data['accounts_list_checks']) <= set(target)
tmp = manifest.with_suffix('.tmp'); tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n'); os.replace(tmp, manifest)
assert json.loads(manifest.read_text()) == data
print('Visual verificados:', len(data['verified_account_ids']), '/', len(target))
