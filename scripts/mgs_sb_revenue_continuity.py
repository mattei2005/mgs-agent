"""Read-only verification of the exact recovered Messenger revenue incident.

This adapter never runs the business sync, changes its schedule or posts a report.
It supplies the existing supervisor with live evidence for the original alert key.
"""
import fcntl
import hashlib
import importlib.util
import json
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import sqlite3
import time
import urllib.parse

BASE = Path('/root/mgs-agent')
KEY = '64078873756ff45895aade65'
ALERT = '1572239665250181151'
SOURCE_KEY = 'alert:' + ALERT
SHEET = '1sTkBE6RQPQ3obq1j6m8RSu_22beEUbZjkQ-OttI01XY'
EXPECTED_SHA = '900bde8902b44b6a50660da377ea48aa2dbba74726984c4565a486b493534453'
CENT = Decimal('0.01')
QUEUE_DB = Path('/root/.hermes/shared/automation-continuity/queue.sqlite3')
RUN_ROOT = QUEUE_DB.parent / 'runs'
RECOVERIES = {
    KEY: {'alert': ALERT, 'sha': EXPECTED_SHA, 'authority': '1571311723217035436',
          'start': '2026-11-15', 'end': '2026-11-17', 'days': 3},
    'd84eb6aaf2efe7742303e905': {
        'alert': '1577675480759402648',
        'sha': '54471744708d74df27e68522a8ee181c103b96119b53dfcdcd8abfb439ee8418',
        'authority': '1572624743071350866',
        'start': '2026-11-26', 'end': '2026-12-02', 'days': 7,
        'script_sha': '5c78105750b21c62f35eb2dc41f0db04188970de5c72170d1f2e0f7421d934ae',
    },
    '538052986cbf31fe2255d28a': {
        'alert': '1583111301587271804',
        'sha': '2f624f666c463a3dda518e9fb553f1928db68515f47382e6f66c5f8165b0c478',
        'authority': '1572624743071350866',
        'start': '2026-12-11', 'end': '2026-12-17', 'days': 7,
        'script_sha': '5c78105750b21c62f35eb2dc41f0db04188970de5c72170d1f2e0f7421d934ae',
        'private_receipt': True,
        'failed_at': '2026-12-17T08:19:06-05:00',
    },
    '0e72d2270f0106afd22985a3': {
        'alert': '1587821845401567356',
        'sha': 'ed300fba94b5ef58e9a8504fdbde452b89b9a33ac2b718122ee9e8300637a63f',
        'authority': '1572624743071350866',
        'start': '2026-12-24', 'end': '2026-12-30', 'days': 7,
        'script_sha': 'cdd0118b75cb751744c34322aa8bf9446e211c2907e1213245cc1440842bf89b',
        'private_receipt': True,
        'failed_at': '2026-12-30T08:17:08-05:00',
        'sparse_partition': True,
    },
}


def read_column(base, row_count):
    spec = importlib.util.spec_from_file_location('revenue_google_auth', base / 'scripts/mgs_google_workspace_auth.py')
    if spec is None or spec.loader is None:
        raise ValueError('Canonical Google helper unavailable')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    account = helper.load_service_account()
    if account.get('client_email') != 'mgsagent@mgs-core-prod.iam.gserviceaccount.com' or account.get('project_id') != 'mgs-core-prod':
        raise ValueError('Canonical Google identity mismatch')
    token = helper.service_account_access_token()
    area = urllib.parse.quote(f"'Migracao 22/06'!C1:C{row_count}", safe='')
    status, data = helper.api_json('GET', f'https://sheets.googleapis.com/v4/spreadsheets/{SHEET}/values/{area}?valueRenderOption=UNFORMATTED_VALUE', token, quota_project='mgs-core-prod')
    if status != 200:
        raise ValueError(f'Independent Sheets read HTTP {status}')
    return data.get('values') or []


def verification_only(key, source_key, source, *, run_root=RUN_ROOT):
    spec = RECOVERIES.get(key, {})
    alert = spec.get('alert')
    return (spec.get('private_receipt') is True and source_key == 'alert:' + str(alert)
            and source.get('alert_id') == alert and source.get('alert_channel') == '1498132022634483894'
            and (run_root / key / 'closure.json').is_file())


def observation(base=BASE, reader=None, now=None, queue_path=QUEUE_DB, key=KEY, run_root=RUN_ROOT):
    spec = RECOVERIES.get(key)
    if spec is None:
        return None
    alert = spec['alert']
    source_key = 'alert:' + alert
    if spec.get('private_receipt'):
        root = run_root / key
        checkpoint = root / 'closure.json'
    else:
        root = base / 'reports/automation-recovery' / key
        checkpoint = root / 'checkpoint.json'
    if not checkpoint.exists():
        return None
    # Do not add a recurring credential lookup once the original owner closed it.
    if queue_path is not None:
        try:
            with sqlite3.connect(f'file:{queue_path}?mode=ro', uri=True, timeout=5) as db:
                row = db.execute('SELECT source_key,state FROM requests WHERE key=?', (key,)).fetchone()
            if row is None or row[0] != source_key or row[1] in ('completed_validated', 'cancelled_owner'):
                return None
        except (OSError, sqlite3.Error):
            return None
    result = {'status': 'UNKNOWN', 'verified': False, 'target': source_key,
              'receipt': str(checkpoint), 'at': time.time() if now is None else now,
              'source': {'kind': 'alert', 'profile': 'zeus', 'alert_id': alert,
                         'alert_channel': '1498132022634483894'}}
    try:
        receipt = json.loads(checkpoint.read_text())
        if receipt.get('operation_id') != key or receipt.get('alert_id') != alert or receipt.get('status') != 'business_validated':
            raise ValueError('Wrong or incomplete occurrence receipt')
        if receipt.get('authority_message_id') != spec['authority']:
            raise ValueError('Wrong original authority')
        if receipt.get('target') != {'sheet_id': SHEET, 'tab': 'Migracao 22/06', 'gid': 542936436, 'column': 'C'}:
            raise ValueError('Wrong business target')
        state = json.loads((base / 'data/sb-messenger-revenue-sheet-sync-state.json').read_text())
        if state != receipt['canonical_state'] or state.get('status') != 'SYNC_OK' or state.get('readback') != 'exact_cents_ok':
            raise ValueError('Canonical state changed or not verified')
        if state.get('period_start') != spec['start'] or state.get('period_end') != spec['end'] or state.get('days') != spec['days'] or state.get('includes_current_day') is not True:
            raise ValueError('Wrong recovered report dates')
        if spec.get('sparse_partition') and not (
            state.get('sparse_scope_partition_verified') is True
            and receipt.get('sparse_independent_partition_verified') is True
            and receipt.get('independent_full_column_get') is True
        ):
            raise ValueError('Missing sparse report confirmation')
        if spec.get('failed_at'):
            started = datetime.fromisoformat(state['started_at_et'])
            completed = datetime.fromisoformat(state['completed_at_et'])
            failed = datetime.fromisoformat(spec['failed_at'])
            if not failed < started <= completed or completed.date().isoformat() != spec['end'] or state.get('current_day_partial') is not True:
                raise ValueError('Wrong recovered execution or cutoff')
        if spec.get('script_sha'):
            actual_sha = hashlib.sha256((base / 'scripts/sync-sb-messenger-revenue-sheet.py').read_bytes()).hexdigest()
            if actual_sha != spec['script_sha'] or receipt.get('script_sha256') != actual_sha:
                raise ValueError('Canonical runner drift')
            if receipt.get('other_columns_formulas_preserved') is not True:
                raise ValueError('Missing non-target preservation receipt')
        raw = (root / 'expected-column.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() != spec['sha']:
            raise ValueError('Frozen business write values changed')
        expected = json.loads(raw)
        row_count = expected['row_count']
        if type(row_count) is not int or not 220 <= row_count <= 10000:
            raise ValueError('Unexpected sheet bounds')
        wanted = {int(k): Decimal(v).quantize(CENT, rounding=ROUND_HALF_UP) for k, v in expected['values'].items()}
        if any(not 2 <= k <= row_count for k in wanted) or len(wanted) != state['written_rows']:
            raise ValueError('Expected row identity/count mismatch')
        with Path('/var/lock/sync_sb_messenger_revenue_sheet.lock').open('r') as lock:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            values = (reader or (lambda n: read_column(base, n)))(row_count)
        if not values or values[0] != [f"RECEITA {spec['days']} DIAS"] or len(values) > row_count:
            raise ValueError('Sheet header/bounds drift')
        actual = {}
        for row, cells in enumerate(values[1:], 2):
            if cells and str(cells[0]).strip():
                value = cells[0]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError('Non-numeric revenue value')
                actual[row] = Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)
        total = str(sum(actual.values(), Decimal(0)).quantize(CENT))
        if actual != wanted or total != state['written_total']:
            raise ValueError('Live full-column exact-cent mismatch')
        result.update(status='OK', verified=True, evidence={'written_rows': len(actual), 'written_total': total,
                      'period_start': state['period_start'], 'period_end': state['period_end'],
                      'expected_sha256': spec['sha'], 'live_google_get': True})
    except Exception as exc:
        result['receipt'] += '; unverified:' + type(exc).__name__
    return result
