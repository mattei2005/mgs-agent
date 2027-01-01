"""Read-only occurrence verifier for the recovered SB token-monitor alert.

Never refresh authentication, run apply, or publish a business/diagnostic message.
The existing supervisor remains the only queue owner and delivery executor.
"""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import time
from datetime import datetime

BASE = Path('/root/mgs-agent')
KEY = '24c94f890699dee6148cf511'
ALERT = '1572362593874608159'
SOURCE_KEY = 'alert:' + ALERT
JAN01_RECOVERY = '2e2f71a4ff0aaccf514df74c'
JAN01_ALERT = '1588492628423483484'
RECOVERIES = {
    KEY: ALERT,
    'e853905050082dbd77669386': '1575042753283227769',
    '30a0fa5072c640801ae68885': '1577677620479262761',
    'cdd665cd23879e737e88f70a': '1583109662067134546',
    'e37bd440c556174244acbd6a': '1585808695391035392',
    JAN01_RECOVERY: JAN01_ALERT,
}
SUPPRESSION_RECOVERY = 'e37bd440c556174244acbd6a'
QUEUE_DB = Path('/root/.hermes/shared/automation-continuity/queue.sqlite3')

def verified_suppression_cursor(receipt, state):
    """Verify the frozen natural run applied only same-incident deduplication."""
    ids = receipt['suppressed_notification_ids']
    initial = receipt['preserved_cursor']
    if (not isinstance(ids, list) or not ids or type(initial) is not int
            or any(type(i) is not int or i <= initial for i in ids)
            or ids != sorted(set(ids))):
        raise ValueError('Invalid frozen suppression scope')
    run = receipt['natural_run_result']
    classification = run.get('classification', {})
    if (run.get('ok') is not True or run.get('mode') != 'suppressed'
            or run.get('payloads') != 0 or run.get('new_alerts') != len(ids)
            or run.get('notification_ids') != ids or classification.get('deliverable') != 0
            or classification.get('resolved') != 0 or classification.get('source_rows') != len(ids)
            or type(classification.get('suppressed_active')) is not int
            or not 0 < classification['suppressed_active'] <= len(ids)):
        raise ValueError('Natural run did not certify suppression')
    delivery = state.get('last_delivery') or {}
    if (delivery.get('at') != receipt['natural_tick_verified']
            or delivery.get('cursor_ids') != ids or delivery.get('notification_ids') != []
            or delivery.get('message_ids') != [] or not set(ids) <= set(state.get('delivered_ids', []))):
        raise ValueError('Suppression ledger differs from frozen natural run')
    return ids[-1]


def probe(base):
    command = ['flock', '-n', '/var/lock/monitor_sb_messenger_token_invalid.lock',
               'xvfb-run', '-a', '/root/.local/share/mgs/sb-venv/bin/python',
               str(base / 'scripts/monitor-sb-messenger-token-invalid.py'), '--dry-run']
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)
    if result.returncode:
        raise ValueError('Exact read-only consumer unavailable')
    lines = [line for line in result.stdout.splitlines() if line.startswith('{')]
    if not lines:
        raise ValueError('Consumer JSON missing')
    return json.loads(lines[-1])


def observation(base=BASE, reader=None, now=None, queue_path=QUEUE_DB, key=KEY, alert=ALERT):
    if RECOVERIES.get(key) != alert:
        return None
    source_key = 'alert:' + alert
    root = base / 'reports/automation-recovery' / key
    path = root / 'checkpoint.json'
    if not path.exists():
        return None
    if queue_path is not None:
        try:
            with sqlite3.connect(f'file:{queue_path}?mode=ro', uri=True, timeout=5) as db:
                row = db.execute('SELECT source_key,state FROM requests WHERE key=?', (key,)).fetchone()
            if row is None or row[0] != source_key or row[1] in ('completed_validated', 'cancelled_owner'):
                return None
        except (OSError, sqlite3.Error):
            return None
    now = time.time() if now is None else now
    result = {'status': 'UNKNOWN', 'verified': False, 'target': source_key,
              'receipt': str(path), 'at': now,
              'source': {'kind': 'alert', 'profile': 'zeus', 'alert_id': alert,
                         'alert_channel': '1498132022634483894'}}
    try:
        receipt = json.loads(path.read_text())
        if receipt.get('operation_key') != key or receipt.get('alert_id') != alert:
            raise ValueError('Occurrence identity mismatch')
        if receipt.get('authority_message_ids') != ['1569193434189668453', '1545180305961386055']:
            raise ValueError('Authority mismatch')
        if receipt.get('status') != 'business_recovered_waiting_supervisor_closure':
            raise ValueError('Recovery receipt not ready')
        apply_mode = receipt.get('apply_mode')
        suppressed = key == SUPPRESSION_RECOVERY and apply_mode == 'suppressed'
        if (receipt.get('initial_pending') is not None or receipt.get('apply_exit') != 0
                or (apply_mode != 'noop' and not suppressed)):
            raise ValueError('Business effects not certified')
        script = base / 'scripts/monitor-sb-messenger-token-invalid.py'
        if hashlib.sha256(script.read_bytes()).hexdigest() != receipt.get('canonical_script_sha256'):
            raise ValueError('Canonical consumer changed')
        state = json.loads((base / 'data/sb-messenger-token-invalid-monitor.json').read_text())
        stamp = datetime.fromisoformat(state['last_check']).timestamp()
        if stamp < receipt['natural_tick_not_before'] or stamp > now + 30 or now - stamp > 1200:
            raise ValueError('Fresh subsequent producer tick not verified')
        if key == JAN01_RECOVERY:
            tick = datetime.fromisoformat(receipt['natural_tick_verified']).timestamp()
            slot = datetime.fromisoformat('2027-01-01T05:12:00-05:00').timestamp()
            native = receipt['natural_run_result']
            if (receipt['natural_tick_not_before'] != slot or not slot <= tick < slot + 60
                    or stamp < tick or native.get('ok') is not True or native.get('mode') != 'noop'
                    or native.get('new_alerts') != 0 or native.get('last_seen_id') != receipt['preserved_cursor']):
                raise ValueError('Exact 05:12 ET natural no-op not certified')
        if state.get('consecutive_failures') != 0 or state.get('last_error') is not None or state.get('pending') is not None:
            raise ValueError('Canonical monitor still unhealthy or pending')
        cursor = verified_suppression_cursor(receipt, state) if suppressed else receipt['preserved_cursor']
        if state.get('last_seen_id') != cursor:
            raise ValueError('New business occurrence needs separate delivery reconciliation')
        live = (reader or probe)(base)
        if live.get('ok') is not True or live.get('mode') != 'noop' or live.get('new_alerts') != 0 or live.get('last_seen_id') != cursor:
            raise ValueError('Live exact-consumer no-op not verified')
        after = json.loads((base / 'data/sb-messenger-token-invalid-monitor.json').read_text())
        if after != state:
            raise ValueError('Concurrent producer state changed')
        result.update(status='OK', verified=True, evidence={
            'exact_consumer_live_read': True, 'natural_tick_last_check': state['last_check'],
            'cursor': state['last_seen_id'], 'alerts_seen': live['alerts_seen'],
            'new_alerts': 0, 'new_business_delivery_required': False,
            'credentials_changed': False})
        if suppressed:
            result['evidence']['suppressed_notification_ids'] = receipt['suppressed_notification_ids']
        if key == JAN01_RECOVERY:
            result['evidence']['recovered_slot'] = receipt['natural_tick_verified']
    except Exception as exc:
        result['receipt'] += '; unverified:' + type(exc).__name__
    return result
