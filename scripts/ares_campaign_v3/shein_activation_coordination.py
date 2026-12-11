"""Scoped SHEIN handoff at ACTIVATION_PENDING; only local writer coordination."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

POLICY = Path('data/ares/meta-ads/policies/shein-activation-pending-coordination.json')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def policy(base):
    from .shein_manual_takeover import read
    p = read(base / POLICY)
    require(p.get('schema_version') == 1 and p.get('policy_id') == 'ares.shein.activation-pending.coordination-only'
            and p['scope']['operation'] == 'SHEIN-US-DIRECT'
            and p['scope']['action'] == 'retire_activation_coordination_only'
            and p['scope']['requires_explicit_manager_approval_per_predecessor'] is True
            and p['authority']['author_id'] == '344196393512075265', 'invalid activation coordination policy')
    return p


def message(get, thread, mid, *, bot=False):
    live = get(f'/channels/{thread}/messages/{mid}')
    require(live.get('id') == mid and live.get('channel_id') == thread and bool(live['author'].get('bot')) is bot
            and isinstance(live.get('content'), str) and bool(live.get('timestamp')), 'Discord message identity mismatch')
    return {'id': mid, 'thread_id': thread, 'author_id': live['author']['id'], 'content': live['content'],
            'timestamp': live['timestamp'], 'edited_timestamp': live.get('edited_timestamp'),
            'reply_id': (live.get('message_reference') or {}).get('message_id')}


def check_authority(p, rid, approval, prompt, delegation):
    sc = p['scope']; auth = p['authority']; first = p['initial_exact_approval']; text = prompt['content'].casefold()
    require(all(x['thread_id'] == sc['thread_id'] for x in (approval, prompt, delegation))
            and approval['author_id'] == sc['manager_id'] and prompt['author_id'] == '1508864261504630925'
            and (delegation['id'], delegation['author_id'], delegation['content']) == (auth['message_id'], auth['author_id'], auth['content'])
            and int(prompt['id']) < int(approval['id']), 'activation coordination authority mismatch')
    if rid == first['request_id']:
        require((approval['id'], approval['content'], prompt['id']) == (first['message_id'], first['content'], first['prompt_id'])
                and first['cohort'] in prompt['content'] and 'sem alterar as campanhas nem os anúncios' in text,
                'initial coordination approval mismatch')
    else:
        require(int(approval['id']) > int(auth['message_id']) and approval['reply_id'] == prompt['id']
                and rid in prompt['content'] and 'pendência operacional' in text
                and 'sem alterar as campanhas nem os anúncios' in text
                and approval['content'].strip().casefold() in {'sim', 'sim.', 'pode', 'pode.', 'autorizo', 'autorizo.'},
                'equivalent case requires explicit manager approval of scoped coordination')


def facts(base, rid):
    from . import shein_manual_takeover as manual, shein_request_queue as q
    p = policy(base); sc = p['scope']; account = sc['account_id']; root = manual.engine_root(base)
    directory = q.root(base) / 'single-clone' / rid
    paths = [directory / 'state.json', directory / 'manifest-sealed.json',
             root / 'checkpoints' / f'{rid}-{account}.json', root / 'activation' / f'{rid}-{account}.json',
             root.parent / 'audit' / f'{rid}.json']
    runner, _, cp, act, audit = map(manual.read, paths)
    req = runner['request']; er = runner['engine_result']; ids = er['campaign_ids']; bundles = cp['bundles']
    require((req['request_id'], str(req['account']), req['source_thread_id'], req['source_channel_id'], req['authorized_by']) ==
            (rid, account, sc['thread_id'], sc['parent_channel_id'], sc['manager_id']), 'predecessor outside delegated scope')
    require(runner['phase'] == 'ACTIVATION_PENDING' and not runner.get('summary') and not runner.get('activation_result')
            and runner.get('media_postprocess_complete') is True and er['status'] == 'COMPLETE_PAUSED'
            and er['request_id'] == rid and runner['qa_proof'].get('verified') is True
            and act['request_id'] == rid and act['phase'] == 'ACTIVATION_PENDING' and act.get('stage') == 'children_status_in_flight'
            and audit['status'] == 'COMPLETE_PAUSED' and audit['request_id'] == rid
            and str(cp['account_id']) == account and cp['status'] == 'COMPLETE'
            and cp.get('manual_reconciliation_required') is False
            and ids and len(ids) == len(set(ids)) and set(cp['campaign_ids']) == set(ids) == set(act['campaign_ids'])
            and set(runner['media_qa']) == set(ids), 'predecessor is not an equivalent activation recovery')
    expected = {}
    for key in ('campaign_ids', 'adset_ids', 'ad_ids'):
        items = [x for bundle in bundles for x in bundle[key]]
        require(items and len(set(items)) == len(items), 'invalid predecessor checkpoint coverage')
        expected[key] = set(items)
    require(expected['campaign_ids'] == set(ids) and all(b['status'] == 'COMPLETE' for b in bundles), 'predecessor bundle mismatch')
    return p, req, {str(x.relative_to(base)): manual.sha(x) for x in paths}, expected


def check_objects(campaigns, expected):
    from .shein_manual_takeover import scheduling_identity
    scheduling_identity(campaigns)
    seen = {k: [] for k in expected}
    signs = set()
    for row in campaigns:
        seen['campaign_ids'].append(row['id'])
        require(row['adsets'] and row['ads'], 'incomplete predecessor hierarchy')
        sets = {a['id'] for a in row['adsets']}
        seen['adset_ids'].extend(a['id'] for a in row['adsets'])
        for ad in row['ads']:
            require(ad['adset_id'] in sets and ad['creative_id'] and ad['primary_media'], 'predecessor child/media mismatch')
            seen['ad_ids'].append(ad['id'])
            signs.add(ad.get('effective_status'))
    require(all(len(seen[k]) == len(expected[k]) and set(seen[k]) == expected[k] for k in expected)
            and bool(signs & {'DISAPPROVED', 'WITH_ISSUES'}), 'predecessor coverage or external issue not verified')


def validate(base, rid, *, get=None):
    from . import shein_manual_takeover as manual
    rec = manual.read(manual.path(base, rid)); p, req, pins, expected = facts(base, rid)
    require(rec['schema_version'] == 1 and rec['classification'] == manual.STATUS
            and rec['request_id'] == rid and rec['account_id'] == str(req['account']) and rec['pins'] == pins
            and rec['policy_id'] == p['policy_id'] and rec['qa_certified'] is False
            and rec['reservation_release'] is False and rec['campaign_writes'] == rec['drive_writes'] == 0
            and rec.get('recorded_at'), 'activation coordination receipt mismatch')
    approval, prompt, delegation = (rec[k] for k in ('approval', 'prompt', 'delegation'))
    check_authority(p, rid, approval, prompt, delegation)
    if get is not None:
        for claim in (approval, prompt, delegation):
            require(message(get, claim['thread_id'], claim['id'], bot=claim is prompt) == claim, 'activation coordination source changed')
    check_objects(rec['campaigns'], expected)
    return rec


def reconcile(base, rid, *, approval_id, prompt_id):
    """Freeze local state under canonical locks; never issue a Meta POST."""
    from . import shein_manual_takeover as manual, shein_request_queue as q, shein_single_clone as driver
    from .shein_channel_authority import _get, verify
    from .coordination import AccountWriterLeaseStore
    from request_serialization import request_lock
    import subprocess

    require(os.environ.get('HERMES_PROFILE') == 'ares', 'owning Ares profile required')
    p = policy(base); scope = p['scope']; acct = scope['account_id']; thread = scope['thread_id']; root = manual.engine_root(base)
    scope_check = subprocess.run(['python3', str(base/'scripts/mgs-ares-asset-scope.py'), 'check-account', acct, '--json'],
                                 capture_output=True, text=True, check=True)
    allowed = json.loads(scope_check.stdout)
    require(allowed.get('allowed') is True and allowed.get('account_id') == acct and allowed.get('business_id') == '155263197283282',
            'account outside Digital Trust scope')
    job = q.job_path(base, rid)
    with ExitStack() as stack:
        for loc in (job.with_suffix('.dispatch.lock'), job.with_suffix('.lock'), q.root(base)/'single-clone'/f'account-{acct}.lock'):
            fcntl.flock(stack.enter_context(loc.open('a+')), fcntl.LOCK_EX | fcntl.LOCK_NB)
        stack.enter_context(request_lock(root/'request-locks', rid, blocking=False))
        require(not job.exists() or manual.read(job).get('status') != 'RUNNING', 'predecessor still executing')
        p, req, pins, expected = facts(base, rid)
        require(not (q.root(base)/'queue/decision-waits'/f'{rid}.json').exists()
                and not (q.root(base)/'queue/external-block-holds'/f'{rid}.json').exists(), 'predecessor has another coordination owner')
        profile = manual.read(base/'data/ares/meta-ads/operations/SHEIN-US-DIRECT-profiles.json')['profiles'][acct]
        approval = message(_get, thread, approval_id); prompt = message(_get, thread, prompt_id, bot=True)
        delegation = message(_get, thread, p['authority']['message_id'])
        check_authority(p, rid, approval, prompt, delegation)
        verify(req, profile, force=True)
        lease_path = root/'writer-leases'/f'{acct}.json'; lease = manual.read(lease_path)
        target = manual.path(base, rid)
        if target.exists():
            recovered = validate(base, rid, get=_get)
            require((recovered['approval'], recovered['prompt']) == (approval, prompt), 'existing coordination receipt belongs to another approval')
            if manual.lease_idle(root, lease) or (lease['request_id'] != rid and lease.get('started_at_utc')):
                return {'status': 'ALREADY_CLOSED', 'request_id': rid, 'receipt_sha256': manual.sha(target)}
        require(lease['account_id'] == acct and lease['request_id'] == rid and lease['status'] == 'ACTIVATION_PENDING'
                and lease['blocks_readers'] is True, 'foreign or changed writer lease')
        lease_sha = manual.sha(lease_path)
        backup = base/'data/ares/meta-ads/audit/maintenance'/f'coordination-{rid}'
        backup.mkdir(mode=0o700, exist_ok=True)
        for path in [*(base/x for x in pins), lease_path]:
            raw = path.read_bytes(); dest = backup/(path.parent.name+'-'+path.name)
            if not dest.exists():
                with dest.open('xb') as handle:
                    os.fchmod(handle.fileno(), 0o600); handle.write(raw); handle.flush(); os.fsync(handle.fileno())
            require(dest.read_bytes() == raw, 'coordination backup mismatch')
        if not target.exists():
            cfg = manual.read(root.parent/'config.json'); common = driver._load_common()
            token, _ = common.get_token_from_1password(cfg['accounts'][acct]['token_item'])
            campaigns = manual.capture_live(base, {'campaign_ids':sorted(expected['campaign_ids'])}, common, token, account=acct)
            check_objects(campaigns, expected)
            record = {'schema_version':1, 'classification':manual.STATUS, 'request_id':rid, 'account_id':acct,
                      'policy_id':p['policy_id'], 'pins':pins, 'campaigns':campaigns, 'approval':approval,
                      'prompt':prompt, 'delegation':delegation, 'recorded_at':datetime.now(timezone.utc).isoformat(),
                      'qa_certified':False, 'reservation_release':False, 'campaign_writes':0, 'drive_writes':0}
            require(facts(base,rid)[2] == pins and manual.sha(lease_path) == lease_sha, 'state changed before replay fence')
            q.atomic(target,record)
        validate(base, rid)
        AccountWriterLeaseStore(root).retire_manual(acct, rid, expected_sha256=lease_sha)
        require(manual.lease_idle(root,manual.read(lease_path)), 'activation coordination release readback failed')
        return {'status':manual.STATUS, 'request_id':rid, 'receipt_sha256':manual.sha(target),
                'campaigns':len(expected['campaign_ids']), 'ads':len(expected['ad_ids']), 'campaign_writes':0}
