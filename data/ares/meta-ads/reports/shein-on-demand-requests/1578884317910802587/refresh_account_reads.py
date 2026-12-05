import concurrent.futures
import importlib.util
import json
from pathlib import Path

R = Path(__file__).parent
spec = importlib.util.spec_from_file_location('task', R / 'intraday.py')
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)
r = a.runner()
fields = 'id,account_id,name,status,effective_status,daily_budget,lifetime_budget,budget_remaining,bid_strategy'

def refresh_account(binding):
    aid = binding['account_id']
    p = R / aid
    cache = p / 'refresh-account-reads.json'
    wanted = set(a.d.load(p / 'selected.json'))
    if cache.exists():
        evidence = a.d.load(cache)
        assert evidence['account_id'] == aid and set(evidence['rows']) == wanted
        return evidence
    matches = {}
    if wanted:
        seen = set()
        params = {'fields': fields, 'limit': 100}
        for _ in range(150):
            page = r.graph('act_'+aid+'/campaigns', params)
            batch = [obj for obj in page['data'] if obj['id'] in wanted]
            assert len({obj['id'] for obj in batch}) == len(batch) and not ({obj['id'] for obj in batch} & matches.keys())
            matches.update((obj['id'], obj) for obj in batch)
            if set(matches) == wanted or not page.get('paging', {}).get('next'):
                break
            cursor = page['paging']['cursors']['after']
            assert cursor and cursor not in seen
            seen.add(cursor)
            params['after'] = cursor
        else:
            raise RuntimeError('REFRESH_ACCOUNT_PAGINATION_BOUND')
        for cid in sorted(wanted - matches.keys()):
            matches[cid] = r.graph(cid, {'fields': fields})
    cm = {obj['id']: obj for obj in a.d.load(p / 'campaigns.json')}
    for cid, obj in matches.items():
        assert obj['id'] == cid and obj['account_id'] == aid and obj['name'] == cm[cid]['name']
        assert obj['status'] and obj['effective_status']
    assert set(matches) == wanted
    evidence = {'account_id': aid, 'observed_at': a.d.now(), 'source': 'account-scoped Meta GET fallback after batch timeout', 'rows': matches}
    a.d.save(cache, evidence)
    return evidence

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    snapshots = list(pool.map(refresh_account, r.bindings))
assert {s['account_id'] for s in snapshots} == {b['account_id'] for b in r.bindings}
for s in snapshots:
    p = R / s['account_id']
    campaigns = a.d.load(p / 'campaigns.json')
    for obj in campaigns:
        if obj['id'] in s['rows']:
            fresh = s['rows'][obj['id']]
            for key in fields.split(','):
                if key in fresh:
                    obj[key] = fresh[key]
                else:
                    obj.pop(key, None)
    a.d.save(p / 'campaigns.json', campaigns)
    a.d.save(p / 'refresh-observed-at.json', {'observed_at': s['observed_at']})
print(json.dumps({'status':'REFRESH_VERIFIED', 'counts': [len(s['rows']) for s in snapshots]}), flush=True)
a.render(refresh=False)
