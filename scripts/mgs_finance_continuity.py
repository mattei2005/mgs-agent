"""Delivery-only adapter for the frozen Digital Trust recovery.

Never recollects Meta/PC1 or writes Sheets. Independent observation requires
exact live workbook parity and GET of the persisted, frozen source-thread report.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import time
from zoneinfo import ZoneInfo

from mgs_automation_continuity import native_contract_hash
from mgs_dtr_continuity import atomic

BASE = Path('/root/mgs-agent')
KEY = '9f77ed97faf39eb7de4ba1b3'
JOB = '2ee720363d7d'
SOURCE = 'native:zeus:' + JOB
THREAD = '1563926766286803004'
HASH = 'c65030328baacc9d414c5d3346f1a31a98a24fede8e56d2a4523d5561366f682'
RUN = Path('reports/meta-manual-payments-runs/cron-20261108T2102')
RECOVERIES = {
    KEY: (RUN, 'recovery-final-workbook-0114.json'),
    '6a8f887c7ddb0077beeeb05b': (
        Path('reports/meta-manual-payments-runs/cron-20261109T0802'),
        'recovery-final-workbook-1042.json'),
    'ebaa2482101e0f4757c25454': (
        Path('reports/meta-manual-payments-runs/cron-20261118T0802'),
        'recovery-final-workbook.json'),
}
CURRENT_KEY = 'ebaa2482101e0f4757c25454'
CURRENT_HASH = '825a7653aa8782fbbe23c0d2167eac26cfe36f00bad778f0146d9f746bffd921'
CURRENT_SLOT = '2026-11-18T08:02:00-05:00'
DEC22_KEY = 'de25ea414b2dddfb7159a29b'
DEC22_SLOT = '2026-12-22T21:02:00-05:00'
DEC22_HASH = 'acaa2c40edc57be8333b82dffec0c5e52a1faf8bbcbf798aa072184bc4685974'
DEC22_SOURCE = SOURCE + ':20261222T2102'
DEC22_RUN = Path('reports/meta-manual-payments-runs/cron-20261222T2102')
DEC22_QUEUE = Path('/root/.hermes/shared/automation-continuity')
DEC22_NOTICE = '1585116935446597665'
DEC22_GID = 794137639
RECOVERIES[DEC22_KEY] = (DEC22_RUN, 'recovery-final-workbook.json')
DEC23_KEY = 'be47aa1e56cd01056e0d454b'
DEC23_SLOT = '2026-12-23T14:02:00-05:00'
DEC23_HASH = DEC22_HASH
DEC23_SOURCE = SOURCE + ':20261223T1402'
DEC23_RUN = Path('reports/meta-manual-payments-runs/cron-20261223T1402')
DEC23_NOTICE = '1585373135237287957'
RECOVERIES[DEC23_KEY] = (DEC23_RUN, 'recovery-final-workbook.json')
DEC23_MORNING_KEY = 'b2bbfd7acaf9f2e3c9e96304'
DEC23_MORNING_SLOT = '2026-12-23T08:02:00-05:00'
DEC23_MORNING_SOURCE = SOURCE + ':20261223T0802'
DEC23_MORNING_RUN = Path('reports/meta-manual-payments-runs/cron-20261223T0802')
DEC23_MORNING_NOTICE = '1585282929934733444'
RECOVERIES[DEC23_MORNING_KEY] = (DEC23_MORNING_RUN, 'recovery-final-workbook.json')
DEC23_EVENING_KEY = '70803e7c8ec48f5c06842f06'
DEC23_EVENING_SLOT = '2026-12-23T21:02:00-05:00'
DEC23_EVENING_SOURCE = SOURCE + ':20261223T2102'
DEC23_EVENING_NOTICE = '1585478509134876754'
DEC23_EVENING_RUN = DEC22_QUEUE / 'runs' / DEC23_EVENING_KEY
RECOVERIES[DEC23_EVENING_KEY] = (DEC23_EVENING_RUN, 'attempt10-final-workbook.json')
DEC21_KEY = '1ae37902058212361e866174'
DEC21_SLOT = '2026-12-21T21:02:00-05:00'
DEC21_SOURCE = SOURCE + ':20261221T2102'
DEC21_NOTICE = '1584753968167260162'
DEC21_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261221T2102')
DEC21_RUN = DEC22_QUEUE / 'runs' / DEC21_KEY
RECOVERIES[DEC21_KEY] = (DEC21_RUN, 'resume-safe-attempt163-live-workbook.json')
DEC22_MORNING_KEY = '3d06d183235ab5fafa66e24f'
DEC22_MORNING_SLOT = '2026-12-22T08:02:00-05:00'
DEC22_MORNING_SOURCE = SOURCE + ':20261222T0802'
DEC22_MORNING_NOTICE = '1584919983253618883'
DEC22_MORNING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261222T0802')
DEC22_MORNING_RUN = DEC22_QUEUE / 'runs' / DEC22_MORNING_KEY
RECOVERIES[DEC22_MORNING_KEY] = (DEC22_MORNING_RUN, 'resume-safe-attempt99-live-workbook.json')
DEC24_MORNING_KEY = '6c317d85fd8f837a6724e043'
DEC24_MORNING_SLOT = '2026-12-24T08:02:00-05:00'
DEC24_MORNING_SOURCE = SOURCE + ':20261224T0802'
DEC24_MORNING_NOTICE = '1585646021076324352'
DEC24_MORNING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261224T0802')
DEC24_MORNING_RUN = DEC22_QUEUE / 'runs' / DEC24_MORNING_KEY
RECOVERIES[DEC24_MORNING_KEY] = (DEC24_MORNING_RUN, 'same-slot-final-workbook.json')
DEC22_AFTERNOON_KEY = '0f305ba4a28f62c1b4fe17a0'
DEC22_AFTERNOON_RUN = DEC22_QUEUE / 'runs' / DEC22_AFTERNOON_KEY
DEC22_AFTERNOON_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261222T1402')
RECOVERIES[DEC22_AFTERNOON_KEY] = (DEC22_AFTERNOON_RUN, 'historical-final-workbook.json')
DEC26_MORNING_KEY = 'd79edbded95cd5382535ea6e'
DEC26_MORNING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261226T0802')
DEC26_MORNING_RUN = DEC22_QUEUE / 'runs' / DEC26_MORNING_KEY
DEC26_MORNING_SUCCESSOR = '2026-12-26T21:02:00-05:00'
RECOVERIES[DEC26_MORNING_KEY] = (DEC26_MORNING_RUN, 'historical-final-workbook.json')
DEC26_EVENING_KEY = 'd1ffafa6df48748dfe3feee7'
DEC26_EVENING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261226T2102')
DEC26_EVENING_RUN = DEC22_QUEUE / 'runs' / DEC26_EVENING_KEY
RECOVERIES[DEC26_EVENING_KEY] = (DEC26_EVENING_RUN, 'd-canonical-publication/all-tabs-after.json')
DEC25_EVENING_KEY = '95c0fc0195c3eb8265be07d8'
DEC25_EVENING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261225T2102')
DEC25_EVENING_RUN = DEC22_QUEUE / 'runs' / DEC25_EVENING_KEY
RECOVERIES[DEC25_EVENING_KEY] = (DEC25_EVENING_RUN, 'historical-final-workbook.json')
DEC25_AFTERNOON_KEY = '5f87d9298eccedfd899dfa49'
DEC25_AFTERNOON_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261225T1402')
DEC25_AFTERNOON_RUN = DEC22_QUEUE / 'runs' / DEC25_AFTERNOON_KEY
RECOVERIES[DEC25_AFTERNOON_KEY] = (DEC25_AFTERNOON_RUN, 'historical-final-workbook.json')
DEC25_MORNING_KEY = 'db49293dcadaf95caceb0b3e'
DEC25_MORNING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261225T0802')
DEC25_MORNING_RUN = DEC22_QUEUE / 'runs' / DEC25_MORNING_KEY
RECOVERIES[DEC25_MORNING_KEY] = (DEC25_MORNING_RUN, 'historical-final-workbook.json')
DEC26_AFTERNOON_KEY = 'f827493fed9a9ee8c415fb58'
DEC26_AFTERNOON_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261226T1402')
DEC26_AFTERNOON_RUN = DEC22_QUEUE / 'runs' / DEC26_AFTERNOON_KEY
RECOVERIES[DEC26_AFTERNOON_KEY] = (DEC26_AFTERNOON_RUN, 'historical-final-workbook.json')
DEC24_EVENING_KEY = '1466d3beca1a2c48859c324c'
DEC24_EVENING_NATIVE_RUN = Path('reports/meta-manual-payments-runs/cron-20261224T2102')
DEC24_EVENING_RUN = DEC22_QUEUE / 'runs' / DEC24_EVENING_KEY
RECOVERIES[DEC24_EVENING_KEY] = (DEC24_EVENING_RUN, 'historical-final-workbook.json')
DEC26_PRIOR_SCOPES = (DEC24_EVENING_KEY, DEC25_MORNING_KEY, DEC25_AFTERNOON_KEY, DEC25_EVENING_KEY, DEC26_AFTERNOON_KEY)
DEC26_SUCCESSOR_SCOPES = (*DEC26_PRIOR_SCOPES, DEC26_MORNING_KEY, DEC26_EVENING_KEY)
HISTORICAL_FINANCE = {
    DEC21_KEY: (DEC21_NATIVE_RUN, 'resume-safe-attempt163-'),
    DEC22_MORNING_KEY: (DEC22_MORNING_NATIVE_RUN, 'resume-safe-attempt99-'),
    DEC22_AFTERNOON_KEY: (DEC22_AFTERNOON_NATIVE_RUN, 'resume-safe-attempt107-'),
    DEC26_MORNING_KEY: (DEC26_MORNING_NATIVE_RUN, ''),
    DEC26_EVENING_KEY: (DEC26_EVENING_NATIVE_RUN, ''),
    DEC25_MORNING_KEY: (DEC25_MORNING_NATIVE_RUN, ''),
    DEC25_AFTERNOON_KEY: (DEC25_AFTERNOON_NATIVE_RUN, ''),
    DEC25_EVENING_KEY: (DEC25_EVENING_NATIVE_RUN, ''),
    DEC26_AFTERNOON_KEY: (DEC26_AFTERNOON_NATIVE_RUN, ''),
    DEC24_EVENING_KEY: (DEC24_EVENING_NATIVE_RUN, ''),
}
SEPARATE_FINANCE_DELIVERY = (DEC23_EVENING_KEY, DEC24_MORNING_KEY, *HISTORICAL_FINANCE)
ACTIVE_OCCURRENCES = {
    DEC22_KEY: (DEC22_SOURCE, DEC22_HASH, DEC22_SLOT, DEC22_NOTICE),
    DEC23_KEY: (DEC23_SOURCE, DEC23_HASH, DEC23_SLOT, DEC23_NOTICE),
    DEC23_MORNING_KEY: (DEC23_MORNING_SOURCE, DEC23_HASH, DEC23_MORNING_SLOT, DEC23_MORNING_NOTICE),
    DEC23_EVENING_KEY: (DEC23_EVENING_SOURCE, DEC23_HASH, DEC23_EVENING_SLOT, DEC23_EVENING_NOTICE),
    DEC21_KEY: (DEC21_SOURCE, DEC22_HASH, DEC21_SLOT, DEC21_NOTICE),
    DEC22_MORNING_KEY: (DEC22_MORNING_SOURCE, DEC22_HASH, DEC22_MORNING_SLOT, DEC22_MORNING_NOTICE),
    DEC24_MORNING_KEY: (DEC24_MORNING_SOURCE, DEC22_HASH, DEC24_MORNING_SLOT, DEC24_MORNING_NOTICE),
    DEC22_AFTERNOON_KEY: (SOURCE + ':20261222T1402', DEC22_HASH, '2026-12-22T14:02:00-05:00', '1585010691289382973'),
    DEC26_MORNING_KEY: (SOURCE + ':20261226T0802', DEC22_HASH, '2026-12-26T08:02:00-05:00', '1586369599836786809'),
    DEC26_EVENING_KEY: (SOURCE + ':20261226T2102', DEC22_HASH, DEC26_MORNING_SUCCESSOR, '1586565852260466781'),
    DEC25_MORNING_KEY: (SOURCE + ':20261225T0802', DEC22_HASH, '2026-12-25T08:02:00-05:00', '1586007529253642313'),
    DEC25_AFTERNOON_KEY: (SOURCE + ':20261225T1402', DEC22_HASH, '2026-12-25T14:02:00-05:00', '1586098040861630604'),
    DEC25_EVENING_KEY: (SOURCE + ':20261225T2102', DEC22_HASH, '2026-12-25T21:02:00-05:00', '1586203470069895179'),
    DEC26_AFTERNOON_KEY: (SOURCE + ':20261226T1402', DEC22_HASH, '2026-12-26T14:02:00-05:00', '1586460213672804392'),
    DEC24_EVENING_KEY: (SOURCE + ':20261224T2102', DEC22_HASH, '2026-12-24T21:02:00-05:00', '1585841798918447315'),
}


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dec22_credit_proof(contract):
    """A proven credit excludes one event; it never advances a card cutoff."""
    if (contract.get('sheet_id'), contract.get('business_id'), contract.get('thread_id')) != (DEC22_GID, '155263197283282', THREAD):
        return None
    try:
        root = DEC22_QUEUE / 'runs' / DEC22_KEY
        proof = load(root / 'resume-safe-attempt51-d-final-credit-readback.json')
        graph = load(root / 'resume-safe-attempt50-last-d-exact-event.json')
        aid, event = proof['account_id'], graph['event']
        if (aid != graph['account_id'] or aid not in contract['account_ids']
                or (proof['operation_key'], proof['business_id'], proof['asset_id'], proof['payment_account_id']) != (DEC22_KEY, contract['business_id'], aid, aid)
                or (proof['method'], proof['provider_status'], proof['ax_and_pixels_verified'], proof['status']) != ('Ad credit', 'Paid', True, 'classified_non_card_no_sheet_write')
                or (event['event_time'], event['transaction_ref_saved_for_private_reconciliation'], event['currency']) != (proof['event_time'], proof['ref'], 'USD')
                or Decimal(proof['amount_usd']) * 100 != Decimal(str(event['new_value']))
                or len(proof['evidence']) != 2 or {Path(p).suffix for p in proof['evidence']} != {'.png', '.json'}
                or any(not Path(p).resolve().is_relative_to(root) or sha(p) != h for p, h in proof['evidence'].items())):
            return None
        return proof
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation):
        return None


def matches_non_card_event(proof, business_id, account_id, event):
    if not proof or (business_id, account_id, event.get('event_type'), event.get('event_time')) != (
            proof['business_id'], proof['account_id'], 'ad_account_billing_charge', proof['event_time']):
        return False
    try:
        raw = event['extra_data']
        data = json.loads(raw) if isinstance(raw, str) else raw
        refs = set(re.findall(r'(?<![0-9-])[0-9]{10,}-[0-9]{10,}(?![0-9-])', json.dumps(data)))
        return (refs == {proof['ref']} and data.get('currency') == 'USD'
                and Decimal(str(data['new_value'])) == Decimal(proof['amount_usd']) * 100)
    except (KeyError, ValueError, InvalidOperation, TypeError, AttributeError):
        return False


def require_dec22_owner(base, contract):
    return require_active_owner(base, contract, key=DEC22_KEY)


def require_active_owner(base, contract, *, key):
    """Bind a recovery write to the actual live supervisor's one-shot session."""
    source_key, job_hash, slot, _ = ACTIVE_OCCURRENCES[key]
    profile = Path('/root/.hermes/profiles/zeus')
    job = next(j for j in load(profile / 'cron/jobs.json')['jobs'] if j['id'] == JOB)
    original_run = (DEC24_MORNING_NATIVE_RUN if key == DEC24_MORNING_KEY
                    else HISTORICAL_FINANCE[key][0] if key in HISTORICAL_FINANCE else RECOVERIES[key][0])
    original = load(base / original_run / 'contract-before.json')
    core = ('account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views',
            'spreadsheet_id', 'sheet_id', 'business_id', 'h_source', 'month_since', 'month_until', 'payments_authorized')
    if (not scope(job, key=key) or any(contract[k] != original[k] for k in core)
            or (key in (DEC23_KEY, DEC23_MORNING_KEY, DEC24_MORNING_KEY, *HISTORICAL_FINANCE) and (job['origin'].get('user_id'), job['origin'].get('thread_id')) != ('344196393512075265', THREAD))):
        raise RuntimeError('Original finance contract or live claim changed')
    with sqlite3.connect(f'file:{DEC22_QUEUE}/queue.sqlite3?mode=ro', uri=True) as db:
        rows = list(db.execute('SELECT key, source_key, source, state, owner, lease_until FROM requests WHERE owner IS NOT NULL'))
        if key == DEC23_KEY:
            predecessor = db.execute('SELECT state, evidence FROM requests WHERE key=? AND source_key=?', (DEC22_KEY, DEC22_SOURCE)).fetchone()
            if not predecessor or predecessor[0] != 'completed_validated':
                raise RuntimeError('Predecessor still awaits independent verification; preserve its live workbook')
            ev = json.loads(predecessor[1] or '{}')
            if (ev.get('target'), ev.get('operation'), ev.get('slot'), ev.get('verified')) != (DEC22_SOURCE, DEC22_KEY, DEC22_SLOT, True):
                raise RuntimeError('Predecessor exact-scope verification missing')
    related = [r for r in rows if json.loads(r[2]).get('job_id') == JOB or json.loads(r[2]).get('origin_thread_id') == THREAD]
    if len(related) != 1:
        raise RuntimeError('Competing or missing finance recovery owner')
    actual_key, actual_source_key, serialized, state, owner, lease = related[0]
    source = json.loads(serialized)
    w = load(DEC22_QUEUE / 'runs' / key / 'worker.json')
    ps = Path('/proc', str(w['pid']), 'stat').read_text().rsplit(')', 1)[1].split()
    with sqlite3.connect(f'file:{profile}/state.db?mode=ro', uri=True) as db:
        sess = os.environ.get('HERMES_SESSION_ID', '')
        row = db.execute('SELECT source, started_at, ended_at FROM sessions WHERE id=?', (sess,)).fetchone()
        mode = 'reconcile_first' if key == DEC25_EVENING_KEY else 'resume_safe'
        msg = db.execute("SELECT instr(content,?), instr(content,?) FROM messages WHERE session_id=? AND role='user' ORDER BY id LIMIT 1", (key, 'modo obrigatório ' + mode, sess)).fetchone()
    if not (actual_key == key and actual_source_key == source_key and source['contract_hash'] == job_hash
            and source['scheduled_at'] == slot and source['origin_thread_id'] == THREAD and state == 'running' and lease > time.time()
            and w['state'] == 'running' and ps[0] != 'Z' and ps[19] == w['start_ticks'] and owner == 'supervisor:' + ps[1]
            and row and row[0] == 'oneshot' and row[2] is None and 0 <= row[1] - w['started'] < 30 and msg and msg[0]
            and (key not in (DEC23_KEY, DEC23_MORNING_KEY, DEC24_MORNING_KEY, *HISTORICAL_FINANCE) or msg[1])):
        raise RuntimeError('Finance recovery session does not own the exact occurrence')
    return job


def scope(job, *, key=KEY):
    expected_hash = ACTIVE_OCCURRENCES[key][1] if key in ACTIVE_OCCURRENCES else CURRENT_HASH if key == CURRENT_KEY else HASH
    return (job.get('id') == JOB and job.get('enabled') is True
            and job.get('state') not in ('paused', 'completed')
            and not job.get('fire_claim') and native_contract_hash(job) == expected_hash
            and (key != CURRENT_KEY or
                 (job.get('last_dispatch') or {}).get('scheduled_at') == CURRENT_SLOT)
            and (key not in HISTORICAL_FINANCE or (
                (job.get('origin') or {}).get('user_id'), (job.get('origin') or {}).get('thread_id'))
                == ('344196393512075265', THREAD))
            and (key not in DEC26_SUCCESSOR_SCOPES or (
                job.get('last_status') == 'ok'
                and (job.get('last_dispatch') or {}).get('scheduled_at') == DEC26_MORNING_SUCCESSOR))
            and (key != DEC23_EVENING_KEY or (
                (job.get('origin') or {}).get('user_id') == '344196393512075265'
                and (job.get('origin') or {}).get('thread_id') == THREAD
                and (job.get('last_dispatch') or {}).get('scheduled_at') == DEC23_EVENING_SLOT))
            and (key != DEC24_MORNING_KEY or (
                (job.get('origin') or {}).get('user_id') == '344196393512075265'
                and (job.get('origin') or {}).get('thread_id') == THREAD
                and (job.get('last_dispatch') or {}).get('scheduled_at') == DEC24_MORNING_SLOT)))


def active_source_matches(key, source_key, source):
    expected_source, job_hash, slot, _ = ACTIVE_OCCURRENCES[key]
    native_run = HISTORICAL_FINANCE[key][0] if key in DEC26_SUCCESSOR_SCOPES else None
    return ((source_key, source.get('contract_hash'), source.get('scheduled_at'), source.get('origin_thread_id')) == (
        expected_source, job_hash, slot, THREAD) and (native_run is None or (
        source.get('kind'), source.get('profile'), source.get('job_id'), source.get('thread_id'),
        source.get('authority_message_id'), source.get('checkpoint')) == (
        'native', 'zeus', JOB, THREAD, '1579207862499155989', str(BASE / native_run / 'checkpoint-partial.json'))))


def authored(sheet):
    # Ignore volatile effective values/formatting, not authored formulas or notes.
    result = {k: v for k, v in sheet.items() if k != 'data'}
    result['data'] = []
    for grid in sheet.get('data', []):
        rows = []
        for row in grid.get('rowData', []):
            cells = [{k: v for k, v in cell.items() if k in (
                'userEnteredValue', 'note', 'userEnteredFormat', 'textFormatRuns')}
                for cell in row.get('values', [])]
            while cells and not cells[-1]:
                cells.pop()
            rows.append({'values': cells} if cells else {})
        while rows and not rows[-1]:
            rows.pop()
        result['data'].append({'rowData': rows})
    return result


def read_workbook(contract, *, require_edit=False):
    import mgs_google_workspace_auth as g
    import os
    g.load_env()
    selectors = ('ARES_DRIVE_AUTH_MODE', 'MGS_DRIVE_AUTH_PRIMARY',
                 'MGS_GOOGLE_SHEETS_AUTH_MODE', 'MGS_META_APP_ROLES_GOOGLE_AUTH_MODE')
    if not all(os.getenv(k) == 'service_account' for k in selectors):
        raise ValueError('Google corporate authentication selectors mismatch')
    sa = g.load_service_account()
    if (sa['client_email'], sa['project_id']) != (
            'mgsagent@mgs-core-prod.iam.gserviceaccount.com', 'mgs-core-prod'):
        raise ValueError('Google corporate identity mismatch')
    token = g.service_account_access_token()
    if require_edit:
        code, drive = g.api_json('GET', 'https://www.googleapis.com/drive/v3/files/'
                                 + contract['spreadsheet_id'] + '?supportsAllDrives=true&fields=id,trashed,capabilities(canEdit)',
                                 token, quota_project='mgs-core-prod')
        if (code != 200 or drive.get('id') != contract['spreadsheet_id'] or drive.get('trashed')
                or drive.get('capabilities', {}).get('canEdit') is not True):
            raise ValueError('Drive file-level edit capability not verified: HTTP ' + str(code))
    code, book = g.api_json('GET', 'https://sheets.googleapis.com/v4/spreadsheets/'
                           + contract['spreadsheet_id'] + '?includeGridData=true',
                           token, quota_project='mgs-core-prod')
    if code != 200:
        raise ValueError('Live workbook read unavailable: HTTP ' + str(code))
    return book


def sorted_view(sheet):
    """Compare complete account rows by ID only inside unchanged filter range.

    Preserve formulas, notes, formatting, group boundaries and all non-account
    rows. A concurrent user sort is not permission to overwrite their layout.
    """
    import copy
    result = copy.deepcopy(sheet)
    filt = result.get('basicFilter', {})
    specs = filt.pop('sortSpecs', [])
    bounds = filt.get('range', {})
    for spec in specs:
        if (set(spec) != {'dimensionIndex', 'sortOrder'}
                or spec['sortOrder'] not in ('ASCENDING', 'DESCENDING')
                or not bounds.get('startColumnIndex', 0) <= spec['dimensionIndex'] < bounds.get('endColumnIndex', 0)):
            raise ValueError('Unsupported concurrent filter change')
    start, end = bounds.get('startRowIndex', 0), bounds.get('endRowIndex', 0)
    for grid in result.get('data', []):
        rows = grid.get('rowData', [])
        indices = []
        for i, row in enumerate(rows):
            cells = row.get('values', [])
            match = re.search(r'^ID da conta: (\d+)\b', cells[0].get('note', '')) if cells else None
            if match and start <= i + grid.get('startRow', 0) < end:
                indices.append((i, match[1], row))
        ordered = sorted(indices, key=lambda x: x[1])
        for (index, _, _), (_, _, row) in zip(indices, ordered):
            rows[index] = row
    return result


def account_rows(sheet):
    result = {}
    for grid in sheet['data']:
        for row in grid.get('rowData', []):
            cells = row.get('values', [])
            match = re.match(r'^ID da conta: (\d+)\b', cells[0].get('note', '')) if cells else None
            if match:
                aid = match[1]
                if aid in result:
                    raise ValueError('Duplicate workbook account: ' + aid)
                result[aid] = cells
    return result


def dec23_reconciled_inputs(base, contract):
    root = base / DEC23_RUN
    checkpoint_path = DEC22_QUEUE / 'runs' / DEC23_KEY / 'resume-safe-reconciliation-attempt-16.json'
    checkpoint = load(checkpoint_path)
    gate = root / 'gate-financial-validation.json'
    assert checkpoint['checkpoint_sha256'] == sha(gate)
    assert checkpoint['live_evidence_sha256'] == sha(checkpoint['live_evidence'])
    assert (checkpoint['operation_key'], checkpoint['source_key'], checkpoint['scheduled_at'],
            checkpoint['contract_hash'], checkpoint['original_notice_id']) == (
                DEC23_KEY, DEC23_SOURCE, DEC23_SLOT, DEC23_HASH, DEC23_NOTICE)
    assert set(checkpoint['active_account_ids']) == set(contract['account_ids'])
    assert set(checkpoint['H_exact_live_cross_slot_ids']) == set(contract['pay_now_account_ids'])
    assert not checkpoint['pending_H_collection_ids'] and not checkpoint['pending_original_D_instrument_ids']
    events = checkpoint['original_D_events_reconciled']
    assert set(events) == {x['account_id'] for x in load(gate)['pending_ui']}
    for aid, item in events.items():
        assert aid in contract['account_ids'] and item['sheet_D_preserved']['exact']
        files = item['evidence']
        files = {files: item['evidence_sha256']} if isinstance(files, str) else files
        assert files and all(Path(p).resolve().is_relative_to(DEC22_QUEUE / 'runs' / DEC22_KEY)
                             and sha(p) == expected for p, expected in files.items())
    credit = dec22_credit_proof(contract)
    assert credit, 'exact credit evidence unavailable'
    item = events[credit['account_id']]
    event = item['original_event']
    assert item['status'] == 'confirmed_non_card_advertising_credit'
    assert (event['transaction_reference'], event['time'], event['currency'], Decimal(event['new_value_scalar'])) == (
        credit['ref'], credit['event_time'], 'USD', Decimal(credit['amount_usd']) * 100)
    assert all(item['status'] == 'paid_card_unique_match' and item['do_not_republish']
               for aid, item in events.items() if aid != credit['account_id'])
    return checkpoint, checkpoint_path, credit


def seal_dec22(metrics_dir, structural_path, preflight_path, *, base=BASE, reader=read_workbook):
    return seal_active(metrics_dir, structural_path, preflight_path, base=base, reader=reader, key=DEC22_KEY)


def morning_event_matches(events, proof):
    """The entire original read window must resolve to one matching event."""
    if len(events) != 1:
        return False
    event = events[0]
    expected = proof['original_event']
    return (event['time'], event['local_date'], event['currency'], Decimal(str(event['amount_minor'])), event['references']) == (
        expected['time'], expected['local_date'], expected['currency'], Decimal(str(expected['new_value_scalar'])), [expected['transaction_reference']])


def morning_receipt(base, contract, evidence, book):
    """Reconcile a superseded publication without writing or borrowing delivery."""
    key = DEC23_MORNING_KEY
    root = base / DEC23_MORNING_RUN
    source, job_hash, slot, notice = ACTIVE_OCCURRENCES[key]
    evidence = Path(evidence).resolve()
    assert evidence == DEC22_QUEUE / 'runs' / key
    files = {k: evidence / ('resume-safe-attempt22-' + name + '.json') for k, name in {
        'workbook': 'workbook-readback', 'events': 'D-events', 'structure': 'structural', 'authority': 'authority',
        'H_ledger': 'H-ledger', 'D_ledger': 'D-ledger', 'invoice_ledger': 'invoice-ledger'}.items()}
    readback, events, structure, authority = (load(files[k]) for k in ('workbook', 'events', 'structure', 'authority'))
    gate_path = root / 'gate-financial-validation.json'
    gate = load(gate_path)
    assert all((a['operation_key'], a['source_key'], a['scheduled_at']) == (key, source, slot) for a in (readback, events, authority))
    assert (authority['contract_hash'], authority['original_notice_id'], authority['checkpoint_sha256'], authority['actor']) == (
        job_hash, notice, sha(gate_path), '344196393512075265')
    assert set(authority['authority_ids']) == {'1563960055504838767', '1563960345826037821', '1575022093777637377', '1579207862499155989', '1569193434189668453'}
    assert not readback['business_writes'] and not events['business_writes'] and not events['pending']
    assert all(not ids for ids in readback['mismatches'].values()) and set(readback['mismatches']) == set('CDEFGHIJ')
    original_plan = Path(gate['api_run_dir']) / 'plan.json'
    assert Path(events['original_api_plan']) == original_plan and sha(original_plan) == events['original_api_plan_sha256']
    old = load(original_plan)
    assert old['pending_ui'] == gate['pending_ui'] and old['collected_at'] == gate['api_collected_at']
    old_rows = account_rows(old['before']['sheets'][0])
    classified, classified_path, credit = dec23_reconciled_inputs(base, contract)
    assert (Path(events['later_classification_reference']), events['later_classification_reference_sha256']) == (classified_path, sha(classified_path))
    proofs = classified['original_D_events_reconciled']
    assert set(events['events']) == set(proofs) == {x['account_id'] for x in gate['pending_ui']}
    for aid, probe in events['events'].items():
        proof = proofs[aid]
        assert (probe['status'], probe['exact_matches'], probe['evidence']) == (proof['status'], 1, proof['evidence'])
        assert morning_event_matches(probe['events'], proof)
        start, end = probe['from_prior_card_proof'], probe['through_original_collection']
        assert start in old_rows[aid][3]['note'] and end == old['collected_at']
        assert datetime.fromisoformat(start) < datetime.fromisoformat(probe['events'][0]['time']) <= datetime.fromisoformat(end)

    directory = Path(readback['metrics_dir']).resolve()
    assert directory.parent == root.parent.resolve() and directory != original_plan.parent
    plan_path, metrics_path = directory / 'plan.json', directory / 'receipt.json'
    assert sha(plan_path) == readback['metrics_plan_sha256'] and sha(metrics_path) == readback['metrics_receipt_sha256']
    plan, metrics = load(plan_path), load(metrics_path)
    assert metrics['status'] == 'updated_validated' and metrics['full_grid_exact_readback'] and not metrics['pending_ui'] and not plan['pending_ui']
    assert not metrics['meta_writes'] and not metrics['payment_actions']
    assert metrics['collected_at'] == plan['collected_at'] == readback['metrics_at']
    assert datetime.fromisoformat(metrics['collected_at']) > datetime.fromisoformat(gate['api_collected_at'])
    expected_exclusions = [{'account_id': credit['account_id'], 'event_time': credit['event_time'], 'transaction_ref': credit['ref']}]
    assert plan['excluded_non_card_events'] == metrics['excluded_non_card_events'] == expected_exclusions
    for name in ('spreadsheet_id', 'sheet_id', 'business_id', 'account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views', 'month_since', 'month_until'):
        assert plan['contract'][name] == old['contract'][name] == contract[name]

    live_path = Path(readback['snapshot'])
    assert live_path == evidence / 'resume-safe-attempt22-live-workbook.json' and sha(live_path) == readback['snapshot_sha256']
    if book is None:
        book = load(live_path)
    else:
        assert book == load(live_path), 'readback changed before sealing'
    sid = contract['sheet_id']
    by_id = lambda b: {s['properties']['sheetId']: s for s in b['sheets']}
    original, after = by_id(load(root / 'workbook-before.json')), by_id(book)
    assert book['spreadsheetId'] == contract['spreadsheet_id'] and set(original) == set(after)
    frozen = set(after) - {sid}
    assert frozen == set(readback['frozen_ids']) and set(contract['recurring_scope']['frozen_sheet_ids']) <= frozen
    assert any(after[i]['properties']['title'] == 'Sheet1' for i in frozen)
    assert all(authored(original[i]) == authored(after[i]) for i in frozen)
    assert set(account_rows(after[contract['recurring_scope']['archive_sheet_id']])) == set(contract['archived_account_ids'])
    rows = account_rows(after[sid]); targets = {p['id']: p for p in plan['planned']}
    assert set(rows) == set(targets) == set(readback['active_ids']) == set(contract['account_ids'])
    assert len(rows) == len(plan['planned']) == metrics['accounts'] == structure['accounts']
    h_times = readback['H_read_times']
    assert set(h_times) == set(contract['pay_now_account_ids']) == set(gate['pending_h_account_ids'])
    assert all(datetime.fromisoformat(t) > datetime.fromisoformat(gate['api_collected_at']) for t in h_times.values())
    assert (structure['status'], structure['spreadsheet_id'], structure['sheet_id'], structure['business_id'], structure['groups']) == (
        'snapshot_readback_pass', contract['spreadsheet_id'], sid, contract['business_id'], readback['groups'])
    assert structure['all_account_billing_links_checked'] and structure['totals_validated_columns'] == list('FGHIJ')
    assert structure['pay_now_values_present'] == len(h_times) and not structure['h_total_partial_due_to_missing_new_rows']
    assert not any(structure[k] for k in ('google_write_calls', 'meta_calls', 'payments_executed'))
    assert all(sha(files[k]) == readback[k + '_sha256'] for k in ('H_ledger', 'D_ledger', 'invoice_ledger'))
    h, d, invoices = (load(files[k]) for k in ('H_ledger', 'D_ledger', 'invoice_ledger'))
    assert h['business_id'] == contract['business_id'] and set(h['accounts']) == set(h_times)
    assert (invoices['invoice_period'], invoices['unpaid_in_current_tab'], invoices['tab_total_usd']) == (
        gate['invoice_period'], gate['invoice_pending'], gate['invoice_due_usd'])
    value = lambda cell: cell.get('userEnteredValue', {})
    number = lambda cell: Decimal(str(value(cell)['numberValue']))
    for aid, cells in rows.items():
        p = targets[aid]
        assert [value(cells[i]).get('stringValue') for i in (0, 1, 2)] == [p[k] for k in ('name', 'method', 'default')]
        for i, name in ((6, 'average_daily'), (8, 'balance'), (9, 'month_spend')):
            assert number(cells[i]) == Decimal(p[name]) and plan['collected_at'] in cells[i]['note']
        invoice = invoices['by_account'].get(aid)
        if invoice:
            due = Decimal(invoice['due'])
            assert value(cells[4]).get('stringValue') == (invoice['invoice'] if due > 0 and invoice['status'] != 'Paid' else None)
            assert number(cells[5]) == due and invoices['collected_at'] in cells[5]['note']
        else:
            assert not value(cells[4]) and value(cells[5]) == ({'numberValue': 0} if aid in h_times else {})
        if aid in h_times:
            hp = h['accounts'][aid]
            assert hp['account_id'] == aid and hp['read_at'] == h_times[aid] and hp['source'] == contract['h_source']
            assert hp['visual_account_verified'] and hp['currency'] == 'USD' and number(cells[7]) == Decimal(hp['amount'])
            assert all(x in cells[7]['note'] for x in (h_times[aid], contract['h_source'], contract['business_id'], aid))
        else:
            assert not value(cells[7])
        dp = d['accounts'].get(aid, {})
        card = dp.get('latest_card')
        if card:
            assert card['status'] == 'Paid' and number(cells[3]) == Decimal(card['amount'])
            assert all(x in cells[3]['note'] for x in (dp['read_at'], card['date'], card['method']))
        else:
            assert not value(cells[3])
        if aid in proofs:
            preserved = proofs[aid]['sheet_D_preserved']
            assert preserved['read_at'] in cells[3]['note'] and preserved['published_date'] in cells[3]['note']
    blank = readback['D_historical_blank']
    assert {b['account_id'] for b in blank} == {aid for aid, cells in rows.items() if not value(cells[3])}
    assert gate['invoice_due_usd'] == structure['september_due_usd']
    return {'continuity_key': key, 'source_key': source, 'scheduled_at': slot, 'native_contract_hash': job_hash,
            'business_refresh_complete': True, 'original_notice_id': notice, 'accounts': len(rows),
            'metrics_verified_accounts': len(rows), 'h_verified_accounts': len(h_times), 'fresh_metrics_count': 0, 'fresh_h_count': 0,
            'h_read_times': h_times, 'groups': structure['groups'], 'pending_ui': [], 'validated_metrics_at': metrics['collected_at'],
            'average_periods': sorted({(p['average_period']['since'], p['average_period']['until']) for p in targets.values()}),
            'month_periods': sorted({(p['month_period']['since'], p['month_period']['until']) for p in targets.values()}),
            'invoices': {'period': gate['invoice_period'], 'pending': gate['invoice_pending'], 'due_usd': gate['invoice_due_usd']},
            'historical_blank_d': sorted(blank, key=lambda b: b['account_id']), 'D_verified_published_ids': [],
            'D_original_events_reconciled': sorted(proofs), 'H_cross_slot_proofs_preserved': True,
            'source_to_live_sheet_cgij_exact': True, 'invoice_source_to_live_sheet_ef_exact': True,
            'h_source_to_live_sheet_and_note_exact': True, 'd_ledger_to_live_sheet_exact': True,
            'h_original_collection_times_preserved': True, 'other_sheet_data_unchanged': True,
            'payments_executed': 0, 'billing_changes': 0, 'meta_writes': 0, 'sheets_writes': 0, 'cron_changes': 0,
            'metrics_receipt': str(metrics_path), 'metrics_receipt_sha256': sha(metrics_path),
            'structural_receipt': str(files['structure']), 'structural_receipt_sha256': sha(files['structure']),
            'evidence_dir': str(evidence), 'evidence_sha256': {k: sha(path) for k, path in files.items()}}


def seal_morning(evidence, *, base=BASE, reader=read_workbook):
    root = base / DEC23_MORNING_RUN
    state = base / 'data/meta-manual-payments'
    contract = load(state / 'digital-trust-workbook-contract.json')
    with (state / 'writer.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_active_owner(base, contract, key=DEC23_MORNING_KEY)
        book = reader(contract)
        receipt = morning_receipt(base, contract, evidence, book)
        for path, data in ((root / RECOVERIES[DEC23_MORNING_KEY][1], book), (root / 'recovery-financial-validation.json', receipt)):
            if path.exists():
                assert load(path) == json.loads(json.dumps(data)), 'sealed finance evidence drift'
            else:
                atomic(path, data)
    return receipt


def seal_active(metrics_dir, structural_path, preflight_path, *, base=BASE, reader=read_workbook, key):
    """Validate the remaining layers without recollecting H/D or replaying writes."""
    run, snapshot_name = RECOVERIES[key]
    source, job_hash, slot, notice = ACTIVE_OCCURRENCES[key]
    root, state = base / run, base / 'data/meta-manual-payments'
    contract = load(state / 'digital-trust-workbook-contract.json')
    metrics_dir = Path(metrics_dir).resolve()
    assert metrics_dir.parent == root.parent.resolve(), 'metrics path not canonical'
    structure = load(structural_path)
    plan, metrics = load(metrics_dir / 'plan.json'), load(metrics_dir / 'receipt.json')
    intent = load(metrics_dir / 'resume-write-intent.json')
    checkpoint_path = DEC22_QUEUE / 'runs' / DEC22_KEY / 'resume-safe-attempt51-final-checkpoint.json'
    card_events = {}
    if key == DEC23_KEY:
        checkpoint, checkpoint_path, credit = dec23_reconciled_inputs(base, contract)
        assert metrics['resumed_operation'] == key and intent['operation'] == key
        assert load(root / 'recovery-write-pointer.json')['metrics_dir'] == str(metrics_dir)
        assert Path(preflight_path).resolve() == metrics_dir / 'resume-full-preflight.json'
        h_expected = checkpoint['H_exact_live_cross_slot_ids']
        card_events = checkpoint['original_D_events_reconciled']
        d_published = []
    else:
        checkpoint = load(checkpoint_path)
        assert checkpoint['operation_key'] == key and checkpoint['scheduled_at'] == slot
        assert checkpoint['job_hash'] == job_hash and checkpoint['original_notice_id'] == notice
        assert metrics['resumed_dec22']
        credit = dec22_credit_proof(contract)
        h_expected = checkpoint['h_published_ids']
        d_published = checkpoint['d_published_ids']
    assert metrics['full_grid_exact_readback'] and not metrics['pending_ui'] and not plan['pending_ui']
    assert not metrics['meta_writes'] and not metrics['payment_actions'] and plan['contract'] == contract
    assert credit and plan['excluded_non_card_events'] == metrics['excluded_non_card_events'] == [
        {'account_id': credit['account_id'], 'event_time': credit['event_time'], 'transaction_ref': credit['ref']}]
    assert intent['scheduled_at'] == slot and intent['before'] == plan['before']
    assert len(intent['targets']) == metrics['sheet_writes'] and all(
        t['sheetId'] == DEC22_GID and t['columnIndex'] in (6, 8) and t['rowIndex'] > 0 for t in intent['targets'])
    assert (structure['status'], structure['spreadsheet_id'], structure['sheet_id'], structure['business_id']) == (
        'snapshot_readback_pass', contract['spreadsheet_id'], DEC22_GID, contract['business_id'])
    assert structure['all_account_billing_links_checked'] and structure['totals_validated_columns'] == ['F', 'G', 'H', 'I', 'J']
    assert not any(structure[k] for k in ('google_write_calls', 'meta_calls', 'payments_executed'))
    def sheets(book):
        assert book['spreadsheetId'] == contract['spreadsheet_id']
        return {s['properties']['sheetId']: s for s in book['sheets']}
    with (state / 'writer.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_active_owner(base, contract, key=key)
        book = reader(contract)
        after = sheets(book)
        original = sheets(load(root / 'workbook-before.json'))
        expected = sheets(load(preflight_path))
        assert set(after) == set(original) == set(expected)
        frozen = set(after) - {DEC22_GID}
        assert set(contract['recurring_scope']['frozen_sheet_ids']) <= frozen
        assert any(after[i]['properties']['title'] == 'Sheet1' for i in frozen)
        assert all(authored(original[i]) == authored(after[i]) for i in frozen)
        assert set(account_rows(after[contract['recurring_scope']['archive_sheet_id']])) == set(contract['archived_account_ids'])
        erows = intent['expected']['sheets'][0]['data'][0]['rowData']
        for t in intent['targets']:
            ri, col = t['rowIndex'], t['columnIndex']
            cell = erows[ri]['values'][col]
            dst = expected[DEC22_GID]['data'][0]['rowData'][ri]['values'][col]
            assert dst.get('userEnteredValue') == intent['before']['sheets'][0]['data'][0]['rowData'][ri]['values'][col].get('userEnteredValue')
            dst.update(userEnteredValue=cell['userEnteredValue'], note=cell['note'])
        assert authored(expected[DEC22_GID]) == authored(after[DEC22_GID]), 'active changes beyond the narrow checked intent'
        rows = account_rows(after[DEC22_GID]); targets = {p['id']: p for p in plan['planned']}
        assert set(rows) == set(targets) == set(contract['account_ids']) == set(checkpoint['active_account_ids'])
        assert len(rows) == len(plan['planned']) == metrics['accounts'] == structure['accounts']
        h = load(state / 'pc1-pay-now-ledger.json')
        gate = load(root / 'gate-financial-validation.json')
        original_blank = {r['account_id']: r for r in gate['historical_blank_d']}
        if key == DEC22_KEY:
            assert h['run_dir'] == gate['h_run_dir']
        h_ids = set(h['fresh_account_ids'])
        assert h_ids == set(contract['pay_now_account_ids']) == set(h_expected)
        d = load(state / 'pc1-card-ledger.json')['accounts']
        invoices = load(state / 'september-invoice-ledger.json')
        assert invoices['invoice_period'] == contract['invoice_current_period']
        if key == DEC23_KEY:
            assert (invoices['invoice_period'], invoices['unpaid_in_current_tab'], invoices['tab_total_usd']) == (
                gate['invoice_period'], gate['invoice_pending'], gate['invoice_due_usd'])
            assert all(d[aid]['read_at'] == e['sheet_D_preserved']['read_at'] and
                       d[aid]['latest_card']['date'] == e['sheet_D_preserved']['published_date']
                       for aid, e in card_events.items())
        def value(cell):
            return cell.get('userEnteredValue', {})
        def number(cell):
            return Decimal(str(value(cell)['numberValue']))
        h_times, blank = {}, []
        for aid, cells in rows.items():
            p = targets[aid]
            assert [value(cells[i]).get('stringValue') for i in (0, 1, 2)] == [p[k] for k in ('name', 'method', 'default')], ('A/B/C', aid)
            assert all(number(cells[col]) == Decimal(p[key]) for col, key in ((6, 'average_daily'), (8, 'balance'), (9, 'month_spend'))), ('G/I/J', aid)
            if key == DEC23_KEY:
                avg, month = p['average_period'], p['month_period']
                assert f"Média de {avg['since']} a {avg['until']}" in cells[6]['note'], ('G period', aid)
                assert f"Gasto de {month['since']} a {month['until']}" in cells[9]['note'], ('J period', aid)
            invoice = invoices['by_account'].get(aid)
            if invoice:
                due = Decimal(invoice['due'])
                assert value(cells[4]).get('stringValue') == (invoice['invoice'] if due > 0 and invoice['status'] != 'Paid' else None), ('E', aid)
                assert number(cells[5]) == due and invoices['collected_at'] in cells[5]['note'], ('F', aid)
            else:
                assert not value(cells[4]) and value(cells[5]) == ({'numberValue': 0} if aid in h_ids else {}), ('E/F blank', aid)
            if aid in h_ids:
                hp = h['accounts'][aid]
                assert hp['account_id'] == aid and hp['visual_account_verified'] and hp['currency'] == 'USD'
                assert hp['source'] == contract['h_source'] and number(cells[7]) == Decimal(hp['amount'])
                assert all(x in cells[7]['note'] for x in (hp['source'], hp['read_at'], aid, contract['business_id']))
                h_times[aid] = hp['read_at']
            else:
                assert not value(cells[7]), ('H outside line', aid)
            card = d.get(aid, {}).get('latest_card')
            if value(cells[3]):
                assert card and card['status'] == 'Paid' and number(cells[3]) == Decimal(card['amount']), ('D amount', aid)
                assert all(x in cells[3]['note'] for x in (d[aid]['read_at'], card['date'], card['method'])), ('D proof', aid)
            else:
                assert not card and aid in original_blank, ('new or unexplained D blank', aid)
                blank.append({'account_id': aid, 'name': p['name'], 'status': original_blank[aid]['status']})
        assert d[credit['account_id']]['latest_card']['amount'] == credit['prior_card_preserved']['amount_usd']
        snapshot = root / snapshot_name
        receipt = {'continuity_key': key, 'source_key': source, 'scheduled_at': slot,
                   'native_contract_hash': job_hash, 'business_refresh_complete': True, 'original_notice_id': notice,
                   'accounts': len(rows), 'fresh_metrics_count': len(targets), 'fresh_h_count': len(h_times), 'h_read_times': h_times,
                   'groups': structure['groups'], 'pending_ui': [], 'validated_metrics_at': metrics['collected_at'],
                   'average_periods': sorted({(p['average_period']['since'], p['average_period']['until']) for p in targets.values()}),
                   'month_periods': sorted({(p['month_period']['since'], p['month_period']['until']) for p in targets.values()}),
                   'invoices': {'period': invoices['invoice_period'], 'pending': invoices['unpaid_in_current_tab'], 'due_usd': invoices['tab_total_usd']},
                   'historical_blank_d': sorted(blank, key=lambda item: item['account_id']), 'D_verified_published_ids': d_published,
                   'source_to_live_sheet_cgij_exact': True, 'invoice_source_to_live_sheet_ef_exact': True,
                   'h_source_to_live_sheet_and_note_exact': True, 'd_ledger_to_live_sheet_exact': True,
                   'h_original_collection_times_preserved': True, 'other_sheet_data_unchanged': True,
                   'payments_executed': 0, 'billing_changes': 0, 'meta_writes': 0, 'cron_changes': 0,
                   'metrics_receipt_sha256': sha(metrics_dir / 'receipt.json'), 'metrics_receipt': str(metrics_dir / 'receipt.json'),
                   'structural_receipt': str(structural_path), 'structural_receipt_sha256': sha(structural_path)}
        if key == DEC23_KEY:
            receipt.update(H_cross_slot_proofs_preserved=True, D_original_events_reconciled=sorted(card_events),
                           reconciliation_checkpoint=str(checkpoint_path), reconciliation_checkpoint_sha256=sha(checkpoint_path))
        for path, data in ((snapshot, book), (root / 'recovery-financial-validation.json', receipt)):
            if path.exists():
                assert load(path) == json.loads(json.dumps(data)), 'sealed finance evidence drift'
            else:
                atomic(path, data)
        return receipt


def seal_dec24_morning(*, base=BASE, reader=read_workbook):
    from mgs_finance_same_slot import verify

    key = DEC24_MORNING_KEY
    root, snapshot = base / RECOVERIES[key][0], RECOVERIES[key][1]
    state = base / 'data/meta-manual-payments'
    with (state / 'writer.lock').open('r') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        contract = load(state / 'digital-trust-workbook-contract.json')
        require_active_owner(base, contract, key=key)
        book = reader(contract)
        receipt = verify(base, root, base / DEC24_MORNING_NATIVE_RUN, (key, *ACTIVE_OCCURRENCES[key]), contract, book)
        for path, data in ((root / snapshot, book), (financial_receipt_path(base, key), receipt)):
            if path.exists():
                assert load(path) == data, 'same-slot seal drift'
            else:
                atomic(path, data)
    return receipt


def financial_receipt_path(base, key):
    return base / RECOVERIES[key][0] / ('resume-safe-attempt10-financial-validation.json'
                                      if key == DEC23_EVENING_KEY else 'recovery-financial-validation.json')


def historical_receipt(base, contract, book, *, key):
    """Reconcile the historical slot without restoring data over a later publication."""
    if key == DEC22_AFTERNOON_KEY:
        from mgs_finance_historical_d import verify_dec22_afternoon
        return verify_dec22_afternoon(base, contract, book)
    if key == DEC26_MORNING_KEY:
        from mgs_finance_dec26_morning import verify
        return verify(base, contract, book)
    if key == DEC26_EVENING_KEY:
        from mgs_finance_dec26_evening import verify
        return verify(base, contract, book)
    if key in DEC26_PRIOR_SCOPES:
        from mgs_finance_dec26_evening import verify_prior_slot
        return verify_prior_slot(base, contract, book, key=key)
    run, snapshot = RECOVERIES[key]
    native_run, prefix = HISTORICAL_FINANCE[key]
    source, job_hash, slot, notice = ACTIVE_OCCURRENCES[key]
    root, native = base / run, base / native_run
    evidence = {name: root / f'{prefix}{name}.json'
                for name in ('authority', 'workbook-readback', 'D-api-reconciliation')}
    auth, work, events = (load(path) for path in evidence.values())
    gate_path = native / 'gate-financial-validation.json'
    gate = load(gate_path)
    old_plan = Path(gate['api_run_dir']) / 'plan.json'
    h_ids, ids = set(contract['pay_now_account_ids']), set(contract['account_ids'])
    assert all((r['operation_key'], r['source_key'], r['scheduled_at']) == (key, source, slot)
               for r in (auth, work, events))
    assert (auth['contract_hash'], auth['original_notice_id'], auth['actor'], auth['checkpoint_sha256']) == (
        job_hash, notice, '344196393512075265', sha(gate_path))
    assert auth['tool_session_same'] and auth['thread_messages_checked'] >= 0 and not auth['candidates']
    assert set(auth['authority']) == {'1569193434189668453', '1563960055504838767', '1563960345826037821',
                                     '1575022093777637377', '1575252034100138135', '1579207862499155989', '1570815017794674749'}
    assert all(a['actor'] == auth['actor'] for a in auth['authority'].values())
    assert auth['business_writes'] == work['business_writes'] == events['meta_writes'] == events['payments'] == events['billing_changes'] == 0
    assert not events['pending'] and events['meta_actor_verified']
    assert (Path(events['original_api_plan']), events['original_api_plan_sha256']) == (old_plan, sha(old_plan))
    old = load(old_plan)
    core = ('account_ids', 'pay_now_account_ids', 'archived_account_ids', 'recurring_scope', 'balance_views',
            'spreadsheet_id', 'sheet_id', 'business_id', 'h_source', 'month_since', 'month_until', 'payments_authorized')
    assert all(old['contract'][k] == contract[k] for k in core)
    assert old['collected_at'] == gate['api_collected_at'] and old['pending_ui'] == gate['pending_ui']
    prior = account_rows(old['before']['sheets'][0])
    d = load(work['ledgers']['D-ledger']['path'])['accounts']
    if key == DEC21_KEY:
        assert not gate['pending_ui']
        assert set(events['card_windows']) == {p['id'] for p in old['planned'] if p['method'] == 'Cartão de crédito'}
        for aid, v in events['card_windows'].items():
            assert v['pages'] >= 1 and not v['original_unresolved'] and not v['live_unresolved']
            assert v['original_from'] in prior[aid][3]['note'] and v['original_through'] == old['collected_at']
            assert v['live_proof_from'] == d[aid]['read_at'] and v['live_through'] == events['read_at']
    else:
        credit = dec22_credit_proof(contract)
        assert credit
        aid = credit['account_id']
        assert set(events['card_windows']) == {a['account_id'] for a in gate['pending_ui']} == {aid}
        assert (events['later_final_plan'], events['later_final_plan_sha256']) == (work['metrics_plan'], work['metrics_plan_sha256'])
        proof_d = events['card_windows'][aid]
        assert historical_credit_matches(proof_d, credit, d[aid]['read_at'], old['collected_at'], events['read_at'])
        assert d[aid]['read_at'] in prior[aid][3]['note']
        assert d[aid]['latest_card']['status'] == 'Paid' and d[aid]['latest_card']['amount'] == credit['prior_card_preserved']['amount_usd']
    path = root / snapshot
    assert Path(work['workbook']) == path and sha(path) == work['workbook_sha256']
    assert set(work['mismatches']) == set('CDEFGHIJ') and not any(work['mismatches'].values())
    assert set(work['active_ids']) == ids and not work['H_missing_ids']
    assert set(work['H_published_ids']) == set(work['H_read_times']) == set(gate['pending_h_account_ids']) == h_ids
    assert all(datetime.fromisoformat(t) > datetime.fromisoformat(old['collected_at']) for t in work['H_read_times'].values())
    assert all(sha(v['path']) == v['sha256'] for v in work['ledgers'].values())
    assert sha(work['metrics_plan']) == work['metrics_plan_sha256']
    assert sha(work['later_financial_receipt']) == work['later_financial_receipt_sha256']
    assert Path(work['later_financial_receipt']) == financial_receipt_path(base, DEC23_EVENING_KEY)
    later, _ = validate(base, reader=lambda _: book, key=DEC23_EVENING_KEY)

    assert (work['groups'], work['invoices'], work['H_read_times'], work['metrics_at'], work['metrics_receipt'], work['structural_receipt']) == (
        later['groups'], later['invoices'], later['h_read_times'], later['validated_metrics_at'], later['metrics_receipt'], later['structural_receipt'])
    if key == DEC22_MORNING_KEY:
        assert work['invoices'] == {'period': gate['invoice_period'], 'pending': gate['invoice_pending'], 'due_usd': gate['invoice_due_usd']}
        assert datetime.fromisoformat(events['read_at']) > datetime.fromisoformat(later['validated_metrics_at'])
        assert auth['verified_later_delivery'] == load(base / DEC23_EVENING_RUN / 'financial-delivery.json')['message_id']
        h = load(work['ledgers']['H-ledger']['path'])['accounts']
        manifest = load(later['h_manifest'])
        assert set(manifest['verified_account_ids']) == set(manifest['accounts_list_checks']) == set(h) == h_ids
        for account, check in manifest['accounts_list_checks'].items():
            assert (check['row_account_id'], check['business_id'], check['name'], check['balance_label'],
                    check['authority_message_id'], check['valid_billing_list']) == (
                account, contract['business_id'], h[account]['name'], 'Outstanding balance', '1570815017794674749', True)
            assert Decimal(str(check['balance_usd']).replace('$', '').replace(',', '')) == Decimal(h[account]['amount'])
    before, after = ({s['properties']['sheetId']: s for s in b['sheets']} for b in (load(native / 'workbook-before.json'), book))
    sid = contract['sheet_id']
    assert set(before) == set(after) and set(account_rows(after[sid])) == ids
    frozen = {str(k): authored(before[k]) == authored(after[k]) for k in before if k != sid}
    assert frozen == work['frozen_tab_readback'] and len(frozen) == 3 and all(frozen.values())
    assert set(account_rows(after[contract['recurring_scope']['archive_sheet_id']])) == set(contract['archived_account_ids'])
    blank = work['D_historical_blank']
    assert {r['account_id'] for r in blank} == {aid for aid, cells in account_rows(after[sid]).items() if not cells[3].get('userEnteredValue')}
    safety_keys = ('source_to_live_sheet_cgij_exact', 'invoice_source_to_live_sheet_ef_exact', 'h_source_to_live_sheet_and_note_exact',
                   'd_ledger_to_live_sheet_exact', 'h_original_collection_times_preserved', 'other_sheet_data_unchanged')
    return {'continuity_key': key, 'source_key': source, 'scheduled_at': slot, 'native_contract_hash': job_hash,
            'original_notice_id': notice, 'business_refresh_complete': True, 'accounts': len(ids),
            'metrics_verified_accounts': len(ids), 'h_verified_accounts': len(h_ids), 'fresh_metrics_count': 0, 'fresh_h_count': 0,
            'H_cross_slot_proofs_preserved': True, 'historical_blank_d': blank, 'pending_ui': [], 'D_verified_published_ids': [],
            **({'D_original_events_reconciled': sorted(events['card_windows'])} if key == DEC22_MORNING_KEY else {}),
            'original_metrics_at': old['collected_at'], 'D_api_rechecked_at': events['read_at'], 'snapshot_sha256': sha(path),
            **{k: later[k] for k in ('h_read_times', 'groups', 'invoices', 'average_periods', 'month_periods', 'validated_metrics_at',
                                     'metrics_receipt', 'metrics_receipt_sha256', 'structural_receipt', 'structural_receipt_sha256', *safety_keys)},
            **dict.fromkeys(('payments_executed', 'billing_changes', 'meta_writes', 'sheets_writes', 'cron_changes'), 0),
            'evidence_sha256': {k: sha(p) for k, p in evidence.items()}}


def historical_credit_matches(window, credit, prior_proof_at, original_cutoff, checked_at):
    if not credit or (window['pages'] < 1 or window['original_unresolved'] or window['new_unresolved']
                      or (window['original_from'], window['original_through'], window['through']) != (
                          prior_proof_at, original_cutoff, checked_at)):
        return False
    t = datetime.fromisoformat(credit['event_time'])
    local_date = t.astimezone(ZoneInfo(window['timezone'])).date().isoformat()
    expected = {'event_time': credit['event_time'], 'event_type': 'ad_account_billing_charge', 'local_date': local_date,
                'currency': 'USD', 'minor_units': Decimal(credit['amount_usd']) * 100, 'ref': credit['ref']}
    return (datetime.fromisoformat(prior_proof_at) < t <= datetime.fromisoformat(original_cutoff) < datetime.fromisoformat(checked_at)
            and credit['date_range'][0] <= local_date <= credit['date_range'][1]
            and window['matched_credit'] == [expected])


def seal_historical(base=BASE, reader=read_workbook, *, key):
    state = base / 'data/meta-manual-payments'
    contract = load(state / 'digital-trust-workbook-contract.json')
    with (state / 'writer.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require_active_owner(base, contract, key=key)
        book = reader(contract)
        run, name = RECOVERIES[key]
        snapshot = base / run / name
        if key in (DEC22_AFTERNOON_KEY, DEC26_MORNING_KEY, *DEC26_PRIOR_SCOPES) and not snapshot.exists():
            historical_receipt(base, contract, book, key=key)
            atomic(snapshot, book)
        assert book == load(snapshot), 'worksheet changed before the historical seal'
        result = historical_receipt(base, contract, book, key=key)
        path = financial_receipt_path(base, key)
        if path.exists():
            assert load(path) == result, 'historical seal drift'
        else:
            atomic(path, result)
    return result


def seal_dec21(base=BASE, reader=read_workbook):
    return seal_historical(base, reader, key=DEC21_KEY)


def evening_receipt(root, receipt_path, snapshot_name, receipt, contract):
    """Bind the supervisor's sealed same-slot readback without replaying a layer."""
    checkpoint = load(root / 'resume-safe-attempt10-final-checkpoint.json')
    if ((checkpoint['operation_key'], checkpoint['source_key'], checkpoint['scheduled_at']) !=
            (DEC23_EVENING_KEY, DEC23_EVENING_SOURCE, DEC23_EVENING_SLOT)
            or Path(checkpoint['financial_validation_receipt']) != receipt_path
            or checkpoint['financial_validation_sha256'] != sha(receipt_path)
            or checkpoint['h_pending_ids'] or checkpoint['d_pending_ids']
            or checkpoint['pc1_released'] is not True
            or set(checkpoint['completed_layers']) != {
                'funding', 'invoices', 'api_initial', 'h_all', 'api_final', 'd_reconciled', 'workbook_validation'}
            or checkpoint['active_ids'] != contract['account_ids']
            or Path(receipt['snapshot']) != root / snapshot_name
            or sha(root / snapshot_name) != receipt['snapshot_sha256']
            or any(sha(receipt[k]) != receipt[k + '_sha256'] for k in ('invoice_receipt', 'h_manifest'))
            or any(v is not True for v in receipt['frozen_tab_readback'].values())
            or len(receipt['frozen_tab_readback']) != 3
            or not set(map(str, contract['recurring_scope']['frozen_sheet_ids'])) <= set(receipt['frozen_tab_readback'])
            or contract['recurring_scope']['mode'] != 'active_tab_only'
            or contract['balance_views']['enabled'] is not False
            or datetime.fromisoformat(receipt['validated_metrics_at']) < datetime.fromisoformat(DEC23_EVENING_SLOT)
            or any(datetime.fromisoformat(t) < datetime.fromisoformat(DEC23_EVENING_SLOT)
                   for t in receipt['h_read_times'].values())):
        raise ValueError('Evening occurrence checkpoint or sealed inputs mismatch')
    return receipt | {'original_notice_id': DEC23_EVENING_NOTICE}


def validate(base=BASE, reader=read_workbook, *, key=KEY):
    run, snapshot = RECOVERIES[key]
    root = base / run
    receipt_path = financial_receipt_path(base, key)
    receipt = load(receipt_path)
    contract = load(base / 'data/meta-manual-payments/digital-trust-workbook-contract.json')
    if key == DEC23_EVENING_KEY:
        receipt = evening_receipt(root, receipt_path, snapshot, receipt, contract)
    accounts, h_count = ((len(contract['account_ids']), len(contract['pay_now_account_ids'])) if key in ACTIVE_OCCURRENCES
                         else (55, 40) if key == CURRENT_KEY else (47, 36))
    cross_slot_readback = key in (DEC23_MORNING_KEY, *HISTORICAL_FINANCE)
    if (receipt['continuity_key'] != key or receipt['accounts'] != accounts
            or receipt['metrics_verified_accounts' if cross_slot_readback else 'fresh_metrics_count'] != accounts
            or receipt['h_verified_accounts' if cross_slot_readback else 'fresh_h_count'] != h_count
            or receipt['pending_ui'] or contract['thread_id'] != THREAD
            or contract['business_id'] != '155263197283282'
            or contract['spreadsheet_id'] != '1PrKBawAGgRxx1LPcjcf8U6QH4ZcJfJTn-niJ2SzCdyU'
            or contract['sheet_id'] != (DEC22_GID if key in ACTIVE_OCCURRENCES else 271321738)):
        raise ValueError('Frozen financial recovery scope incomplete')
    if key in ACTIVE_OCCURRENCES:
        source_key, job_hash, slot, notice = ACTIVE_OCCURRENCES[key]
        if ((receipt['source_key'], receipt['native_contract_hash'], receipt['scheduled_at'], receipt['original_notice_id'])
                != (source_key, job_hash, slot, notice) or receipt.get('business_refresh_complete') is not True
                or set(receipt['h_read_times']) != set(contract['pay_now_account_ids'])
                or any(sha(receipt[k]) != receipt[k + '_sha256'] for k in ('metrics_receipt', 'structural_receipt'))):
            raise ValueError('Active-tab financial occurrence evidence mismatch')
    if key == DEC23_KEY:
        checkpoint, path, _ = dec23_reconciled_inputs(base, contract)
        if (receipt.get('H_cross_slot_proofs_preserved') is not True
                or receipt.get('reconciliation_checkpoint') != str(path)
                or receipt.get('reconciliation_checkpoint_sha256') != sha(path)
                or receipt.get('D_original_events_reconciled') != sorted(checkpoint['original_D_events_reconciled'])
                or load(receipt['metrics_receipt']).get('resumed_operation') != key):
            raise ValueError('Cross-slot proofs are not bound to this occurrence')
    if key == CURRENT_KEY and (
            receipt.get('scheduled_at') != CURRENT_SLOT
            or receipt.get('native_contract_hash') != CURRENT_HASH
            or receipt.get('source_key') != SOURCE + ':20261118T0802'
            or receipt.get('business_refresh_complete') is not True
            or receipt.get('groups') != {'Cartão de crédito': 15, 'Linha de crédito': 40}
            or set(receipt.get('h_read_times', {})) != set(contract['pay_now_account_ids'])
            or len(contract['account_ids']) != accounts
            or receipt.get('average_periods') != [['2026-11-15', '2026-11-17']]
            or receipt.get('month_periods') != [['2026-11-01', '2026-11-18']]
            or receipt.get('invoices', {}).get('period') != '2026-10-01'
            or contract.get('h_source') != 'accounts_list_outstanding_balance'):
        raise ValueError('Current financial occurrence evidence mismatch')
    for name in ('source_to_live_sheet_cgij_exact', 'invoice_source_to_live_sheet_ef_exact',
                 'h_source_to_live_sheet_and_note_exact', 'd_ledger_to_live_sheet_exact',
                 'h_original_collection_times_preserved', 'other_sheet_data_unchanged'):
        if receipt.get(name) is not True:
            raise ValueError('Financial validation gate missing: ' + name)
    if any(receipt.get(k) != 0 for k in ('payments_executed', 'billing_changes', 'meta_writes', 'cron_changes')):
        raise ValueError('Recovery safety gate mismatch')
    frozen = load(root / snapshot)
    if key == DEC24_MORNING_KEY:
        from mgs_finance_same_slot import verify
        try:
            checked = verify(base, root, base / DEC24_MORNING_NATIVE_RUN, (key, *ACTIVE_OCCURRENCES[key]), contract, frozen)
        except (AssertionError, InvalidOperation) as exc:
            raise ValueError('Same-slot financial proof drift') from exc
        if receipt != checked:
            raise ValueError('Same-slot financial seal drift')
    if key in HISTORICAL_FINANCE:
        try:
            checked = historical_receipt(base, contract, frozen, key=key)
        except (AssertionError, InvalidOperation) as exc:
            raise ValueError('Historical occurrence proof or provenance drift') from exc
        if receipt != checked:
            raise ValueError('Historical occurrence seal drift')
    if key == DEC23_MORNING_KEY:
        try:
            checked = morning_receipt(base, contract, receipt['evidence_dir'], frozen)
        except (AssertionError, InvalidOperation) as exc:
            raise ValueError('Original morning occurrence proof or provenance drift') from exc
        if receipt != json.loads(json.dumps(checked)):
            raise ValueError('Original morning occurrence proof or provenance drift')
    live = reader(contract)
    before = {s['properties']['sheetId']: s for s in frozen['sheets']}
    after = {s['properties']['sheetId']: s for s in live['sheets']}
    if set(before) != set(after) or any(
            authored(before[k]) != authored(after[k])
            and (k != contract['sheet_id'] or sorted_view(authored(before[k])) != sorted_view(authored(after[k])))
            for k in before):
        raise ValueError('Live workbook changed from validated financial snapshot; no replay')
    ids = []
    for grid in after[contract['sheet_id']].get('data', []):
        for row in grid.get('rowData', []):
            cells = row.get('values', [])
            match = re.search(r'^ID da conta: (\d+)\b', cells[0].get('note', '')) if cells else None
            if match:
                ids.append(match[1])
            # Effective calculated monetary values must also match, not just formulas.
    if len(ids) != accounts or len(set(ids)) != accounts or set(ids) != set(contract['account_ids']):
        raise ValueError('Live authorized account set mismatch')
    for old_grid, new_grid in zip(sorted_view(before[contract['sheet_id']])['data'], sorted_view(after[contract['sheet_id']])['data']):
        for old_row, new_row in zip(old_grid.get('rowData', []), new_grid.get('rowData', [])):
            for old_cell, new_cell in zip(old_row.get('values', []), new_row.get('values', [])):
                if old_cell.get('effectiveValue') != new_cell.get('effectiveValue'):
                    raise ValueError('Live calculated financial value mismatch')
    return receipt, contract


def render(receipt, contract):
    times = sorted(datetime.fromisoformat(t) for t in receipt['h_read_times'].values())
    slot = datetime.fromisoformat(receipt.get('scheduled_at', '2026-11-08T21:02:00-05:00'))
    metrics = datetime.fromisoformat(receipt.get('validated_metrics_at', '2026-11-09T01:14:29-05:00'))
    if receipt.get('continuity_key') in ACTIVE_OCCURRENCES:
        avg = ' e '.join('–'.join(datetime.fromisoformat(s).strftime('%d/%m') for s in p) for p in receipt['average_periods'])
        inv = receipt['invoices']
        due = f"{Decimal(inv['due_usd']):,.2f}".translate(str.maketrans(',.', '.,'))
        groups = receipt['groups']
        h_provenance = 'confirmados em outra execução, com os horários originais preservados' if receipt.get('H_cross_slot_proofs_preserved') else 'com os horários originais preservados'
        metrics_provenance = 'Métricas de rodada posterior conferidas em' if receipt.get('continuity_key') in (DEC23_MORNING_KEY, *HISTORICAL_FINANCE) and receipt.get('continuity_key') != DEC26_EVENING_KEY else 'Métricas conferidas em'
        d_summary = ('Nenhuma pendência nova de cobrança no cartão.' if receipt.get('continuity_key') in SEPARATE_FINANCE_DELIVERY
                     else 'Cobranças recentes reconciliadas. O crédito publicitário não substituiu a cobrança anterior.')
        if receipt.get('continuity_key') == DEC22_MORNING_KEY:
            d_summary = 'O evento pendente era crédito publicitário; a última cobrança no cartão foi preservada.'
        if receipt.get('continuity_key') == DEC22_AFTERNOON_KEY:
            d_summary = 'Dois eventos reconciliados: uma cobrança no cartão e um crédito publicitário. A cobrança mais recente já publicada foi preservada.'
        if receipt.get('continuity_key') == DEC26_MORNING_KEY:
            d_summary = (f"{len(receipt['D_original_events_reconciled'])} cobranças pagas no cartão confirmadas e registradas. "
                         f"{len(receipt['later_slot_pending_d'])} evento posterior segue na rodada correspondente.")
        if receipt.get('continuity_key') == DEC26_EVENING_KEY:
            d_summary = (f"Histórico de {len(receipt['D_original_events_reconciled'])} contas conciliado. "
                         'A última cobrança paga no cartão foi registrada; um crédito publicitário ficou de fora.')
        if receipt.get('continuity_key') in DEC26_PRIOR_SCOPES:
            d_summary = (f"{len(receipt['D_original_events_reconciled'])} cobranças pagas em cartão da ocorrência "
                         'conciliadas com a Meta; os valores já publicados foram preservados.')
        return (f"Atualização de {slot:%d/%m às %Hh%M} recuperada e conferida na aba Contas com saldo.\n"
                f"https://docs.google.com/spreadsheets/d/{contract['spreadsheet_id']}/edit#gid={contract['sheet_id']}\n\n"
                f"• {receipt['accounts']} contas conferidas: {groups['Cartão de crédito']} no cartão e {groups['Linha de crédito']} na linha. Três abas congeladas preservadas.\n"
                f"• {len(times)} saldos pendentes da lista Accounts, {h_provenance}.\n"
                f"• {metrics_provenance} {metrics:%d/%m às %Hh%M} ET. Média dos três dias completos ({avg}, conforme o fuso da conta); gasto de novembro preservado.\n"
                f"• Invoices de novembro: {inv['pending']} pendentes, total de US$ {due}.\n"
                f"• {d_summary} {len(receipt['historical_blank_d'])} campos de histórico sem confirmação continuam vazios; vazio não significa zero.\n\n"
                'Nenhum pagamento ou alteração de billing.')
    if receipt.get('continuity_key') == CURRENT_KEY:
        invoices = receipt['invoices']
        return (f"Atualização de {slot:%d/%m às %Hh%M} recuperada e validada.\n"
                'https://docs.google.com/spreadsheets/d/' + contract['spreadsheet_id']
                + '/edit#gid=' + str(contract['sheet_id']) + '\n\n'
                f"• 55/55 contas: 15 no cartão e 40 na linha; métricas de {metrics:%Hh%M} Eastern.\n"
                f"• H: 40/40 Outstanding balance, leituras de {times[0]:%Hh%M} a {times[-1]:%Hh%M}; horários preservados, sem republicação.\n"
                "• Média: 15–17/11 completos. Gasto de novembro: 01–18/11, com dia local parcial.\n"
                f"• Invoices de outubro: {invoices['pending']} pendentes, US$ {invoices['due_usd']}; coleta original preservada.\n"
                f"• D: {len(receipt['D_verified_published_ids'])} verificações renovadas; nenhuma pendência recente. {len(receipt['historical_blank_d'])} campos históricos vazios: sem prova do instrumento ou cobrança não localizada; vazio não é zero.\n"
                "• Fontes, links, notas, fórmulas e totais conferidos; outra aba preservada.\n\n"
                'Nenhum pagamento ou alteração de billing.')
    return (f"Atualização de {slot:%d/%m às %Hh%M} recuperada e validada.\n\n"
            f"47/47 contas: 11 no cartão e 36 na linha. Métricas renovadas em {metrics:%d/%m às %Hh%M} Eastern.\n"
            f"H: 36/36 saldos da lista Accounts, lidos entre {times[0]:%d/%m %Hh%M} e {times[-1]:%d/%m %Hh%M} Eastern; horários preservados, sem republicação. Não são valores de modal.\n"
            "Média diária: 06–08/11 completos. Gasto de novembro: 01–09/11, incluindo o dia local parcial.\n"
            "Invoices de outubro: 29 pendentes, US$ 417.702,93. Outra invoice de US$ 161,18 permanece fora das 47 contas e dos totais.\n\n"
            "D: pendências recentes resolvidas; nenhuma em pending_ui. Permanecem 35 campos históricos vazios: 34 sem prova do instrumento e Growpowerhub-US-SHEIN-EN-04-G004 sem cobrança localizada. Vazio não significa zero.\n\n"
            "IDs, grupos, fontes, links, notas, fórmulas e totais conferidos; outra aba preservada. Nenhum pagamento ou alteração de billing, orçamento ou cadência.\n\n"
            'https://docs.google.com/spreadsheets/d/' + contract['spreadsheet_id']
            + '/edit#gid=' + str(contract['sheet_id']))


def reconcile_evening_delivery(payload, *, get=None, key=DEC23_EVENING_KEY):
    """Distinguish the native deferral notice and other slots from this report."""
    from mgs_alert_transport import request, collection_url
    get = get or request
    url = collection_url(THREAD)
    _, _, slot, notice_id = ACTIVE_OCCURRENCES[key]
    stamp = datetime.fromisoformat(slot)
    slot_label = stamp.strftime('%d/%m')
    slot_time = stamp.strftime('%H[h:]%M')
    expected_notice = ('o PC1 está sem conexão' if key == DEC26_MORNING_KEY
                       else 'mas o PC1 está offline: a rodada ficou na fila' if key == DEC26_EVENING_KEY
                       else 'como o PC1 está inacessível' if key == DEC25_MORNING_KEY
                       else 'Atualização parcial das 14h02 ET:**' if key == DEC25_AFTERNOON_KEY
                       else 'o PC1 estava offline, então' if key == DEC25_EVENING_KEY
                       else 'Atualização parcial:** o PC1 estava offline' if key == DEC26_AFTERNOON_KEY
                       else 'o PC1 não respondeu pela rede e ficaram na fila de retomada' if key == DEC24_EVENING_KEY
                       else 'Você precisa autenticar a Meta no Chrome do PC1.' if key in HISTORICAL_FINANCE
                       else 'A atualização das 08h02 ET não foi concluída porque a API da Meta atingiu o limite de chamadas' if key == DEC24_MORNING_KEY
                       else 'A atualização das 21h02 ficou na fila')
    notice = get('GET', url + '/' + notice_id)
    if ((notice.get('id'), notice.get('channel_id'), notice.get('author', {}).get('id')) !=
            (notice_id, THREAD, '1496296175014252634')
            or f'(job_id: {JOB})' not in notice.get('content', '')
            or expected_notice not in notice['content']
            or (key == DEC25_AFTERNOON_KEY and 'o PC1 não respondeu pela rede' not in notice['content'])):
        raise ValueError('Original scheduled gate notice not verified')
    messages = get('GET', url + '?limit=100&after=' + notice_id)
    if not isinstance(messages, list) or len(messages) == 100:
        raise ValueError('Source-thread reconciliation incomplete; no POST')
    header = payload['content'].splitlines()[0]
    matches = []
    for message in messages:
        if (message.get('channel_id'), message.get('author', {}).get('id')) != (THREAD, '1496296175014252634'):
            continue
        content = message.get('content', '')
        if (message.get('nonce') == key or header in content
                or re.search(r'(?:' + re.escape(slot_label) + '|' + stamp.date().isoformat() + r')\b[^\n]{0,36}\b' + slot_time + r'\b', content, re.I)):
            if content != payload['content'] or not str(message.get('id', '')).isdigit():
                raise ValueError('Existing same-slot report candidate differs; no POST')
            matches.append(message['id'])
    if len(matches) > 1:
        raise ValueError('More than one same-slot report; no POST')
    return matches[0] if matches else None


def resume(job, *, base=BASE, reader=read_workbook, transport=None, verify_only=False, key=KEY):
    if not scope(job, key=key):
        raise ValueError('Original job changed, paused, active or unavailable; no delivery')
    run, snapshot = RECOVERIES[key]
    root = base / run
    with (root / 'financial-delivery.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        receipt, contract = validate(base, reader, key=key)
        path = root / 'financial-delivery.json'
        if path.exists():
            state = load(path)
            if state['snapshot_sha256'] != sha(root / snapshot):
                raise ValueError('Frozen delivery snapshot drift')
        else:
            if verify_only:
                raise ValueError('Source-thread business delivery not yet registered')
            state = {'continuity_key': key, 'status': 'PENDING', 'channel_id': THREAD,
                     'snapshot_sha256': sha(root / snapshot),
                     'payload': {'content': render(receipt, contract), 'embeds': [],
                                 'allowed_mentions': {'parse': [], 'users': [], 'roles': [], 'replied_user': False},
                                 'nonce': key, 'enforce_nonce': True}, 'message_id': None}
            atomic(path, state)
        if state['channel_id'] != THREAD or state['continuity_key'] != key:
            raise ValueError('Delivery target mismatch')
        if key in ACTIVE_OCCURRENCES and (state.get('message_id') == ACTIVE_OCCURRENCES[key][3]
                                          or state['payload'].get('nonce') != key
                                          or state['payload'].get('content') != render(receipt, contract)):
            raise ValueError('Delivery is not the exact frozen business report for this occurrence')
        if verify_only and not state.get('message_id'):
            raise ValueError('No accepted business report to GET-verify')
        if key in SEPARATE_FINANCE_DELIVERY and not state.get('message_id'):
            match = reconcile_evening_delivery(state['payload'], key=key)
            if match:
                state['message_id'] = match
                atomic(path, state)
            elif state.get('post_started'):
                raise ValueError('Ambiguous prior POST; preserve pending delivery without repost')
        elif state.get('post_started') and not state.get('message_id'):
            # A lost POST response is ambiguous: never send a second report.
            from mgs_alert_transport import request, collection_url
            messages = request('GET', collection_url(THREAD) + '?limit=100')
            matches = [m for m in messages if str(m.get('nonce')) == key and m.get('content') == state['payload']['content']]
            if len(matches) != 1:
                raise ValueError('Ambiguous prior POST; preserve pending delivery without repost')
            state['message_id'] = str(matches[0]['id'])
            atomic(path, state)
        if transport is None:
            from mgs_alert_transport import post_verified
            transport = post_verified
        if not state.get('message_id'):
            state['post_started'] = time.time()
            atomic(path, state)
        def accepted(mid):
            state['message_id'] = mid
            atomic(path, state)
        mid = transport(state['payload'], channel=THREAD, prior_id=state.get('message_id'), on_created=accepted)
        state.update(message_id=mid, status='GET_VERIFIED', verified_at=time.time())
        atomic(path, state)
        return {'status': 'OK', 'verified': True,
                'target': receipt['source_key'] if key == CURRENT_KEY or key in ACTIVE_OCCURRENCES else SOURCE,
                'receipt': str(path), 'at': state['verified_at'],
                **({'operation': key, 'slot': ACTIVE_OCCURRENCES[key][2], 'original_notice_id': ACTIVE_OCCURRENCES[key][3]} if key in ACTIVE_OCCURRENCES else {}),
                'message_id': mid, 'source': {'kind': 'native', 'profile': 'zeus',
                'job_id': JOB, 'thread_id': THREAD,
                'contract_hash': ACTIVE_OCCURRENCES[key][1] if key in ACTIVE_OCCURRENCES else CURRENT_HASH if key == CURRENT_KEY else HASH}}


def observation(job, *, base=BASE, only_key=None):
    try:
        for key, (run, _) in reversed(list(RECOVERIES.items())):
            if key != only_key and (only_key is not None or key in HISTORICAL_FINANCE):
                continue
            if not scope(job, key=key):
                continue
            if not (base / run / 'financial-delivery.json').exists():
                continue
            receipt = load(financial_receipt_path(base, key))
            # Never certify a different, later scheduled slot using this recovery.
            last = datetime.fromisoformat(job['last_run_at']).timestamp()
            # These adapters expressly keep the pinned successor's metrics;
            # last_run_at is the end of that tick, not its earlier sample time.
            if key not in DEC26_SUCCESSOR_SCOPES and last > datetime.fromisoformat(receipt['validated_metrics_at']).timestamp():
                continue
            return resume(job, base=base, verify_only=True, key=key)
        return None
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        return None
