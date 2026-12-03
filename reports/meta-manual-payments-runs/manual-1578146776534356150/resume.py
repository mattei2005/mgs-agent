import fcntl, json, os, re, runpy, shutil, sys
from datetime import datetime
from pathlib import Path

os.umask(0o077)
B = Path(__file__).parent
ROOT = Path('/root/mgs-agent')
H = ROOT / 'data/meta-manual-payments'
R = Path(shutil.which('hermes')).resolve().parents[2]
S = Path('/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts')
sys.path.insert(0, str(R))
from pm.environments import activate_dependencies
activate_dependencies(R)
sys.path.insert(0, str(ROOT / 'scripts'))

def load(p):
    return json.loads(p.read_text())

def save(name, obj):
    with (B / name).open('x') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

c = load(H / 'digital-trust-workbook-contract.json')
j = next(x for x in load(Path('/root/.hermes/profiles/zeus/cron/jobs.json'))['jobs'] if x['id'] == c['cron_job_id'] == '2ee720363d7d')
assert j['enabled'] and not j.get('fire_claim') and j['schedule']['expr'] == c['cron_expression'] and j['timezone'] == c['schedule_timezone']
assert j['last_dispatch']['scheduled_at'] == '2026-12-03T14:02:00-05:00'
assert c['business_id'] == '155263197283282' and c['thread_id'] == '1563926766286803004' and not c['payments_authorized']
assert c['recurring_scope']['mode'] == 'active_tab_only' and not c['balance_views']['enabled']
ids = set(c['account_ids'])
assert len(ids) == len(c['account_ids']) and ids == set(c['recurring_scope']['account_ids']) and not ids & set(c['archived_account_ids'])
from mgs_automation_continuity import Queue
assert not any(c['cron_job_id'] in str(x.get('source','')) and x.get('owner') for x in Queue().open()), 'concurrent_recovery'
if sys.argv[1] == 'preflight':
    with (H/'writer.lock').open('a') as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    partial = load(B.parent / 'cron-20261203T1402/partial-financial-validation.json')
    assert partial['scheduled_at'] == j['last_dispatch']['scheduled_at'] and partial['fresh_h_count'] == 0 and partial['metrics_source_parity'] and partial['invoice_source_parity']
    assert set(partial['pending_h_ids']) == set(c['pay_now_account_ids']) <= ids
    p = B.parent / 'pay-now-20261203T140522534279'
    targets = load(p / 'targets.json')
    assert {t['account_id'] for t in targets} == set(partial['pending_h_ids']) and len(targets) == len(partial['pending_h_ids'])
    assert load(p/'pc1-surface.json')['window_id'] == load(H/'pc1-browser-surface.json')['window_id']
    save('request.json', {'source_message_id': '1578146776534356150', 'requested_at': '2026-12-03T20:31:52.075000+00:00', 'mode':'manual_continuation', 'prior_scheduled_at':partial['scheduled_at'], 'thread_id':c['thread_id'], 'accounts':c['account_ids'], 'pending_h_ids':partial['pending_h_ids'], 'payments_authorized':False})
    save('contract-before.json',c)
    save('job-before.json',j)
    h = B / 'h'
    h.mkdir(mode=0o700)
    for name in ('targets.json','prepare-snapshot.json','pc1-surface.json'):
        shutil.copy2(p / name, h / name)
    for name in ('api','invoices'):
        src = B.parent / 'cron-20261203T1402' / (name + '.log')
        shutil.copy2(src, B / (name + '.log'))
    print(json.dumps({'preflight':'ok','accounts':len(ids),'h_pending':len(targets),'next_run_at':j['next_run_at']}))
elif sys.argv[1] == 'baseline':
    import mgs_google_workspace_auth as g
    g.load_env()
    assert all(os.getenv(k)=='service_account' for k in ('ARES_DRIVE_AUTH_MODE','MGS_DRIVE_AUTH_PRIMARY','MGS_GOOGLE_SHEETS_AUTH_MODE','MGS_META_APP_ROLES_GOOGLE_AUTH_MODE'))
    sa = g.load_service_account()
    assert sa['project_id']=='mgs-core-prod' and sa['client_email']=='mgsagent@mgs-core-prod.iam.gserviceaccount.com' and sa['private_key']
    t = g.service_account_access_token()
    sheet_id = c['spreadsheet_id']
    st, d = g.api_json('GET','https://www.googleapis.com/drive/v3/files/'+sheet_id+'?supportsAllDrives=true&fields=id,capabilities(canEdit),trashed',t,quota_project='mgs-core-prod')
    assert st==200 and d['id']==sheet_id and d['capabilities']['canEdit'] and not d.get('trashed')
    st, w = g.api_json('GET','https://sheets.googleapis.com/v4/spreadsheets/'+sheet_id+'?includeGridData=true',t,quota_project='mgs-core-prod')
    assert st==200 and w['spreadsheetId']==sheet_id
    sheets={s['properties']['sheetId']:s for s in w['sheets']}
    assert set(c['recurring_scope']['frozen_sheet_ids']) <= set(sheets)
    a=sheets[c['sheet_id']]
    assert a['properties']['title']==c['sheet_title'] and not a['properties'].get('hidden')
    actual=[m[1] for page in a['data'] for row in page.get('rowData',[]) if (cs:=row.get('values')) and (m:=re.match(r'^ID da conta: (\d+)\b',cs[0].get('note','')))]
    assert len(actual)==len(ids) and set(actual)==ids
    save('drive-before.json',d)
    save('workbook-before.json',w)
    print(json.dumps({'drive_http':200,'sheets_http':200,'can_edit':True,'active_accounts':len(ids),'tabs':len(sheets)}))
elif sys.argv[1] == 'worker':
    name = sys.argv[2]
    assert name in {'publish_pay_now.py','read_pc1_accounts_uia.py','read_pc1_accounts_list.py','refresh_workbook.py','read_pc1_billing_history.py','read_pc1_history_uia.py','record_pc1_proof.py','validate_workbook_readonly.py'}
    from urllib.parse import unquote, urlparse
    import requests
    real = requests.Session.request
    def scoped_path(raw):
        path = unquote(raw)
        assert all(not segment.startswith('act_') or segment[4:] in ids for segment in path.split('/')), 'outside_account_scope'
    def guarded(self, method, url, *args, **kwargs):
        parsed = urlparse(url)
        if parsed.hostname == 'graph.facebook.com':
            if method.upper() == 'POST':
                assert name == 'refresh_workbook.py' and parsed.scheme == 'https' and parsed.path == '/v26.0/' and not parsed.query, 'meta_write_blocked'
                assert not args and not kwargs.get('json') and set(kwargs.get('data', {})) == {'access_token','batch'}, 'unexpected_graph_batch_form'
                batch = json.loads(kwargs['data']['batch'])
                assert isinstance(batch, list) and 1 <= len(batch) <= 40
                for item in batch:
                    assert set(item) == {'method','relative_url'} and item['method'] == 'GET', 'meta_batch_write_blocked'
                    child = urlparse(item['relative_url'])
                    assert not child.scheme and not child.netloc and '\\' not in child.path and '..' not in unquote(child.path).split('/'), 'unexpected_graph_child_path'
                    scoped_path(child.path)
            else:
                assert method.upper() == 'GET', 'meta_write_blocked'
                scoped_path(parsed.path)
        return real(self,method,url,*args,**kwargs)
    requests.Session.request = guarded
    sys.argv = [str(S/name), *sys.argv[3:]]
    runpy.run_path(str(S/name),run_name='__main__')
else:
    raise ValueError('unknown phase')
