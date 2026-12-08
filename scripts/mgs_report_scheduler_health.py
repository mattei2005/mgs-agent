"""Read-only receipts for existing SHEIN cron wrappers; no execution or POST."""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

SHEIN_ROOT = Path('/root/mgs-agent/data/ares/meta-ads/state')
POLICY_ROOT = SHEIN_ROOT.parent / 'policies'
WEEKLY = 'shein-campaign-creation-weekly'
WEEKLY_SCRIPT = f'ares/{WEEKLY}-cron.py'
WEEKLY_THREAD = '1565084013763371009'
WEEKLY_BOT = '1508864261504630925'
NY = ZoneInfo('America/New_York')
REPORTS = {
    'ares/shein-daily-cron.py': ('shein-daily-report', None, 36 * 3600),
    # 23:31 -> 09:32 is a deliberate overnight gap, including DST variation.
    'ares/shein-intraday-cron.py': ('shein-intraday-report', None, 12 * 3600),
    'ares/shein-campaign-creation-cron.py': ('shein-campaign-creation-daily', 36, 36 * 3600),
}


def weekly_slot(now):
    """Return the report week and most recent scheduled Monday fire in Eastern."""
    local = datetime.fromtimestamp(now, NY)
    fire = local.replace(hour=7, minute=2, second=0, microsecond=0) - timedelta(days=local.weekday())
    if local < fire:
        fire -= timedelta(days=7)
    return (fire.date() - timedelta(days=7)).isoformat(), fire


def weekly_receipt(home, policy_root, week, now):
    """Check the canonical frozen weekly inputs, counts and exact Discord intent."""
    def read(path):
        value = json.loads(path.read_text())
        if not isinstance(value, dict):
            raise ValueError('invalid weekly receipt object')
        return value

    def require(condition):
        if not condition:
            raise ValueError('incomplete or mismatched weekly receipt')

    def ts(value):
        value = datetime.fromisoformat(value)
        require(value.tzinfo is not None)
        return value.timestamp()

    def snowflake(value):
        return isinstance(value, str) and value.isascii() and value.isdecimal()

    policy = read(policy_root / f'{WEEKLY}.json')
    require(policy.get('enabled') is True and policy.get('authorized_by_discord_id') == '344196393512075265'
            and policy.get('authorization_message_id') == '1575049871080030280'
            and policy.get('source_thread_id') == policy.get('destination_thread_id') == WEEKLY_THREAD
            and policy.get('mode') == 'read_only_meta_discord_reports_only'
            and policy.get('schedule') == '2 7 * * 1' and policy.get('publication_time') == [7, 2]
            and policy.get('timezone') == NY.key and policy.get('meta_writes') is False and policy.get('sheet_writes') is False)
    expected = policy['expected_account_count']
    selection = read(policy_root / Path(policy['approved_selection']).name)
    require(selection.get('authorization_message_id') == policy['scope_expansion_authorization_message_id'])
    approved = selection['accounts']
    ids = {a['account_id'] for a in approved}
    require(type(expected) is int and len(approved) == len(ids) == expected and expected > 0 and all(map(snowflake, ids)))

    day = date.fromisoformat(week)
    require(day.isoformat() == week and day.weekday() == 0)
    start = datetime(day.year, day.month, day.day, tzinfo=NY)
    end = start + timedelta(days=7)
    fire = end.replace(hour=7, minute=2).timestamp()
    directory = home / week
    path = directory / 'run.json'
    run, snapshot, counts, delivery, intent = (
        read(directory / name) for name in ('run.json', 'snapshot.json', 'counts.json', 'delivery.json', 'outbox.json')
    )
    require(snapshot.get('start') == start.isoformat()
            and snapshot.get('cutoff') == (end - timedelta(microseconds=1)).isoformat())
    signature = [{'id': a['account_id'], 'name': a['name'], 'manager': a['manager_code']}
                 for a in sorted(approved, key=lambda a: (a['manager_code'], a['name']))]
    require(snapshot.get('selection_signature') == hashlib.sha256(json.dumps(signature, sort_keys=True).encode()).hexdigest())
    accounts = snapshot['accounts']
    require(len(accounts) == expected and all(a.get('complete') is True and a.get('identity_verified') is True for a in accounts))
    require({(a['account_id'], a['name'], a['manager_code'], a['manager']) for a in accounts}
            == {(a['account_id'], a['name'], a['manager_code'], a['manager_name']) for a in approved})
    campaigns = [c for a in accounts for c in a['campaigns']]
    require(all(c['account_id'] == a['account_id'] for a in accounts for c in a['campaigns']))
    require(len(campaigns) == len({c['id'] for c in campaigns}) == run.get('observed_total') == counts.get('observed_total')
            and all(snowflake(c['id']) and start.timestamp() <= ts(c['created_time']) < end.timestamp() for c in campaigns))
    require(run.get('status') == 'complete' and counts.get('complete') is True
            and run.get('complete_accounts') == counts.get('complete_accounts') == expected
            and run.get('meta_writes') == run.get('sheet_writes') == 0)
    complete = ts(run['completed_at'])
    require(fire <= ts(snapshot['completed_at']) <= ts(intent['started_at']) <= ts(intent['verified_at']) <= complete <= now)
    for name in ('failure.json', 'recovery-failure.json'):
        failure = directory / name
        if failure.exists():
            require(ts(read(failure)['at']) < complete)

    content = intent['content']
    digest = hashlib.sha256(content.encode()).hexdigest()
    key = 'weekly-' + week
    nonce = str(int(hashlib.sha256((key + digest).encode()).hexdigest()[:15], 16))
    mid = intent.get('message_id')
    require(intent.get('key') == key and intent.get('nonce') == nonce and intent.get('sha256') == digest
            and content == (directory / 'report.md').read_text().removesuffix('\n')
            and intent.get('status') == delivery.get('status') == 'GET_VERIFIED'
            and intent.get('thread_id') == delivery.get('thread_id') == WEEKLY_THREAD
            and snowflake(mid) and mid == delivery.get('message_id'))
    return path, {'period_start': week, 'thread_id': WEEKLY_THREAD, 'message_id': mid,
                  'sha256': digest, 'content': content, 'completed_at': complete, 'accounts': expected,
                  'campaigns': len(campaigns)}


def weekly_health(now, log_mtime, root, policy_root):
    week, fire = weekly_slot(now)
    try:
        _, receipt = weekly_receipt(root / WEEKLY, policy_root, week, now)
        if receipt['completed_at'] + 5 < log_mtime:
            return ('ERROR', f'weekly period={week}; producer log newer than the verified receipt')
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        directory = root / WEEKLY / week
        if (now < fire.timestamp() + 900 and log_mtime < fire.timestamp()
                and not any((directory / name).exists() for name in ('failure.json', 'recovery-failure.json', 'run.json'))):
            return ('WARMUP', f'weekly period={week}; awaiting its original scheduled delivery')
        return ('ERROR', f'weekly period={week}; exact complete/GET_VERIFIED receipt absent or invalid')
    return ('OK', f"verified weekly receipt period={week} accounts={receipt['accounts']} message={receipt['message_id']}; cadence unchanged")


def policy_report_count(directory, policy_root):
    """Read approved membership, never infer expected coverage from a receipt."""
    policy = json.loads((Path(policy_root) / (directory + '.json')).read_text())
    if not isinstance(policy, dict):
        raise ValueError('invalid report policy')
    expected = policy.get('expected_reports')
    accounts, threads = policy.get('account_ids'), policy.get('thread_ids')
    if (policy.get('enabled') is not True
            or policy.get('authorized_by_discord_id') != '344196393512075265'
            or type(expected) is not int or expected <= 0
            or not isinstance(accounts, list) or not isinstance(threads, list)):
        raise ValueError('invalid approved report membership')
    if (not all(isinstance(x, str) and x.isdigit() for x in accounts + threads)
            or len(accounts) != len(threads) or len(accounts) != expected
            or len(set(accounts)) != expected or len(set(threads)) != expected):
        raise ValueError('incomplete or duplicate report membership')
    return expected


def daily_recovery_receipt(home, attempt, expected):
    """Reconcile a failed wrapper with its exact D-1 frozen delivery journal.

    Never replace the historical failure or accept another day's green receipt.
    This is local receipt validation only: no collection, execution or POST.
    """
    failed = datetime.fromisoformat(str(attempt).replace('Z', '+00:00'))
    if failed.tzinfo is None:
        raise ValueError('naive wrapper time')
    day = (failed.astimezone(ZoneInfo('America/New_York')).date() - timedelta(days=1)).isoformat()
    directory = home / day
    path = directory / 'completion.json'

    def read(path):
        return json.loads(path.read_text())

    def require(condition):
        if not condition:
            raise ValueError('incomplete or mismatched daily recovery journal')

    completion = read(path)
    request = read(directory / 'request.json')
    require(isinstance(completion, dict) and isinstance(request, dict))
    require(completion.get('date') == request.get('date') == day)
    require(completion.get('status') == 'COMPLETE_GET_VERIFIED' and completion.get('accounts') == expected)
    completed = datetime.fromisoformat(str(completion.get('completed_at')).replace('Z', '+00:00'))
    require(completed.tzinfo is not None and completed >= failed)
    bindings = request.get('bindings')
    deliveries = completion.get('deliveries')
    if not isinstance(bindings, list) or not isinstance(deliveries, list):
        raise ValueError('invalid bindings or deliveries')
    require(len(bindings) == len(deliveries) == expected)
    require(all(isinstance(b, dict) for b in bindings + deliveries))
    pairs = {(b.get('account_id'), b.get('thread_id')) for b in bindings}
    require(len(pairs) == expected)
    require(len({p[0] for p in pairs}) == len({p[1] for p in pairs}) == expected)
    require(all(isinstance(a, str) and a.isdigit() and isinstance(t, str) and t.isdigit() for a, t in pairs))
    require({(d.get('account_id'), d.get('thread_id')) for d in deliveries} == pairs)
    message_ids = []
    for delivery in deliveries:
        account = directory / delivery['account_id']
        require(read(account / 'delivery.json') == delivery)
        require(delivery.get('status') == 'COMPLETE_GET_VERIFIED')
        parts = read(account / 'report.parts.json')
        receipts = delivery.get('parts')
        if not isinstance(parts, list) or not isinstance(receipts, list) or not parts:
            raise ValueError('invalid frozen parts or receipts')
        require(len(parts) == len(receipts) and all(isinstance(p, str) for p in parts))
        require('\n\n'.join(parts) == (account / 'report.md').read_text())
        for index, (text, receipt) in enumerate(zip(parts, receipts)):
            require(isinstance(receipt, dict))
            intent = read(account / f'delivery-intent-{index}.json')
            require(isinstance(intent, dict))
            require(receipt.get('verified') is True and receipt.get('part') == index)
            mid = receipt.get('id')
            require(isinstance(mid, str) and mid.isdigit())
            require(intent.get('message_id') == mid and intent.get('part') == index)
            require(intent.get('thread_id') == delivery['thread_id'] and intent.get('status') == 'GET_VERIFIED')
            require(intent.get('sha256') == hashlib.sha256(text.encode()).hexdigest())
            message_ids.append(mid)
    require(len(message_ids) == len(set(message_ids)) == completion.get('published_parts'))
    return path, completion


def report_health(script, now, log_mtime: float=0, root=None, policy_root=None):
    if script == WEEKLY_SCRIPT:
        return weekly_health(now, log_mtime, Path(root or SHEIN_ROOT), Path(policy_root or POLICY_ROOT))
    if script not in REPORTS:
        return None
    root = Path(root or SHEIN_ROOT)
    directory, expected, threshold = REPORTS[script]
    home = root / directory
    try:
        if expected is None:
            expected = policy_report_count(directory, policy_root or POLICY_ROOT)
        if directory == 'shein-campaign-creation-daily':
            candidates = sorted(home.glob('????-??-??/run.json'))
            if not candidates:
                return ('ERROR', 'report receipt absent; delivery not inferred from fresh log')
            path = candidates[-1]
            data = json.loads(path.read_text())
            delivery = json.loads(path.with_name('delivery.json').read_text())
            status = data.get('status') == 'complete' and delivery.get('status') == 'GET_VERIFIED'
            status = status and data.get('complete_accounts') == expected and delivery.get('complete_accounts') == expected
            status = status and bool(delivery.get('message_id'))
            stamp = data.get('completed_at')
        else:
            path = home / 'last-cron-result.json'
            data = json.loads(path.read_text())
            if 'returncode' in data:
                if data.get('returncode') != 0:
                    if directory != 'shein-daily-report':
                        return ('ERROR', 'report wrapper recorded failed attempt; delivery incomplete')
                    path, payload = daily_recovery_receipt(home, data.get('at'), expected)
                    stamp = payload.get('completed_at')
                else:
                    stamp = data.get('at')
                    payload = json.loads(data.get('stdout', ''))
            else:
                stamp = data.get('completed_at')
                payload = data
            status = payload.get('status') == 'COMPLETE_GET_VERIFIED' and payload.get('accounts') == expected
        parsed = datetime.fromisoformat(str(stamp).replace('Z', '+00:00'))
        if parsed.tzinfo is None:
            raise ValueError('naive receipt time')
        timestamp = parsed.timestamp()
        if timestamp > now + 300:
            raise ValueError('future receipt')
        if not status:
            return ('ERROR', 'report receipt does not prove complete account coverage and verified delivery')
        if path.stat().st_mtime + 5 < log_mtime:
            return None  # Do not hide a genuinely newer wrapper error.
        age = now - timestamp
        if age > threshold:
            return ('STALE', f'verified report receipt age={int(age)//60}min threshold={threshold//60}min')
        return ('OK', f'verified report receipt accounts={expected}; age={int(age)//60}min; cadence unchanged')
    except (OSError, ValueError, TypeError, KeyError):
        return ('ERROR', 'report receipt absent or unreadable; successful delivery not inferred')
