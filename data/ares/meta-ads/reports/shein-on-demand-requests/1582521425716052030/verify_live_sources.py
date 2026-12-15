import json
from datetime import datetime
from pathlib import Path

root = Path(__file__).parent

def load(name):
    return json.loads((root / name).read_text())

q = load('request.json')
start = datetime.fromisoformat(q['started_at'])
expected = {b['account_id'] for b in q['bindings']}
assert len(expected) == len(q['bindings']) == 7
progress = load('collection-progress.json')
counts = {r['account_id']: r['campaigns'] for r in progress}
assert set(counts) == expected and len(progress) == len(expected)
cap = load('sb-visible-rps-capture.json')
assert cap['complete'] and cap['identity_Ares_visible'] and cap['currency'] == 'USD'
assert cap['data_date'] == q['date'] and datetime.fromisoformat(cap['observed_at']) >= start
last, all_rows = 0, []
for n, page in enumerate(cap['pages'], 1):
    displayed = load(f'rps-page-{n}.json')
    assert page == displayed['pagination'] and page['number'] == n
    assert page['total'] == cap['pages'][0]['total']
    assert page['start'] == last + 1 and page['start'] <= page['end'] <= page['total']
    assert page['matching_rows'] == len(displayed['rows']) <= page['end'] - page['start'] + 1
    last = page['end']
    all_rows.extend(displayed['rows'])
assert last == cap['pages'][-1]['total'] and all_rows == cap['rows']
ui = {(r['ACCOUNT_ID'].removeprefix('act_'), str(r['CAMPAIGN_ID'])) for r in all_rows}
assert len(ui) == len(all_rows) and {aid for aid, _ in ui} <= expected
checked = []
for aid in sorted(expected):
    selected = load(f'{aid}/selected.json')
    assert len(selected) == len(set(selected)) == counts[aid]
    for source in ('account','campaigns','insights','sb','delay','ads','adsets','daily'):
        assert load(f'{aid}/{source}.json') is not None
        assert datetime.fromisoformat(load(f'{aid}/{source}-observed-at.json')['observed_at']) >= start
    sb_today = {str(row['CAMPAIGN_ID']) for row in load(f'{aid}/sb.json') if str(row['DATE'])[:10] == q['date']}
    required = {(aid, cid) for cid in set(selected) & sb_today}
    assert required <= ui, (aid, sorted(required - ui))
    checked.append({'account_id': aid, 'selected': counts[aid], 'rps_required_and_covered': len(required)})
result = {'status': 'PASS', 'request_id': q['source_message_id'], 'pages': len(cap['pages']), 'rps_rows': len(ui), 'accounts': checked}
(root/'live-sources-qa.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result))
