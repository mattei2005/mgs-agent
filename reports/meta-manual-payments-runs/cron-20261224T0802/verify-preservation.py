import fcntl, json, os, shutil, sys
from datetime import datetime
from pathlib import Path

os.umask(0o077)
b = Path(__file__).resolve().parent
root = Path('/root/mgs-agent')
state = root/'data/meta-manual-payments'
repo = Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0, str(repo))
from pm.environments import activate_dependencies
activate_dependencies(repo)
sys.path.insert(0, str(root/'scripts'))
from mgs_finance_continuity import account_rows, read_workbook, sorted_view
from mgs_automation_continuity import native_contract_hash


def load(path):
    return json.loads(Path(path).read_text())


c0 = load(b/'contract-before.json')
j0 = load(b/'job-before.json')
with (state/'writer.lock').open('a') as f:
    fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB)
    c = load(state/'digital-trust-workbook-contract.json')
    assert all(c[k] == c0[k] for k in ('recurring_scope','account_ids','pay_now_account_ids','archived_account_ids','balance_views','spreadsheet_id','sheet_id','h_source','month_since','month_until','payments_authorized'))
    j = next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id'] == c['cron_job_id'])
    assert j['fire_claim']['by'] == j0['fire_claim']['by'] and j['last_dispatch'] == j0['last_dispatch'] and native_contract_hash(j) == native_contract_hash(j0)
    before = load(b/'workbook-before.json')
    after = read_workbook(c,require_edit=True)
    with (b/'blocked-full-readback.json').open('x') as out:
        json.dump(after,out,ensure_ascii=False)
    assert after['spreadsheetId'] == before['spreadsheetId'] == c['spreadsheet_id']
    old = {x['properties']['sheetId']:x for x in before['sheets']}
    new = {x['properties']['sheetId']:x for x in after['sheets']}
    assert set(old)==set(new)
    gid = c['sheet_id']
    non_target = set(old)-{gid}
    archive_gid = c['recurring_scope']['archive_sheet_id']
    assert set(c['recurring_scope']['frozen_sheet_ids']) <= non_target and any(new[k]['properties']['title']=='Sheet1' for k in non_target)
    active = account_rows(new[gid]); archived = account_rows(new[archive_gid])
    assert set(active)==set(c['account_ids']) and set(archived)==set(c['archived_account_ids'])
    active_exact = old[gid]==new[gid]
    active_by_id = active_exact or sorted_view(old[gid])==sorted_view(new[gid])
    non_target_exact = all(old[k]==new[k] for k in non_target)
    r = {'status':'readback_complete','verified_at':datetime.now().astimezone().isoformat(),'scheduled_at':j['last_dispatch']['scheduled_at'],'active_accounts':len(active),'archived_accounts':len(archived),'active_exact':active_exact,'active_equal_up_to_filter_sort':active_by_id,'other_sheets_exact':non_target_exact,'other_sheets_count':len(non_target),'differing_non_target_tabs':[new[k]['properties']['title'] for k in non_target if old[k]!=new[k]],'next_run_at':j['next_run_at']}
    with (b/'blocked-preservation.json').open('x') as out:
        json.dump(r,out,ensure_ascii=False,indent=2)
    print(json.dumps(r,ensure_ascii=False))
