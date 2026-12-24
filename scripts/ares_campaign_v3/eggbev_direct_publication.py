"""Exact Eggbev Direct recovery in the central Engine. No generic writer grant.

The authorized Ares request runs under the existing account mutex. A canceled,
independently fenced historical claim stays byte-preserved and blocked for its
own lane. Neither its Meta objects nor its credentials are read by this route.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from request_serialization import request_lock

from .schema import Manifest, ManifestError

ACCOUNT = '1481815942722118'
THREAD = '1580936751915077752'
ORDER = '1585646022691127400'
REQUEST = 'eggbev-direct-' + ORDER
AUTHORITY = ('1585649406491889696', '1585663605116768360', '1585666781245349970', '1585669034094104668', '1585690962926112881')
OWNER = '344196393512075265'
OPERATION = 'Eggbev-US-CC-EN-DIRECT'
SOURCES = {'120251549495360507': 1, '120251607518140507': 5}
PAGE = '1571803049346148'
BUSINESS = '155263197283282'
SYSTEM_USER = '122095869861482193'
PIXEL = '935354115143283'
PREDECESSOR = 'eggbev03-c212-replacement-1571894746719330377'
RECEIPT_SHA = '479a788b516c5dd24f468241fa6f9beb23e8016f457f5fa35c02ea43a116498f'
CREATIVE = 'id,object_story_spec,asset_feed_spec,instagram_user_id,contextual_multi_ads,url_tags,video_id,degrees_of_freedom_spec,media_sourcing_spec'
SET_FIELDS = ('promoted_object', 'optimization_goal', 'targeting', 'billing_event', 'attribution_spec', 'bid_amount', 'bid_constraints', 'bid_strategy', 'is_dynamic_creative')
CAMPAIGN_FIELDS = ('objective', 'bid_strategy', 'buying_type', 'special_ad_categories')
_CURRENT: ContextVar[str | None] = ContextVar('eggbev03_direct_publication', default=None)


def require(ok, message):
    if not ok:
        raise ManifestError(message)


def load(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc(value):
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def manifest_admitted(manifest):
    from .prevalidation import content_digest
    return (manifest.operation == OPERATION and manifest.request_id == REQUEST
            and _CURRENT.get() == content_digest(manifest.raw))


def enabled(config):
    cfg = config.get('operation_accounts', {}).get(OPERATION, {}).get('accounts', {}).get(ACCOUNT, {})
    return (cfg.get('direct_publication_request') == REQUEST
            and config.get('enabled') is True and config.get('write_enabled') is True)


def shape(draft, config):
    from .operation_binding import validate_direct_plan
    require(enabled(config) and draft.operation == OPERATION and draft.request_id == REQUEST,
            'Direct publication is not installed for this request')
    require(draft.graph_version == config.get('graph_version') and draft.raw.get('prevalidated') is False
            and draft.raw.get('discord_origin') == {'thread_id': THREAD, 'message_id': ORDER},
            'Direct draft API version, origin or seal state mismatch')
    validate_direct_plan(draft, config)
    require(Counter(c.source_campaign_id for c in draft.campaigns) == SOURCES,
            'Direct publication requests exactly one 306 and five 440')
    require(all(c.account_id == ACCOUNT and c.mode == 'pure_clone' and c.status == 'PAUSED'
                and c.campaign_updates == {'daily_budget': '5000'} and len(c.ads) == 4
                and not c.reference and not c.cross_account_source
                for c in draft.campaigns), 'Direct PAUSED copy budget, scope or hierarchy mismatch')
    times = {utc(c.start_time) for c in draft.campaigns}
    require(len(times) == 1 and next(iter(times)) <= datetime.now(timezone.utc),
            'Direct creation must not schedule a future start')


def verify_human(config):
    from .operation_binding import read_discord, verify_discord_origin
    policy = config['operation_accounts'][OPERATION]
    for mid in (ORDER, *AUTHORITY):
        verify_discord_origin({'thread_id': THREAD, 'message_id': mid}, policy, THREAD)
        msg = read_discord(f'/channels/{THREAD}/messages/{mid}')
        require(msg.get('id') == mid and msg.get('channel_id') == THREAD and not msg.get('webhook_id')
                and not msg.get('author', {}).get('bot') and msg.get('author', {}).get('id') == OWNER,
                'Direct authority is not the verified human original')
        if mid == AUTHORITY[0]:
            require(all(k in msg.get('content', '') for k in SOURCES), 'Source authority IDs changed')
        if mid == AUTHORITY[-1]:
            require('Instagram da própria página' in msg.get('content', ''), 'Same-Page identity authority changed')


def fence(state, lease):
    """Pin exact locally canceled transaction, not an ambiguous or live writer."""
    from .operator_suspension import path
    receipt = path(state, ACCOUNT, PREDECESSOR)
    require(sha(receipt) == RECEIPT_SHA, 'Historical replay fence changed')
    proof = load(receipt)
    require(proof['status'] == 'CANCELLED_BY_OPERATOR_REPLAY_FENCED'
            and proof['superseded_by_request_id'] == REQUEST and proof['automatic_recovery_required'] is False,
            'Historical writer is not conclusively canceled')
    for name, digest in proof['source_record_hashes'].items():
        require(sha(name) == digest, 'Pinned historical evidence changed')
    current = load(lease)
    require(current.get('account_id') == ACCOUNT and current.get('request_id') == PREDECESSOR
            and current.get('status') == 'RECOVERY_PENDING' and current.get('blocks_readers') is True,
            'Unexpected or currently active account writer')
    return sha(lease)


@contextmanager
def coordinate(state):
    """Use real predecessor request lock and existing account flock; never replace lease."""
    import fcntl
    import os
    from .coordination import AccountWriterLeaseStore
    state = Path(state)
    lease = AccountWriterLeaseStore(state).path(ACCOUNT)
    with request_lock(state / 'request-locks', PREDECESSOR, blocking=False):
        fd = os.open(lease.with_suffix('.lock'), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            expected = fence(state, lease)
            yield ScopedLease(state, lease, expected)
        finally:
            os.close(fd)


class ScopedLease:
    """Engine lanes use the wrapper-owned real account lock, not a second lock."""
    def __init__(self, state, lease, expected):
        self.state = state
        self.lease = lease
        self.expected = expected
        self.closed = False

    def claim(self, account, request, *, status='IN_PROGRESS'):
        from .engine import _atomic_json
        from .operator_suspension import deny_replay
        require(not self.closed and account == ACCOUNT and request == REQUEST and sha(self.lease) == self.expected,
                'Direct account lock lost or ownership drift')
        deny_replay(self.state, account, request)
        result = {'status': status, 'account_id': account, 'request_id': request,
                  'historic_claim_sha256': self.expected, 'at': datetime.now(timezone.utc).isoformat()}
        _atomic_json(self.state / 'direct-publication' / (REQUEST + '-lease.json'), result)
        return result

    def mark(self, account, request, status):
        return self.claim(account, request, status=status)

    def release(self, account, request):
        # Engine creation also calls release; outer mutex remains held through QA/activation.
        return self.claim(account, request, status='STAGE_COMPLETE')


def get_factory(config):
    from .cli import load_common
    from .operation_binding import account_binding
    from .transport import GraphBatchTransport
    root = Path('/root/mgs-agent/data/ares/meta-ads/engine-v3')
    require(Path(config['state_root']).resolve() == root / 'state'
            and Path(config['audit_root']).resolve() == root / 'audit'
            and config.get('graph_version') == 'v26.0', 'Direct publisher requires the canonical state and Graph API version')
    binding = account_binding(config, OPERATION, ACCOUNT)
    common = load_common()
    common.configure_account_cache(binding)
    secret, _ = common.get_token_from_1password(binding['token_item'])

    def get(path, fields, **options):
        code, body, _ = common.graph_get(path, secret, {'fields': fields, **options})
        err = body.get('error') or {}
        require(code == 200, f'Direct Meta GET HTTP {code} ({err.get("code")}/{err.get("error_subcode")})')
        return body

    def factory(account):
        require(account == ACCOUNT, 'Direct transport account changed')
        return GraphBatchTransport(ACCOUNT, config['graph_version'], secret)

    actor = get('me', 'id,client_business_id')
    require(actor.get('id') == binding['token_user_id'] and str(actor.get('client_business_id')) == '155263197283282',
            'Direct Meta actor is not the approved System User')
    account = get('act_' + ACCOUNT, 'id,currency,account_status')
    require(account == {'id': 'act_' + ACCOUNT, 'currency': 'USD', 'account_status': 1},
            'Direct account identity/status/currency mismatch')
    require(config.get('require_appsecret_proof') is False, 'Direct transport must implement the configured proof policy')
    return get, factory


def check_page_binding(get):
    """Same-Page clone prerequisites: Page role, account pixel, live source identity."""
    try:
        page = get(PAGE, 'id,name,access_token')
        assigned = get(PAGE + '/assigned_users', 'id,tasks', business=BUSINESS, limit=100)
        pixels = get('act_' + ACCOUNT + '/adspixels', 'id,name', limit=100)
    except ManifestError as exc:
        raise ManifestError(f'Direct System User cannot verify source Page and pixel: {exc}') from None
    require(page.get('id') == PAGE and bool(page.pop('access_token', None)),
            'Direct System User has no Page advertising identity')
    for body in (assigned, pixels):
        require(isinstance(body.get('data'), list) and not (body.get('paging') or {}).get('next'),
                'Direct Page assignment or pixel readback is incomplete')
    tasks = [r.get('tasks') or [] for r in assigned['data'] if str(r.get('id')) == SYSTEM_USER]
    require(len(tasks) == 1 and 'ADVERTISE' in tasks[0], 'Direct System User Page ADVERTISE is not verified')
    require(sum(str(r.get('id')) == PIXEL for r in pixels['data']) == 1, 'Direct source pixel is not assigned to the account')


def edge(body, count):
    rows = body.get('data')
    require(isinstance(rows, list) and len(rows) == count and not (body.get('paging') or {}).get('next')
            and len({str(r.get('id')) for r in rows}) == count and all(r.get('id') for r in rows),
            'Direct tree GET incomplete or contains duplicate IDs')
    return rows


def query_parts(raw):
    u = urlsplit(raw)
    require((u.scheme, u.netloc, u.path, u.fragment) == ('https', 'eggbev.com', '/quiz/us/cc-v2/', ''),
            'Direct destination is not the approved quiz')
    pairs = parse_qsl(u.query, keep_blank_values=True, strict_parsing=True)
    require([v for k, v in pairs if k == 'placement'] in ([], ['{{placement}}']),
            'Unknown placement source override')
    return sorted((k, v) for k, v in pairs if k not in {'utm_campaign', 'utm_adgroup', 'placement'})


def source_creative_matches(original, target):
    from .creative_media import matches, source_links, video_slots
    def clean(value):
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items()}
        if isinstance(value, list):
            return [clean(v) for v in value]
        if isinstance(value, str) and value.startswith('https://eggbev.com/quiz/us/cc-v2/'):
            return repr(query_parts(value))
        return value
    a, b = map(deepcopy, (original, target))
    sa, sb = (a['object_story_spec'], b['object_story_spec'])
    sa['instagram_user_id'] = a.get('instagram_user_id') or sa.get('instagram_user_id')
    if sa['instagram_user_id'] is None and 'instagram_user_id' not in sb:
        del sa['instagram_user_id']
    return (a.get('url_tags') in {None, ''} and b.get('url_tags') == ''
            and sa.get('page_id') == sb.get('page_id') == PAGE
            and video_slots(a) == video_slots(b)
            and [query_parts(u) for u in source_links(a, sa)] == [query_parts(u) for u in source_links(b, sb)]
            and a.get('contextual_multi_ads') == b.get('contextual_multi_ads')
            and matches(clean(a), clean(b)))


def source_trees(get, draft):
    sources = {}
    for cid in SOURCES:
        c = get(cid, 'id,account_id,' + ','.join(CAMPAIGN_FIELDS))
        s = edge(get(cid + '/adsets', 'id,campaign_id,destination_type,' + ','.join(SET_FIELDS), limit=50), 1)[0]
        ads = edge(get(cid + '/ads', 'id,campaign_id,adset_id,creative{' + CREATIVE + '}', limit=50), 4)
        require(c.get('id') == cid and c.get('account_id') == ACCOUNT and c.get('objective') == 'OUTCOME_SALES'
                and s.get('campaign_id') == cid and s.get('destination_type') in {'WEBSITE', 'UNDEFINED'}
                and (s.get('promoted_object') or {}).get('pixel_id') == PIXEL
                and (s.get('promoted_object') or {}).get('custom_event_type') == 'ADD_TO_WISHLIST'
                and all(a.get('campaign_id') == cid and a.get('adset_id') == s['id'] for a in ads),
                'Direct live source is not the approved website tree')
        sources[cid] = (c, s, {a['id']: a['creative'] for a in ads})
    for spec in draft.campaigns:
        _, aset, ads = sources[spec.source_campaign_id]
        require(spec.source_adset_id == aset['id'] and {a.source_ad_id for a in spec.ads} == set(ads),
                'Direct draft changed source adset or source ad IDs')
        for ad in spec.ads:
            original = ads[ad.source_ad_id]
            target = ad.creative_payload
            story = original.get('object_story_spec') or {}
            inherited = {str(i) for i in (original.get('instagram_user_id'), story.get('instagram_user_id')) if i}
            require(len(inherited) == 1 and str((target.get('object_story_spec') or {}).get('instagram_user_id')) in inherited,
                    'Direct same-Page clone requires the verified inherited Instagram identity')
            require(source_creative_matches(original, target),
                    'Direct draft changed source Page, Instagram, creative, media or protected URL parameters')
    return sources


def names_unused(get, draft):
    names = {c.name for c in draft.campaigns}
    require(len(names) == 6, 'Direct publication requires six unique target names')
    tags = {re.search(r'\(b01fb03c[0-9]{3,}\)', n).group(0) for n in names}
    seen = set()
    cursor = None
    for _ in range(80):
        body = get('act_' + ACCOUNT + '/campaigns', 'id,name', limit=250, **({'after': cursor} if cursor else {}))
        rows, paging = body.get('data'), body.get('paging') or {}
        require(isinstance(rows, list) and all(r.get('id') and r.get('name') for r in rows), 'Direct naming census incomplete')
        require(not any(r['name'] in names or any(t in r['name'] for t in tags) for r in rows),
                'Direct target name or tracking sequence already exists; no duplicate attempted')
        if not paging.get('next'):
            return
        cursor = (paging.get('cursors') or {}).get('after')
        require(cursor and cursor not in seen, 'Direct naming pagination cannot be proved complete')
        seen.add(cursor)
    raise ManifestError('Direct naming census exceeded its bounded completeness limit')


def live_tree(get, spec, cid, source):
    from .creative_media import matches, video_slots
    from .creative_copy_policy import verify_creative
    csrc, ssrc, _ = source
    c = get(cid, 'id,account_id,name,daily_budget,status,configured_status,effective_status,start_time,' + ','.join(CAMPAIGN_FIELDS))
    s = edge(get(cid + '/adsets', 'id,campaign_id,name,status,configured_status,start_time,' + ','.join(SET_FIELDS), limit=50), 1)[0]
    ads = edge(get(cid + '/ads', 'id,campaign_id,adset_id,name,source_ad_id,status,configured_status,creative{' + CREATIVE + '}', limit=50), 4)
    now = datetime.now(timezone.utc)
    require(cid not in SOURCES and c.get('id') == cid and c.get('account_id') == ACCOUNT
            and c.get('name') == spec.name and str(c.get('daily_budget')) == '5000'
            and c.get('start_time') and utc(c['start_time']) <= now
            and all(c.get(k) == csrc.get(k) for k in CAMPAIGN_FIELDS), 'Direct campaign QA failed (account/budget/source/start)')
    require(s.get('campaign_id') == cid and s.get('name') == spec.adset_name
            and s.get('start_time') and utc(s['start_time']) <= now
            and all(s.get(k) == ssrc.get(k) for k in SET_FIELDS), 'Direct adset QA failed (source settings/start)')
    by_name = {a.name: a for a in spec.ads}
    require(set(by_name) == {row.get('name') for row in ads}, 'Direct ad names do not match')
    for row in ads:
        expected = by_name[row['name']]
        creative = row.get('creative') or {}
        require(row.get('campaign_id') == cid and row.get('adset_id') == s['id']
                and row.get('source_ad_id') == expected.source_ad_id and creative.get('id')
                and matches(creative, expected.creative_payload)
                and video_slots(creative) == video_slots(expected.creative_payload),
                'Direct ad QA failed (lineage/media/copy/tracking)')
        verify_creative(creative, expected.creative_payload)
    nodes = [c, s, *ads]
    require(all(configured(r) in {'ACTIVE', 'PAUSED'} for r in nodes), 'Unexpected Direct configured status')
    return nodes


def configured(row):
    return row.get('configured_status') or row.get('status')


def activate(engine, manifest, ids, get, sources):
    from .engine import _atomic_json
    from .planning import BundlePlan
    from .transport import BatchOperation
    require(len(ids) == len(set(ids)) == 6 and all(re.fullmatch(r'[1-9][0-9]{14,20}', cid) for cid in ids),
            'Direct activation requires the original six distinct campaign IDs')
    checkpoint = Path(engine.config['state_root']) / 'direct-publication' / (REQUEST + '-activation.json')
    old = load(checkpoint) if checkpoint.exists() else None
    trees = [live_tree(get, spec, cid, sources[spec.source_campaign_id]) for spec, cid in zip(manifest.campaigns, ids)]
    topology = [[n['id'] for n in tree] for tree in trees]
    node_ids = [node for tree in topology for node in tree]
    source_ids = set(SOURCES) | {s['id'] for _, s, _ in sources.values()} | {aid for _, _, ads in sources.values() for aid in ads}
    require(len(node_ids) == len(set(node_ids)) == 36 and not (set(node_ids) & source_ids), 'Direct activation nodes overlap source/other trees')
    identity = {'request_id': REQUEST, 'manifest_digest': manifest.digest, 'topology': topology}
    if old is None:
        require(all(configured(n) == 'PAUSED' for tree in trees for n in tree), 'All six full trees must be PAUSED before activation')
    else:
        require(all(old.get(k) == v for k, v in identity.items()), 'Direct activation checkpoint or topology drift')
    engine.writer_leases.mark(ACCOUNT, REQUEST, 'ACTIVATION_PENDING')
    transport = engine.transport_factory(ACCOUNT)
    attempt = datetime.now(timezone.utc).isoformat()
    # All trees read back first. On retry, status GETs suppress already-applied writes.
    for phase, parents in (('children', False), ('parents', True)):
        if parents:
            trees = [live_tree(get, spec, cid, sources[spec.source_campaign_id]) for spec, cid in zip(manifest.campaigns, ids)]
            require([[n['id'] for n in tree] for tree in trees] == topology
                    and all(configured(n) == 'ACTIVE' for tree in trees for n in tree[1:]),
                    'Direct child activation did not read back; no parent released')
        for i, (spec, tree) in enumerate(zip(manifest.campaigns, trees), 1):
            missing = [n['id'] for n in (tree[:1] if parents else tree[1:]) if configured(n) != 'ACTIVE']
            if not missing:
                continue
            quota_key = f'{REQUEST}:direct-activation:{attempt}:{phase}:{i}'
            engine.quota.reserve((spec.app_key, ACCOUNT), 3 * len(missing), request_id=quota_key)
            _atomic_json(checkpoint, {**identity, 'stage': phase, 'pending_ids': missing})
            bundle = BundlePlan(ACCOUNT, spec.app_key, i, (spec,), (), 0)
            engine._batch(bundle, transport, [BatchOperation('activate_' + n, 'POST', n,
                body={'status': 'ACTIVE'}, kind='activation_status') for n in missing], 'direct_activation_' + phase)
            engine.quota.complete((spec.app_key, ACCOUNT), quota_key)
    final = [live_tree(get, spec, cid, sources[spec.source_campaign_id]) for spec, cid in zip(manifest.campaigns, ids)]
    require([[n['id'] for n in tree] for tree in final] == topology
            and all(configured(n) == 'ACTIVE' for tree in final for n in tree), 'Direct final Meta hierarchy/status readback failed')
    result = {**identity, 'stage': 'COMPLETE_ACTIVE_READBACK', 'campaign_ids': ids,
              'effective_campaign_statuses': {t[0]['id']: t[0].get('effective_status') for t in final}}
    _atomic_json(checkpoint, result)
    engine.writer_leases.mark(ACCOUNT, REQUEST, 'COMPLETE_ACTIVE_READBACK')
    return result


def thumbnail_wire_ops(account, operations, stage):
    """Remove only redundant Graph output after sealing, before journaling wire intent."""
    from dataclasses import replace
    if stage not in {'existing_post_copy_and_creative', 'existing_post_recovery_materialize'}:
        return operations
    out = []
    for op in operations:
        if op.kind == 'creative_create' and op.method == 'POST':
            story = op.body.get('object_story_spec') or {}
            video = story.get('video_data') or {}
            if {'image_hash', 'image_url'} <= video.keys():
                require(account == ACCOUNT and op.relative_url == f'act_{ACCOUNT}/adcreatives'
                        and story.get('page_id') == PAGE and bool(video.get('video_id'))
                        and bool(video.get('image_hash')), 'Direct thumbnail projection outside verified Page/video/endpoint')
                body = deepcopy(op.body)
                body['object_story_spec']['video_data'].pop('image_url')
                op = replace(op, body=body)
        out.append(op)
    return out


def all_existing_post_children_rejected(bundle, record):
    """Only the initial exact per-slot Meta rejections prove no creative to adopt."""
    if bundle.account_id != ACCOUNT or bundle.index != 1 or record.get('stage') != 'shells_normalized':
        return False
    if any(record.get(k) for k in ('ad_ids', 'creative_ids', 'existing_post_creative_ids', 'existing_post_creative_conflicts')):
        return False
    journal = record.get('write_journal') or []
    if [r.get('stage') for r in journal] != ['campaign_copy', 'adset_copy', 'campaign_adset_update', 'existing_post_copy_and_creative']:
        return False
    entry = journal[-1]
    error = record.get('error') or {}
    detail = error.get('detail') or {}
    failed = entry.get('failed_children') or []
    if (entry.get('state') != 'PARTIAL_OR_UNCERTAIN' or entry.get('confirmed') != []
            or error.get('stage') != entry['stage'] or detail.get('successful_children') != []
            or detail.get('children') != failed):
        return False
    expected = {}
    for ci, c in enumerate(bundle.campaigns, 1):
        for ai, ad in enumerate(c.ads, 1):
            expected[f'existing_post_ad_copy_{ci}_{ai}'] = f'{ad.source_ad_id}/copies'
            expected[f'existing_post_creative_{ci}_{ai}'] = f'act_{ACCOUNT}/adcreatives'
    ops = entry.get('operations') or []
    if (len(expected) != 16 or len(ops) != len(expected) or len(failed) != len(expected)
            or {r.get('name') for r in failed} != set(expected)
            or dict((r.get('name'), r.get('path')) for r in ops if r.get('method') == 'POST') != expected):
        return False
    for child in failed:
        err = child.get('error') or {}
        if (child.get('code') != 400 or err.get('is_transient') is not False
                or (err.get('code'), err.get('error_subcode')) not in {(10, 1341012), (10, 3858749), (100, 1443051)}):
            return False
    return True


def publish(config, path, *, confirm_execute=False, read_only=False):
    from .engine import CampaignEngine, _atomic_json
    from .media_registry import MediaRegistry
    from .prevalidation import content_digest, prevalidate_payload
    state = Path(config['state_root'])
    draft = Manifest.from_dict(load(path))
    shape(draft, config)
    verify_human(config)
    get, factory = get_factory(config)
    check_page_binding(get)
    if read_only:
        sources = source_trees(get, draft)
        return {'status': 'DIRECT_LIVE_READ_ONLY_VERIFIED', 'request_id': REQUEST, 'sources': sorted(sources), 'meta_writes': 0}
    require(confirm_execute is True, 'Direct publication requires --confirm-execute')
    with coordinate(state) as lease:
        sources = source_trees(get, draft)
        sealed_path = state / 'direct-publication' / (REQUEST + '-sealed.json')
        if not (Path(config['audit_root']) / (REQUEST + '.json')).exists():
            names_unused(get, draft)
        token = _CURRENT.set(content_digest(draft.raw))
        try:
            if sealed_path.exists():
                sealed = load(sealed_path)
                require(content_digest(sealed) == _CURRENT.get(), 'Direct draft changed after sealing; use the original')
            else:
                sealed = prevalidate_payload(draft.raw, MediaRegistry(state / 'direct-publication' / 'no-new-media.json'))
                _atomic_json(sealed_path, sealed)
            manifest = Manifest.from_dict(sealed)
            class DirectEngine(CampaignEngine):
                _all_existing_post_children_rejected = staticmethod(all_existing_post_children_rejected)

                def _batch(self, bundle, transport, operations, stage):
                    return super()._batch(bundle, transport,
                        thumbnail_wire_ops(bundle.account_id, operations, stage), stage)

            engine = DirectEngine(config, transport_factory=factory)
            engine.writer_leases = lease
            result = engine.execute(manifest)
            if result['status'] != 'COMPLETE_PAUSED':
                return result
            return activate(engine, manifest, result['campaign_ids'], get, sources)
        finally:
            lease.closed = True
            _CURRENT.reset(token)
