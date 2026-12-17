"""Read-only closure for the frozen Dec 16 SMS revenue occurrence, not its next slot."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

SCRIPT = 'sync-sb-sms-revenue-daily.sh'
SOURCE = 'producer:' + SCRIPT
KEY = '14aaa3eaf928ea3c3503e772'
ALERT = '1583110291544084543'
CHANNEL = '1498132022634483894'
DAY = '2026-12-16'
PUBLISHER = 'digital-trust_creditoparaveiculo'
DOMAIN = 'creditoparaveiculo'
FAILED_AT = datetime.fromisoformat('2026-12-17T08:09:22-05:00').timestamp()
KIND = 'sb_sms_revenue_exact_wordpress_readback'
FIELDS = ('groups', 'source_rows', 'revenue_cents', 'net_revenue_cents', 'investment_cents')


def matches(source, observation, *, operation=None, alert_id=None):
    observation = observation or {}
    receipt = observation.get('receipt')
    return bool(source.get('kind') == 'producer' and source.get('script') == SCRIPT
                and operation in (None, KEY) and (alert_id or source.get('alert_id')) == ALERT
                and observation.get('target') == SOURCE and isinstance(receipt, dict)
                and (receipt.get('kind'), receipt.get('operation'), receipt.get('target_date')) == (KIND, KEY, DAY)
                and (receipt.get('alert_id'), receipt.get('publisher'), receipt.get('domain')) == (ALERT, PUBLISHER, DOMAIN)
                and receipt.get('wordpress_verified') is True and receipt.get('canonical_log_sha256'))


def canonical_success(base, now):
    """Require a successful canonical wrapper boundary after the original failed slot."""
    path = Path(base) / 'logs' / (SCRIPT.removesuffix('.sh') + '.log')
    with path.open('rb') as stream:
        stream.seek(max(0, path.stat().st_size - 262144))
        lines = stream.read(262144).decode('utf-8', 'replace').splitlines()
    found = candidate = None
    started = None
    for line in lines:
        boundary = re.fullmatch(r'\[([^]]+)\] sync-sb-sms-revenue-daily (START args=.*|END rc=\d+ attempts=\d+)', line)
        if boundary:
            stamp = datetime.fromisoformat(boundary[1]).timestamp()
            if boundary[2].startswith('START'):
                started, candidate = stamp, None
            else:
                if candidate and started and FAILED_AT < started <= stamp <= now and boundary[2].startswith('END rc=0 '):
                    row, digest = candidate
                    found = row, digest, started, stamp
                started, candidate = None, None
            continue
        if not started or started <= FAILED_AT or not line.startswith('{'):
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(item, dict) or item.get('target_date') != DAY:
            continue
        if item.get('status') == 'SYNC_FAILED':
            found = candidate = None  # a newer failure of this date outranks old success
            continue
        back = item.get('readback')
        if (item.get('status') == 'SYNC_OK' and isinstance(back, dict)
                and (back.get('status'), back.get('target_date')) == ('DAILY_REVENUE_IMPORT_OK', DAY)
                and all(type(item.get(k)) is int and type(back.get(k)) is int and item[k] == back[k] for k in FIELDS)
                and item['source_rows'] >= item['groups'] > 0):
            candidate = ({k: item[k] for k in FIELDS}, hashlib.sha256(line.encode()).hexdigest())
    return found


def wordpress_readback(base):
    # Same environment and interpreter as the deployed wrapper. This branch
    # intentionally avoids its business log and requires a shared writer lock.
    load = ('set -a; source /root/mgs-agent/.env >/dev/null 2>&1 || true; '
            'source /root/.hermes/profiles/zeus/.env >/dev/null 2>&1 || true; '
            'set +a; exec "$@"')
    run = subprocess.run([
        'flock', '-n', '-s', '/var/lock/sync_sb_sms_revenue_daily.lock', 'bash', '-c', load, 'sms-readback',
        '/root/.local/share/mgs/sb-venv/bin/python', str(Path(base) / 'scripts' / SCRIPT.replace('.sh', '.py')),
        '--date', DAY, '--verify-wordpress', '--no-alert',
    ], capture_output=True, text=True, timeout=50)
    if run.returncode:
        return None
    return json.loads(run.stdout.strip().splitlines()[-1])


def observation(source, *, base, active, now=None, readback=wordpress_readback):
    now = time.time() if now is None else now
    if ((source.get('continuity_key'), source.get('kind'), source.get('script'), source.get('alert_id'), source.get('alert_channel'))
            != (KEY, 'producer', SCRIPT, ALERT, CHANNEL) or active(source)):
        return None
    try:
        logged = canonical_success(base, now)
        if not logged:
            return None
        expected, digest, started, ended = logged
        got = readback(base)
        if (not isinstance(got, dict) or (got.get('status'), got.get('target_date'), got.get('publisher'), got.get('domain'))
                != ('WORDPRESS_READBACK', DAY, PUBLISHER, DOMAIN)
                or any(type(got.get(k)) is not int or got[k] != expected[k] for k in FIELDS)
                or got.get('unique_campaigns') != expected['groups']):
            return None
        synced = datetime.fromisoformat(got['newest_sync']).replace(tzinfo=timezone.utc).timestamp()
        if not started <= synced <= ended or active(source) or canonical_success(base, now) != logged:
            return None
    except (OSError, ValueError, TypeError, KeyError, IndexError, subprocess.TimeoutExpired):
        return None
    receipt = {'kind': KIND, 'operation': KEY, 'alert_id': ALERT, 'target_date': DAY, 'publisher': PUBLISHER,
               'domain': DOMAIN, 'canonical_log_sha256': digest, 'wordpress_verified': True,
               'latest_wp_sync': got['newest_sync'], 'fields': expected}
    return {'status': 'OK', 'verified': True, 'target': SOURCE, 'at': now, 'receipt': receipt, 'source': source}
