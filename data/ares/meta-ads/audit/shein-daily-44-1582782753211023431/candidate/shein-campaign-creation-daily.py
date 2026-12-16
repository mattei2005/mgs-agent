#!/usr/bin/env python3
"""Daily SHEIN creation counts. Meta GET only; one exact Discord report."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import date, datetime
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

BASE = Path('/root/mgs-agent')
HOME = Path('/root/.hermes/profiles/ares')
POLICY = BASE / 'data/ares/meta-ads/policies/shein-campaign-creation-daily.json'
STATE = BASE / 'data/ares/meta-ads/state/shein-campaign-creation-daily'
NY = ZoneInfo('America/New_York')
BOT_ID = '1508864261504630925'
FIELDS = 'id,account_id,name,created_time,status'


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def load(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix(path.suffix + '.tmp')
    with tmp.open('w') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    tmp.chmod(0o600)
    os.replace(tmp, path)


def now():
    return datetime.now(NY)


def period(at, scheduled):
    at = at.astimezone(NY)
    cutoff = at.replace(hour=18, minute=8, second=0, microsecond=0) if scheduled else at
    return cutoff.replace(hour=0, minute=0, second=0, microsecond=0), cutoff


def clock_slot(at, hm):
    return at.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)


def await_publication(gate):
    if gate is None:
        return
    wait = (gate - now()).total_seconds()
    if wait > 0:
        assert wait <= 120, 'UNEXPECTED_PUBLICATION_WAIT'
        time.sleep(wait)
    assert now() >= gate, 'PUBLICATION_BEFORE_SCHEDULE'


def resolve(policy):
    assert policy['enabled'] and policy['mode'] == 'read_only_meta_discord_reports_only'
    assert policy['authorized_by_discord_id'] == '344196393512075265'
    assert policy['destination_thread_id'] == '1565084013763371009'
    catalog = load(BASE / policy['catalog'])['accounts']
    brands = set(policy['brands'])
    managers = set(policy['manager_codes'])
    approved = load(BASE / policy['approved_selection'])
    assert approved['authorization_message_id'] == policy['scope_expansion_authorization_message_id'], 'SCOPE_AUTHORITY_DRIFT'
    fields = ('account_id', 'name', 'manager_code', 'manager_name')
    identity = lambda a: tuple(a[k] for k in fields)
    expected = approved['accounts']
    approved_ids = {a['account_id'] for a in expected}
    assert len(expected) == len(approved_ids) == policy['expected_account_count'], 'APPROVED_SELECTION_INVALID'
    # Catalog admission is not report admission. Validate drift in the exact
    # signed-off projection, without reading unrelated accounts from Meta.
    accounts = [a for a in catalog if a['account_id'] in approved_ids]
    assert len(accounts) == len({a['account_id'] for a in accounts}) == policy['expected_account_count'], 'CATALOG_CARDINALITY_DRIFT'
    assert {identity(a) for a in accounts} == {identity(a) for a in expected}, 'UNAPPROVED_CATALOG_DRIFT'
    cells = Counter((a['manager_code'], a['name'].split('-')[0]) for a in accounts)
    expected_cells = Counter((a['manager_code'], a['name'].split('-')[0]) for a in expected)
    assert cells == expected_cells and set(cells) == {(m, b) for m in managers for b in brands}, 'APPROVED_CELL_DRIFT'
    for brand in sorted(brands):
        r = subprocess.run([sys.executable, str(BASE / 'scripts/mgs-domain-scope.py'), 'check', '--agent', 'ares', brand.lower() + '.com'], capture_output=True, text=True, timeout=15)
        assert r.returncode == 0, 'DOMAIN_SCOPE_REFUSED'
    for a in accounts:
        assert a['name'].split('-')[2] == 'SHEIN' and a['name'].endswith('-' + a['manager_code'])
        r = subprocess.run([sys.executable, str(BASE / 'scripts/mgs-ares-asset-scope.py'), 'check-account', a['account_id'], '--json'], capture_output=True, text=True, timeout=15)
        assert r.returncode == 0 and json.loads(r.stdout)['allowed'] is True, 'ACCOUNT_SCOPE_REFUSED'
    return sorted(accounts, key=lambda a: (a['manager_code'], a['name']))


def add_page(record, body, start, cutoff):
    assert isinstance(body.get('data'), list), 'INVALID_CAMPAIGN_BODY'
    seen = set(record['seen_ids'])
    selected = {c['id']: c for c in record['campaigns']}
    for c in body['data']:
        assert c['account_id'] == record['account_id'], 'CAMPAIGN_ACCOUNT_MISMATCH'
        assert c['id'].isdigit() and c.get('created_time'), 'CAMPAIGN_IDENTITY_MISSING'
        seen.add(c['id'])
        at = datetime.fromisoformat(c['created_time']).astimezone(NY)
        if start <= at <= cutoff:
            selected[c['id']] = {**c, 'created_time_eastern': at.isoformat()}
    record['seen_ids'] = sorted(seen)
    record['campaigns'] = list(selected.values())
    record['scanned'] = len(seen)
    record['pages'] += 1
    paging = body.get('paging', {})
    if paging.get('next'):
        cursor = paging.get('cursors', {}).get('after')
        assert cursor and cursor not in record['used_cursors'], 'REPEATED_CAMPAIGN_CURSOR'
        record['used_cursors'].append(cursor)
        record['after'] = cursor
    else:
        record['complete'] = True
        record['after'] = None
    record.pop('error', None)
    record['observed_at'] = now().isoformat()


def aggregate(snapshot, policy):
    snapshot_accounts = snapshot['accounts']
    assert len(snapshot_accounts) == len({a['account_id'] for a in snapshot_accounts}), 'DUPLICATE_SNAPSHOT_ACCOUNT'
    assert len(snapshot_accounts) == policy['expected_account_count'], 'INCOMPLETE_SNAPSHOT_SCOPE'
    assert {(a['manager_code'], a['brand']) for a in snapshot_accounts} == {(c, b) for c in policy['manager_codes'] for b in policy['brands']}, 'SNAPSHOT_CELL_SCOPE'
    campaign_ids = [c['id'] for a in snapshot_accounts for c in a['campaigns']]
    assert len(campaign_ids) == len(set(campaign_ids)), 'DUPLICATE_CAMPAIGN_ID'
    rows = []
    for code in policy['manager_codes']:
        accounts = [a for a in snapshot_accounts if a['manager_code'] == code]
        names = {a['manager'] for a in accounts}
        assert len(names) == 1
        cells = {}
        for brand in policy['brands']:
            found = [a for a in accounts if a['brand'] == brand]
            assert found, 'MISSING_SNAPSHOT_CELL'
            cells[brand] = sum(len(a['campaigns']) for a in found) if all(a['complete'] for a in found) else None
        rows.append({'code': code, 'manager': next(iter(names)), 'cells': cells,
                     'total': sum(cells.values()) if all(v is not None for v in cells.values()) else None})
    complete = all(a['complete'] for a in snapshot['accounts'])
    return {'rows': rows, 'complete': complete,
            'observed_total': sum(len(a['campaigns']) for a in snapshot['accounts']),
            'complete_accounts': sum(a['complete'] for a in snapshot['accounts']),
            'site_totals': {b: sum(r['cells'][b] for r in rows) if all(r['cells'][b] is not None for r in rows) else None for b in policy['brands']}}


def render(snapshot, policy, testing=False):
    counts = aggregate(snapshot, policy)
    start = datetime.fromisoformat(snapshot['start'])
    cutoff = datetime.fromisoformat(snapshot['cutoff'])
    n = lambda x: 'n/d' if x is None else str(x)
    labels = {'Boostingecon': 'Boost', 'Escalatepower': 'Escal', 'Growpowerhub': 'Grow', 'Mavroa': 'Mavroa', 'Vizioid': 'Vizio', 'Yolokfx': 'Yolo'}
    lines = [('**Teste do relatório diário — ' if testing else '**Campanhas novas SHEIN — ') + start.strftime('%d/%m/%Y') + '**',
             f"Período: **00h00–{cutoff:%Hh%M}, Eastern** · data real de criação na Meta.", '']
    for r in counts['rows']:
        lines.append(f"• **{r['manager']}: {n(r['total'])}**")
    lines += ['', '```text', f"{'Gestor':<8}" + ''.join(f"{labels[b]:>7}" for b in policy['brands']) + f"{'Total':>7}", '─' * 57]
    for r in counts['rows']:
        lines.append(f"{r['manager']:<8}" + ''.join(f"{n(r['cells'][b]):>7}" for b in policy['brands']) + f"{n(r['total']):>7}")
    lines += ['─' * 57, f"{'TOTAL':<8}" + ''.join(f"{n(counts['site_totals'][b]):>7}" for b in policy['brands']) + f"{n(counts['observed_total']) if counts['complete'] else 'n/d':>7}", '```']
    if counts['complete']:
        lines.append(f"**Total: {counts['observed_total']} campanhas · {counts['complete_accounts']}/{policy['expected_account_count']} contas consultadas.**")
    else:
        lines.append(f"⚠️ **Parcial: {counts['complete_accounts']}/{policy['expected_account_count']} contas concluídas; {counts['observed_total']} campanhas confirmadas.** n/d = consulta incompleta, não zero.")
    lines += ['Inclui clones/duplicações e campanhas pausadas; considera os objetos expostos pela API.',
              'Agrupamento pelo gestor responsável pela conta, não pela identidade de quem executou. Corte parcial do dia.']
    text = '\n'.join(lines)
    assert len(text) <= 1900, 'DISCORD_REPORT_TOO_LONG'
    return text


class Collector:
    def __init__(self, policy, root, accounts, start, cutoff):
        self.policy, self.root = policy, root
        self.start, self.cutoff = start, cutoff
        path = root / 'snapshot.json'
        selection = [{'id': a['account_id'], 'name': a['name'], 'manager': a['manager_code']} for a in accounts]
        signature = hashlib.sha256(json.dumps(selection, sort_keys=True).encode()).hexdigest()
        if path.exists():
            self.snapshot = load(path)
            assert (self.snapshot['start'], self.snapshot['cutoff'], self.snapshot['selection_signature']) == (start.isoformat(), cutoff.isoformat(), signature), 'SNAPSHOT_DRIFT'
        else:
            self.snapshot = {'source': 'Meta Graph v26.0', 'start': start.isoformat(), 'cutoff': cutoff.isoformat(), 'selection_signature': signature, 'accounts': [
                {'account_id': a['account_id'], 'name': a['name'], 'manager_code': a['manager_code'], 'manager': a['manager_name'], 'brand': a['name'].split('-')[0],
                 'identity_verified': False, 'complete': False, 'after': None, 'used_cursors': [], 'seen_ids': [], 'scanned': 0, 'pages': 0, 'campaigns': []} for a in accounts]}
        os.environ['ARES_META_GRAPH_VERSION'] = 'v26.0'
        self.meta = module('shein_creation_meta', BASE / 'scripts/ares-meta-common.py')
        contract = load(BASE / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json')
        self.token, _ = self.meta.get_token_from_1password(contract['credential_architecture']['shared_car_shein_bisu']['token_item'])
        self.flush()

    def flush(self):
        save(self.root / 'snapshot.json', self.snapshot)

    def batch(self, requests):
        status, rows, _ = self.meta.graph_batch_get(self.token, requests)
        if status != 200 or not isinstance(rows, list) or len(rows) != len(requests):
            raise RuntimeError('META_OUTER_BATCH_FAILED_' + str(status))
        assert [r['name'] for r in rows] == [r['name'] for r in requests], 'BATCH_IDENTITY_MISMATCH'
        return rows

    def collect(self):
        for recovery in range(2):
            pending = [a for a in self.snapshot['accounts'] if not a['identity_verified']]
            for offset in range(0, len(pending), 12):
                group = pending[offset:offset + 12]
                requests = [{'name': a['account_id'], 'path': 'act_' + a['account_id'], 'params': {'fields': 'id,name,business,currency,timezone_name'}} for a in group]
                for a, r in zip(group, self.batch(requests)):
                    b = r['body']
                    if r['code'] != 200:
                        a['error'] = {'stage': 'identity', 'http': r['code'], 'code': b.get('error', {}).get('code')}; continue
                    assert b['id'] == 'act_' + a['account_id'] and b['business']['id'] == self.policy['operational_business_id'], 'LIVE_ACCOUNT_SCOPE_MISMATCH'
                    assert b['name'] == a['name'], 'LIVE_ACCOUNT_NAME_DRIFT'
                    assert b['currency'] == 'USD' and b.get('timezone_name'), 'ACCOUNT_METADATA_MISSING'
                    a.update(identity_verified=True, currency=b['currency'], timezone_name=b['timezone_name'])
                    a.pop('error', None)
                self.flush()
            for _ in range(150):
                active = [a for a in self.snapshot['accounts'] if a['identity_verified'] and not a['complete'] and not a.get('error')]
                if not active: break
                for offset in range(0, len(active), 12):
                    group = active[offset:offset + 12]
                    requests = []
                    for a in group:
                        params = {'fields': FIELDS, 'limit': 100, 'effective_status': json.dumps(self.policy['accepted_edge_statuses'])}
                        if a['after']: params['after'] = a['after']
                        requests.append({'name': a['account_id'], 'path': 'act_' + a['account_id'] + '/campaigns', 'params': params})
                    for a, r in zip(group, self.batch(requests)):
                        b = r['body']
                        if r['code'] != 200:
                            a['error'] = {'stage': 'campaigns', 'http': r['code'], 'code': b.get('error', {}).get('code')}; continue
                        add_page(a, b, self.start, self.cutoff)
                    self.flush()
            if all(a['complete'] for a in self.snapshot['accounts']): break
            if recovery == 0:
                for a in self.snapshot['accounts']:
                    if not a['complete']: a.pop('error', None)
                self.flush()
        self.snapshot['completed_at'] = now().isoformat()
        self.flush()
        return self.snapshot


def deliver(discord, root, policy, content, key):
    target = policy['destination_thread_id']
    daily = module('shein_creation_transport_check', HOME / 'scripts/shein-daily-report.py')
    binding = {'thread_id': target, 'channel_id': policy['destination_parent_id']}
    verified = discord.verify([binding])
    channel = discord.call('GET', '/channels/' + target)
    assert channel.get('guild_id') == policy['destination_guild_id']
    save(root / 'destination-readback.json', verified)
    path = root / 'outbox.json'
    sha = hashlib.sha256(content.encode()).hexdigest()
    nonce = str(int(hashlib.sha256((key + sha).encode()).hexdigest()[:15], 16))
    intent = load(path) if path.exists() else {'key': key, 'thread_id': target, 'content': content, 'sha256': sha, 'nonce': nonce, 'status': 'PREPARED'}
    assert intent['sha256'] == sha and intent['content'] == content, 'OUTBOX_CONTENT_DRIFT'
    mid = intent.get('message_id')
    if not mid and intent['status'] == 'IN_FLIGHT':
        recent = discord.call('GET', '/channels/' + target + '/messages?limit=100')
        found = [m for m in recent if m['author']['id'] == BOT_ID and (str(m.get('nonce')) == nonce or m.get('content') == content)]
        assert len(found) == 1, 'AMBIGUOUS_POST_REQUIRES_RECONCILIATION'
        mid = found[0]['id']
        intent.update(message_id=mid, status='POST_RETURNED'); save(path, intent)
    if not mid:
        intent.update(status='IN_FLIGHT', started_at=now().isoformat()); save(path, intent)
        response = discord.call('POST', '/channels/' + target + '/messages', {'content': content, 'nonce': nonce, 'enforce_nonce': True, 'tts': False, 'allowed_mentions': {'parse': [], 'users': [], 'roles': [], 'replied_user': False}})
        mid = response['id']
        intent.update(message_id=mid, status='POST_RETURNED'); save(path, intent)
    message = discord.call('GET', '/channels/' + target + '/messages/' + mid)
    assert message['channel_id'] == target and message['author']['id'] == BOT_ID and message['content'] == content, 'DISCORD_EXACT_READBACK_FAILED'
    intent.update(status='GET_VERIFIED', verified_at=now().isoformat()); save(path, intent)
    return mid


def deadline(*_):
    raise RuntimeError('COLLECTION_DEADLINE_RESUMABLE')


def effective_policy(policy, day, root):
    change = policy.get('rejections')
    if not change:
        return policy
    previous = policy['previous_scope']
    old_day = day < date.fromisoformat(change['first_day'])
    existing = root / 'snapshot.json'
    old_snapshot = existing.is_file() and len(load(existing)['accounts']) == previous['expected_account_count']
    if old_day or old_snapshot:
        return {**policy, **previous, 'rejections': None}
    return policy


def sheet_projection(snapshot, sheet):
    p = sheet.config()
    approved = {a['account_id']: a for a in load(BASE / p['approved_selection'])['accounts']}
    rows = [a for a in snapshot['accounts'] if a['account_id'] in approved]
    assert len(rows) == len({a['account_id'] for a in rows}) == len(approved) == p['expected_account_count'], 'SHEET_PROJECTION_SCOPE'
    assert all(all(a[k] == approved[a['account_id']][k] for k in ('name', 'manager_code')) for a in rows), 'SHEET_PROJECTION_IDENTITY'
    return {**snapshot, 'accounts': rows}


def add_rejection_page(record, body):
    assert isinstance(body.get('data'), list), 'INVALID_AD_BODY'
    ids = set(record['ids'])
    for ad in body['data']:
        aid = ad.get('id')
        assert isinstance(aid, str) and aid.isascii() and aid.isdigit(), 'AD_IDENTITY_MISSING'
        assert ad.get('account_id') == record['account_id'], 'AD_ACCOUNT_MISMATCH'
        assert ad.get('effective_status') == 'DISAPPROVED', 'AD_STATUS_MISMATCH'
        ids.add(aid)
    paging = body.get('paging') or {}
    after = None
    if paging.get('next'):
        after = (paging.get('cursors') or {}).get('after')
        assert isinstance(after, str) and after and after not in record['used_cursors'], 'REPEATED_AD_CURSOR'
    # Commit all rows from this page only after validating rows and the cursor.
    record['ids'] = sorted(ids)
    record['after'] = after
    record['complete'] = after is None
    if after:
        record['used_cursors'].append(after)


def collect_rejections(runner, records, max_rounds):
    for attempt in range(2):
        blocked = set()
        for _ in range(max_rounds):
            active = [a for a in records if a['identity_verified'] and not a['complete'] and a['account_id'] not in blocked]
            if not active:
                break
            for off in range(0, len(active), 12):
                group = active[off:off + 12]
                requests = []
                for a in group:
                    params = {'fields': 'id,account_id,effective_status', 'limit': 100, 'effective_status': '["DISAPPROVED"]'}
                    if a['after']:
                        params['after'] = a['after']
                    requests.append({'name': a['account_id'], 'path': 'act_' + a['account_id'] + '/ads', 'params': params})
                try:
                    results = runner.batch(requests)
                except RuntimeError as exc:
                    if not str(exc).startswith('META_OUTER_BATCH_FAILED_'):
                        raise
                    blocked.update(a['account_id'] for a in group)
                    continue
                for a, result in zip(group, results):
                    if result['code'] != 200:
                        blocked.add(a['account_id'])
                        continue
                    try:
                        add_rejection_page(a, result['body'])
                    except (ValueError, AssertionError, TypeError, AttributeError):
                        blocked.add(a['account_id'])
        if not blocked:
            break


def render_rejections(records, policy, started, ended):
    assert len(records) == len({a['account_id'] for a in records}) == policy['expected_account_count'], 'REJECTION_SCOPE'
    complete = sum(a['complete'] for a in records)
    all_ids = [key for a in records if a['complete'] for key in a['ids']]
    assert len(all_ids) == len(set(all_ids)), 'CROSS_ACCOUNT_DUPLICATE_AD_ID'
    total = len(all_ids)
    lines = [f'**Anúncios SHEIN reprovados — {ended:%d/%m/%Y}**',
             f'Meta · consulta {started:%Hh%M}–{ended:%Hh%M} Eastern · **{complete}/{len(records)} contas**',
             f'**{"Total" if complete == len(records) else "Parcial confirmado"}: {total}** · n/d = conta sem leitura completa.',
             '```text', f"{'Conta / gestor':<26} {'Reprovados':>10}"]
    for a in sorted(records, key=lambda a: (a['brand'], not a['complete'], -len(a['ids']) if a['complete'] else 0, a['name'])):
        label = f"{a['brand']} {a['name'].split('-')[-2]} · {a['manager_code']}"
        count = str(len(a['ids'])) if a['complete'] else 'n/d'
        lines.append(f'{label:<26} {count:>10}')
    lines.append('```')
    text = '\n'.join(lines)
    assert len(text.encode('utf-16-le')) // 2 <= 1950, 'DISCORD_REJECTIONS_TOO_LONG'
    return text, complete, total


def finish_rejections(discord, root, policy, snapshot, accounts, day, expires, runner=None, publish=False):
    phase = root / 'rejections'
    intent_path = phase / 'outbox.json'
    report = phase / 'result.json'
    key = 'rejections-' + day.isoformat()
    if publish and intent_path.is_file():
        intent = load(intent_path)
        result = load(report)
        assert intent['content'] == result['text'], 'REJECTION_OUTBOX_DRIFT'
        mid = deliver(discord, phase, policy, result['text'], key)
        if not (phase / 'delivery.json').exists():
            save(phase / 'delivery.json', {'status': 'GET_VERIFIED', 'message_id': mid, 'complete_accounts': result['complete_accounts']})
        return mid
    if report.is_file():
        result = load(report)
    else:
        identities = {a['account_id']: a for a in snapshot['accounts']}
        assert {a['account_id'] for a in accounts} == set(identities), 'REJECTION_IDENTITY_DRIFT'
        records = []
        for a in accounts:
            identity = identities[a['account_id']]
            assert (identity['name'], identity['manager_code']) == (a['name'], a['manager_code']), 'REJECTION_IDENTITY_DRIFT'
            records.append({'account_id': a['account_id'], 'name': a['name'], 'brand': identity['brand'], 'manager_code': a['manager_code'],
                            'identity_verified': identity['identity_verified'], 'ids': [], 'used_cursors': [], 'after': None, 'complete': False})
        began = now()
        budget = min(policy['rejections']['timeout_seconds'], int(expires - time.monotonic()))
        if budget > 0:
            signal.alarm(budget)
            try:
                if runner is None:
                    runner = Collector(policy, root, accounts, datetime.fromisoformat(snapshot['start']), datetime.fromisoformat(snapshot['cutoff']))
                collect_rejections(runner, records, policy['rejections']['max_page_rounds'])
            except RuntimeError as exc:
                if str(exc) != 'COLLECTION_DEADLINE_RESUMABLE':
                    raise
            finally:
                signal.alarm(0)
        ended = now()
        text, count, total = render_rejections(records, policy, began, ended)
        result = {'text': text, 'complete_accounts': count, 'observed_total': total, 'started_at': began.isoformat(),
                  'ended_at': ended.isoformat(), 'accounts': [{'id': a['account_id'], 'count': len(a['ids']) if a['complete'] else None} for a in records]}
        save(report, result)
    if publish:
        mid = deliver(discord, phase, policy, result['text'], key)
        save(phase / 'delivery.json', {'status': 'GET_VERIFIED', 'message_id': mid, 'complete_accounts': result['complete_accounts']})
        return mid
    print(result['text'])
    return result


def safe_scheduled_rejections(discord, root, policy, snapshot, accounts, day, expires, runner=None):
    try:
        finish_rejections(discord, root, policy, snapshot, accounts, day, expires, runner, publish=True)
    except Exception as exc:
        # Campaigns were already verified. A failure here does not suppress that report
        # or the independent Sheet hook; an in-flight POST replays only via exact GET.
        save(root / 'rejections' / 'failure.json', {'error_type': type(exc).__name__, 'at': now().isoformat(), 'resumable': True})
        print('SHEIN_REJECTIONS_FAILED_RESUMABLE', file=sys.stderr)
        return False
    return True


def update_creation_sheet(snapshot, root):
    # Failure in the extra Sheet product must never suppress the existing report.
    try:
        sheet = module('creation_sheet_refresh', HOME / 'scripts/campaign-creation-sheet.py')
        result = sheet.refresh_verification(sheet_projection(snapshot, sheet))
        save(root / 'sheet-refresh.json', {'status': 'GET_VERIFIED', 'result': result, 'at': now().isoformat()})
    except Exception as exc:
        save(root / 'sheet-refresh.json', {'status': 'FAILED_RESUMABLE', 'error_type': type(exc).__name__, 'at': now().isoformat()})
        print('CREATION_SHEET_REFRESH_FAILED_DAILY_REPORT_PRESERVED', file=sys.stderr)


def main(args):
    policy = load(POLICY)
    at = now()
    recovery_date = getattr(args, 'recover_date', None)
    recovering = recovery_date is not None
    scheduled_run = args.scheduled or recovering
    if recovering:
        day = date.fromisoformat(recovery_date)
        assert day.isoformat() == recovery_date and day < at.date(), 'RECOVERY_DATE_NOT_PAST_ISO'
        start, cutoff = period(datetime.combine(day, datetime.min.time(), NY), True)
    else:
        start, cutoff = period(at, args.scheduled)
    if args.scheduled and at < clock_slot(at, policy.get('preparation_time', (18, 8))):
        return 0
    gate = clock_slot(at, policy.get('publication_time', (18, 8))) if args.scheduled else None
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (STATE / 'runner.lock').open('a+') as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: return 0
        root = STATE / (start.date().isoformat() if scheduled_run else 'validation-' + cutoff.strftime('%Y%m%dT%H%M%S'))
        if recovering and not root.is_dir():
            print('NO_DAILY_RUN_TO_RESUME', file=sys.stderr)
            return 1
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        policy = effective_policy(policy, start.date(), root)
        expires = time.monotonic() + policy['internal_deadline_seconds']
        transport = module('shein_creation_delivery', HOME / 'scripts/shein-daily-report.py')
        discord = transport.Discord()
        if (root / 'outbox.json').exists():
            intent = load(root / 'outbox.json')
            if intent['status'] != 'GET_VERIFIED':
                await_publication(gate)
            deliver(discord, root, policy, intent['content'], intent['key'])
            rejections_ok = True
            if args.scheduled and (root / 'snapshot.json').exists():
                snapshot = load(root / 'snapshot.json')
                if policy.get('rejections'):
                    signal.signal(signal.SIGALRM, deadline)
                    phase = root / 'rejections'
                    accounts = [] if (phase / 'outbox.json').exists() or (phase / 'result.json').exists() else resolve(policy)
                    rejections_ok = safe_scheduled_rejections(discord, root, policy, snapshot, accounts, start.date(), expires)
                if not (root / 'sheet-refresh.json').exists():
                    update_creation_sheet(snapshot, root)
            return 0 if rejections_ok else 1
        signal.signal(signal.SIGALRM, deadline)
        signal.alarm(policy['internal_deadline_seconds'])
        try:
            accounts = resolve(policy)
            runner = Collector(policy, root, accounts, start, cutoff)
            snapshot = runner.collect()
            counts = aggregate(snapshot, policy)
            content = render(snapshot, policy, args.publish_test)
            if recovering:
                content += f'\n*Recuperado em {now():%d/%m/%Y às %Hh%M} Eastern; sujeito aos objetos históricos ainda expostos pela API.*'
            save(root / 'counts.json', counts)
            (root / 'report.md').write_text(content + '\n')
            if recovering and not counts['complete']:
                raise RuntimeError('DAILY_RECOVERY_COLLECTION_INCOMPLETE')
            signal.alarm(0)
            rejections_ok = True
            if scheduled_run or args.publish_test:
                await_publication(gate)
                mid = deliver(discord, root, policy, content, ('test-' if args.publish_test else 'daily-') + start.date().isoformat())
                save(root / 'delivery.json', {'status': 'GET_VERIFIED', 'message_id': mid, 'thread_id': policy['destination_thread_id'], 'complete_accounts': counts['complete_accounts'], 'observed_total': counts['observed_total']})
                if args.scheduled and policy.get('rejections'):
                    rejections_ok = safe_scheduled_rejections(discord, root, policy, snapshot, accounts, start.date(), expires, runner)
                if not recovering:
                    update_creation_sheet(snapshot, root)
            else:
                discord.verify([{'thread_id': policy['destination_thread_id'], 'channel_id': policy['destination_parent_id']}])
                print(content)
                if policy.get('rejections'):
                    rejected = finish_rejections(discord, root, policy, snapshot, accounts, start.date(), expires, runner)
                    rejections_ok = rejected['complete_accounts'] == policy['expected_account_count']
            save(root / 'run.json', {'status': 'complete' if counts['complete'] else 'partial', 'root': str(root), 'completed_at': now().isoformat(), 'meta_writes': 0, 'complete_accounts': counts['complete_accounts'], 'observed_total': counts['observed_total']})
            return 0 if counts['complete'] and rejections_ok else 1
        except Exception as exc:
            signal.alarm(0)
            failure_path = root / ('recovery-failure.json' if recovering else 'failure.json')
            save(failure_path, {'error_type': type(exc).__name__, 'safe_code': str(exc)[:120] if isinstance(exc, (AssertionError, RuntimeError)) else 'TECHNICAL_FAILURE', 'at': now().isoformat(), 'resumable': True})
            if args.scheduled and not (root / 'outbox.json').exists():
                failure = f"⚠️ **Campanhas novas SHEIN — {start:%d/%m/%Y}**\nO relatório do corte das {cutoff:%Hh%M}, Eastern, não foi concluído. Nenhuma ausência de dados foi tratada como zero."
                await_publication(gate)
                deliver(discord, root / 'failure-notice', policy, failure, 'failure-' + start.date().isoformat())
            print('SHEIN_CREATION_REPORT_FAILED_RESUMABLE', file=sys.stderr)
            return 1


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--scheduled', action='store_true')
    mode.add_argument('--validate-live', action='store_true')
    mode.add_argument('--publish-test', action='store_true')
    mode.add_argument('--recover-date', metavar='YYYY-MM-DD', help='Resume an existing missed daily report using the original cutoff.')
    raise SystemExit(main(p.parse_args()))
