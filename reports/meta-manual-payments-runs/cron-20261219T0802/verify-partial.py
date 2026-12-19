import fcntl, json, os, re, shutil, subprocess, sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

os.umask(0o077)
b = Path(__file__).resolve().parent
root = Path('/root/mgs-agent')
state = root/'data/meta-manual-payments'
repo = Path(shutil.which('hermes')).resolve().parents[2]
sys.path.insert(0, str(repo))
from pm.environments import activate_dependencies
activate_dependencies(repo)
sys.path[:0] = [str(root/'scripts'), '/root/.hermes/profiles/zeus/skills/ops/meta-manual-payments-planning/scripts']
from mgs_finance_continuity import read_workbook
from refresh_workbook import zone


def load(p):
    return json.loads(Path(p).read_text())


def save(p, data):
    with (b/p).open('x') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def index(sheet):
    out = {}
    for block in sheet.get('data', []):
        for row in block.get('rowData', []):
            vs = row.get('values', [])
            if vs and (m := re.match(r'^ID da conta: (\d+)\b', vs[0].get('note', ''))):
                assert m[1] not in out
                out[m[1]] = vs
    return out


def val(cell):
    return cell.get('userEnteredValue', {})


def amount(cell):
    return Decimal(str(val(cell)['numberValue']))


c = load(state/'digital-trust-workbook-contract.json')
c0 = load(b/'contract-before.json')
j0 = load(b/'job-before.json')
j = next(x for x in load('/root/.hermes/profiles/zeus/cron/jobs.json')['jobs'] if x['id'] == c['cron_job_id'])
assert j['fire_claim']['by'] == j0['fire_claim']['by'] and j['enabled']
assert all(j[k] == j0[k] for k in ('last_dispatch', 'schedule', 'timezone', 'next_run_at', 'deliver', 'origin', 'prompt'))
slot = j['last_dispatch']['scheduled_at']
assert datetime.fromisoformat(j['next_run_at']) > datetime.now().astimezone()
assert all(c[k] == c0[k] for k in ('recurring_scope', 'account_ids', 'pay_now_account_ids', 'archived_account_ids', 'balance_views', 'spreadsheet_id', 'sheet_id', 'h_source', 'month_since', 'month_until', 'payments_authorized'))
funding = load(b/'funding.log')
ivlog = load(b/'invoices.log')
inv = load(Path(ivlog['run_dir'])/'invoice-collection.json')
assert funding['status'] == 'regroup_validated' and not funding['changes'] and not funding['meta_writes'] and not funding['payments_executed']
assert inv == load(state/'september-invoice-ledger.json') and inv['invoice_period'] == c['invoice_current_period'] and ivlog['full_grid_readback'] and not ivlog['payments_executed']
alog = load(b/'api-initial.log')
apid = Path(alog['run_dir'])
plan = load(apid/'plan.json')
apirec = load(apid/'receipt.json')
assert apirec['full_grid_exact_readback'] and not apirec['meta_writes'] and not apirec['payment_actions']
assert alog['pending_ui'] == plan['pending_ui'] == apirec['pending_ui']
assert all(datetime.fromisoformat(x) > datetime.fromisoformat(slot) for x in (inv['collected_at'], plan['collected_at']))
struct = load(b/'structural-validation.log')
assert struct['status'] == 'snapshot_readback_pass' and struct['accounts'] == len(c['account_ids']) and struct['totals_validated_columns'] == ['F','G','H','I','J']
h = Path(load(b/'h_prepare.log')['run_dir'])
targets = load(h/'targets.json')
assert len(targets) == len(c['pay_now_account_ids']) and {x['account_id'] for x in targets} == set(c['pay_now_account_ids'])
assert not list(h.glob('*-receipt.json')) and not (h/'visual-verification.json').exists()
block = load(b/'h-batch1-retry.log')
assert block['status'] == 'blocked' and block['reason'] == 'facebook_passkey_reauthentication_required' and block['completed'] == 0
pic = Path(block['screenshot'])
assert pic.parent == h and pic.is_file()
ax = pic.with_suffix('.txt')
assert "If you don't have a passkey for Facebook on this device" in ax.read_text()
visual = load(b/'auth-visual.json')
assert visual['loaded_page_challenge'] and visual['domain_and_path'] == 'business.facebook.com/security/twofactor/reauth/' and not visual['unrelated_native_dialog_visible']
orig = load(b/'surface-visual.json')
assert orig['business_id'] == c['business_id'] and orig['chrome_tab_count'] == load(h/f'owned-tab-cleanup-{targets[0]["account_id"]}.json')['preserved_count']
assert load(h/f'owned-tab-cleanup-{targets[0]["account_id"]}.json')['closed_only_own_tab']
lease = json.loads(subprocess.run([sys.executable, str(root/'scripts/mgs-pc1-computer-use-lock.py'), 'status'], check=True, capture_output=True, text=True).stdout)
assert lease['ok'] and not lease['locked']
with (state/'writer.lock').open('a') as f:
    fcntl.flock(f, fcntl.LOCK_EX|fcntl.LOCK_NB)
    after = read_workbook(c)
    save('partial-full-workbook-readback.json', after)
    dledger = load(state/'pc1-card-ledger.json')['accounts']
    hledger = load(state/'pc1-pay-now-ledger.json')['accounts']
before = load(b/'workbook-before.json')
sid = c['sheet_id']
assert before['spreadsheetId'] == after['spreadsheetId'] == c['spreadsheet_id']
old = {x['properties']['sheetId']: x for x in before['sheets']}
new = {x['properties']['sheetId']: x for x in after['sheets']}
other = set(old)-{sid}
assert set(old) == set(new) and all(old[k] == new[k] for k in other), ('non_target_diff', [k for k in other if old[k] != new.get(k)])
assert set(c['recurring_scope']['frozen_sheet_ids']) <= other and any(new[k]['properties']['title'] == 'Sheet1' for k in other)
assert set(index(new[c['recurring_scope']['archive_sheet_id']])) == set(c['archived_account_ids'])
assert old[sid]['properties'] == new[sid]['properties']
a, z = index(new[sid]), index(old[sid])
assert set(a) == set(z) == set(c['account_ids']) == {r['id'] for r in plan['planned']}
d_blanks = []
for r in plan['planned']:
    k = r['id']
    vs, prior = a[k], z[k]
    assert [val(vs[i]).get('stringValue', '') for i in range(3)] == [r['name'], r['method'], r['default']], k
    assert all(vs[i] == prior[i] for i in (0,1,3,7)), ('preservation', k)
    for field, i in [('average_daily',6),('balance',8),('month_spend',9)]:
        assert amount(vs[i]) == Decimal(r[field]) and plan['collected_at'] in vs[i]['note'] and r['timezone'] in vs[i]['note'], (k,field)
    today = datetime.fromisoformat(plan['collected_at']).astimezone(zone(r['timezone'])).date()
    assert r['average_period'] == {'since': str(today-timedelta(days=3)), 'until': str(today-timedelta(days=1))}
    assert r['month_period'] == {'since': c['month_since'], 'until': str(min(today,date.fromisoformat(c['month_until'])))}
    ii = inv['by_account'].get(k)
    if ii:
        expected = ii['invoice'] if Decimal(ii['due']) > 0 and ii['status'] != 'Paid' else None
        assert val(vs[4]).get('stringValue') == expected and amount(vs[5]) == Decimal(ii['due']) and inv['collected_at'] in vs[5]['note'], k
    else:
        assert not val(vs[4]) and val(vs[5]) == ({'numberValue':0} if r['method']=='Linha de crédito' else {}), k
    if k in c['pay_now_account_ids'] and val(vs[7]):
        hrow = hledger[k]
        assert amount(vs[7]) == Decimal(hrow['amount']) and hrow['read_at'] in vs[7]['note'] and hrow['source'] in vs[7]['note']
    dd = dledger.get(k, {})
    if val(vs[3]):
        card = dd['latest_card']
        assert card['status'] == 'Paid' and amount(vs[3]) == Decimal(card['amount']) and all(x in vs[3]['note'] for x in (dd['read_at'], card['date'], card['method'])), k
    else:
        assert not dd.get('latest_card'), k
        d_blanks.append({'account_id': k, 'name':r['name'], 'status':dd.get('status','no_historical_instrument_proof')})
assert {x['account_id'] for x in alog['pending_ui']} <= set(c['account_ids'])
r = {'status':'blocked_meta_passkey','business_refresh_complete':False,'execution_mode':'scheduled','scheduled_at':slot,'fire_claim_by':j['fire_claim']['by'],'verified_at':datetime.now().astimezone().isoformat(),'evidence':str(b/'partial-financial-validation.json'),'accounts':len(a),'fresh_metrics_count':len(plan['planned']),'api_run_dir':str(apid),'api_collected_at':plan['collected_at'],'invoice_run_dir':ivlog['run_dir'],'invoice_period':inv['invoice_period'],'invoice_pending':ivlog['unpaid_in_tab'],'invoice_due_usd':ivlog['tab_due_usd'],'fresh_h_count':0,'h_run_dir':str(h),'pending_h_account_ids':c['pay_now_account_ids'],'pending_ui':alog['pending_ui'],'historical_blank_d':d_blanks,'source_parity_cgij':True,'invoice_source_to_live_sheet_exact':True,'all_h_and_d_preserved':True,'other_sheet_data_unchanged':True,'other_sheets_count':len(other),'archived_accounts_preserved':len(c['archived_account_ids']),'structural_validation':struct,'lease_free':True,'auth_evidence':str(pic),'auth_verified_in_pixels':True,'auth_verified_in_ax':True,'payments_executed':0,'billing_changes':0,'meta_writes':0,'next_run_at':j['next_run_at'],'report_infra_status':'pending_due_to_cron_no_manual_delivery','delivery':'cron_auto_final_only'}
save('partial-financial-validation.json',r)
assert load(b/'partial-financial-validation.json') == r
print(json.dumps({k:r[k] for k in ('status','accounts','fresh_metrics_count','fresh_h_count','other_sheets_count','archived_accounts_preserved','lease_free')}))
