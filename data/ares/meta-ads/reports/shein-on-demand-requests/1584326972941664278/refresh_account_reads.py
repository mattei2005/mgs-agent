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
ordered = [(b['account_id'], cid) for b in r.bindings for cid in a.d.load(R / b['account_id'] / 'selected.json')]
assert len({cid for _, cid in ordered}) == len(ordered)
prior = {}
for start in range(0, len(ordered), 50):
    path = R / f'refresh-diagnostic-{start}.json'
    if not path.exists():
        continue
    evidence = a.d.load(path)
    assert len(evidence['responses']) == len(ordered[start:start+50])
    for (aid, cid), response in zip(ordered[start:start+50], evidence['responses']):
        if response['code'] != 200:
            continue
        obj = json.loads(response['body']) if isinstance(response['body'], str) else response['body']
        assert obj['id'] == cid and obj['account_id'] == aid
        prior[cid] = (obj, evidence['observed_at'])

def refresh_account(binding):
    aid = binding['account_id']
    p = R / aid
    cache = p / 'refresh-account-reads.json'
    wanted = set(a.d.load(p / 'selected.json'))
    if cache.exists():
        evidence = a.d.load(cache)
        assert evidence['account_id'] == aid and set(evidence['rows']) == wanted
        return evidence
    matches = {cid: prior[cid][0] for cid in wanted if cid in prior}
    pending = wanted - matches.keys()
    observed = {cid: prior[cid][1] for cid in matches}
    if pending:
        seen = set()
        params = {'fields': fields, 'limit': 100, 'filtering': json.dumps([{'field':'id','operator':'IN','value':sorted(pending)}])}
        for _ in range(150):
            page = r.graph('act_'+aid+'/campaigns', params)
            batch = page['data']
            assert all(obj['id'] in pending for obj in batch)
            assert len({obj['id'] for obj in batch}) == len(batch) and not ({obj['id'] for obj in batch} & matches.keys())
            matches.update((obj['id'], obj) for obj in batch)
            observed.update((obj['id'], a.d.now()) for obj in batch)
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
            observed[cid] = a.d.now()
    cm = {obj['id']: obj for obj in a.d.load(p / 'campaigns.json')}
    for cid, obj in matches.items():
        assert obj['id'] == cid and obj['account_id'] == aid and obj['name'] == cm[cid]['name']
        assert obj['status'] and obj['effective_status']
    assert set(matches) == set(observed) == wanted
    evidence = {'account_id': aid, 'observed_at': max(observed.values(), default=a.d.now()), 'source': 'persisted Meta batch plus filtered account GET for missing IDs', 'reused_batch_rows': len(wanted & prior.keys()), 'campaign_observed_at': observed, 'rows': matches}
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
