"""Account-scoped SHEIN intake/readback adapter; all writes use CampaignEngine v3.

No new-media staging, credential mutation, recurring automation, or direct POST.
The rollout is deliberately limited to one PAUSED pure clone on YOLO G002.
"""
from __future__ import annotations

import copy
import fcntl
import importlib.util
import json
import os
import re
import tempfile
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse
from zoneinfo import ZoneInfo
from contextvars import ContextVar

from .engine import CampaignEngine
from .media_registry import MediaRegistry
from .prevalidation import prevalidate_payload, validate_account_policy
from .schema import Manifest
from .shein import _individual_dof, next_campaign_numbers
from .transport import FakeBatchTransport, GraphBatchTransport
from .creative_media import source_links, matches as media_creative_matches, video_slots

BASE = Path('/root/mgs-agent')
ACCOUNT_ID = '7840111366055613'
ACCOUNT_ALIAS = 'Yolokfx-US-SHEIN-EN-01-G002'
SYSTEM_USER_ID = '122095869861482193'
BUSINESS_ID = '155263197283282'
RODOLFO_ID = '344196393512075265'
ET = ZoneInfo('America/New_York')
REQUEST_FIELDS = {'request_id', 'account', 'source_number', 'budget_usd', 'start_time', 'status',
                  'authorized_by', 'source_thread_id', 'request_received_at', 'source_message_id',
                  'source_channel_id', 'mode', 'asset_refs', 'product_label'}
REQUEST_FIELDS.update({'quantity', 'preserve_posts', 'start_now', 'budget_from_reference', 'start_next_midnight', 'target_number', 'replaces_campaign_id'})
REQUEST_FIELDS.update({'bid_strategy', 'bid_usd', 'campaign_groups', 'manager_media_folder_id'})
REQUEST_FIELDS.update({'source_account', 'source_campaign_id', 'website_url', 'primary_text', 'target_page_id'})
REQUEST_FIELDS.add('target_quiz_version')
REQUEST_FIELDS.add('selected_source_campaign_id')
CURRENT_PROFILE: ContextVar[dict[str, Any] | None] = ContextVar('shein_account_profile', default=None)


def account_id():
    return (CURRENT_PROFILE.get() or {}).get('account_id', ACCOUNT_ID)


def account_alias():
    return (CURRENT_PROFILE.get() or {}).get('account_name', ACCOUNT_ALIAS)


def account_timezone():
    return ZoneInfo((CURRENT_PROFILE.get() or {}).get('timezone', 'America/New_York'))


class RouteBlocked(ValueError):
    """Only fixed, non-secret messages may be used in this exception."""


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'w') as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(raw, path)
    finally:
        if os.path.exists(raw):
            os.unlink(raw)


def budget_minor(value: Any) -> int:
    try:
        dollars = Decimal(str(value))
        cents = dollars * 100
        if not dollars.is_finite() or dollars <= 0 or cents != cents.to_integral_value():
            raise RouteBlocked('budget must be a positive exact USD cent amount')
        return int(cents)
    except (InvalidOperation, ValueError, TypeError, OverflowError) as exc:
        raise RouteBlocked('invalid USD budget') from exc


def aware_time(value: Any) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError()
        return parsed
    except (ValueError, TypeError) as exc:
        raise RouteBlocked('start and receipt timestamps require explicit timezone') from exc


def validate_request(request: dict[str, Any]) -> None:
    from .shein_quiz_delta import validate_intent as validate_quiz_delta
    validate_quiz_delta(request)
    from .shein_reference import validate_intent
    validate_intent(request)
    _exact_same_account_source(request)
    if set(request) - REQUEST_FIELDS:
        raise RouteBlocked('unknown request field')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,119}', str(request.get('request_id') or '')):
        raise RouteBlocked('invalid request_id')
    if not isinstance(request.get('account'), str) or not request['account']:
        raise RouteBlocked('exact account name or ID is required')
    if request.get('status') not in {'PAUSED', 'ACTIVE'}:
        raise RouteBlocked('explicit PAUSED or ACTIVE delivery status required')
    if not re.fullmatch(r'[0-9]{17,20}', str(request.get('authorized_by') or '')):
        raise RouteBlocked('canonical requester ID is required')
    if request.get('mode', 'pure_clone') not in {'pure_clone', 'from_zero_prestaged', 'clone_prestaged'}:
        raise RouteBlocked('unsupported SHEIN mode')
    if not re.fullmatch(r'[1-9][0-9]*', str(request.get('quantity', 1))) or not 1 <= int(request.get('quantity', 1)) <= 100:
        raise RouteBlocked('quantity must be an exact integer from 1 to 100')
    if not re.fullmatch(r'[1-9][0-9]*', str(request.get('source_number') or '')):
        raise RouteBlocked('source_number must be a positive integer')
    if 'target_number' in request:
        if not re.fullmatch(r'[1-9][0-9]*', str(request['target_number'])) or int(request.get('quantity', 1)) != 1:
            raise RouteBlocked('explicit replacement number requires one positive numbered campaign')
        if not re.fullmatch(r'[0-9]+', str(request.get('replaces_campaign_id') or '')):
            raise RouteBlocked('explicit replacement number requires exact replaced campaign ID')
    if not re.fullmatch(r'[0-9]{17,20}', str(request.get('source_thread_id') or '')):
        raise RouteBlocked('source thread ID is required')
    if 'preserve_posts' in request and not isinstance(request['preserve_posts'], bool):
        raise RouteBlocked('preserve_posts must be an explicit boolean')
    for flag in ['start_now', 'budget_from_reference', 'start_next_midnight']:
        if flag in request and not isinstance(request[flag], bool):
            raise RouteBlocked(flag + ' must be an explicit boolean')
    if request.get('budget_from_reference') is not True:
        budget_minor(request.get('budget_usd'))
    if request.get('start_now') is not True and request.get('start_next_midnight') is not True:
        aware_time(request.get('start_time'))
    if request.get('request_received_at'):
        aware_time(request['request_received_at'])
    if request.get('source_message_id'):
        mid = str(request['source_message_id'])
        if not re.fullmatch(r'[0-9]{17,20}', mid) or int(mid) >= 2**64:
            raise RouteBlocked('invalid source message snowflake')
    if request.get('campaign_groups') is not None:
        from .shein_grouped_media import validate_groups
        validate_groups(request)
    if request.get('manager_media_folder_id') is not None:
        if not re.fullmatch(r'[A-Za-z0-9_-]{10,100}', str(request['manager_media_folder_id'])) or request.get('mode') not in {'clone_prestaged', 'from_zero_prestaged'} or not request.get('campaign_groups'):
            raise RouteBlocked('manager media requires exact folder and explicit clone groups')
    if 'bid_strategy' in request or 'bid_usd' in request:
        from .shein_general import bid_delta
        if 'bid_strategy' in request:
            bid_delta(request, {'campaign': {'bid_strategy': 'LOWEST_COST_WITHOUT_CAP'}})
        else:
            budget_minor(request['bid_usd'])


def request_clock(request: dict[str, Any]):
    if request.get('request_received_at'):
        return aware_time(request['request_received_at']), 'gateway request receipt to readback'
    if request.get('source_message_id'):
        validate_request(request)
        milliseconds = (int(request['source_message_id']) >> 22) + 1420070400000
        return datetime.fromtimestamp(milliseconds / 1000, tz=timezone.utc), 'Discord message creation to readback'
    return None, 'runner start to readback; message timestamp unavailable'


def lookup_account(account: str, *, manager_code=None, channel_id=None) -> dict[str, Any]:
    catalog = json.loads((BASE / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT-accounts.json').read_text())
    if catalog.get('operation_id') != 'SHEIN-US-DIRECT':
        raise RouteBlocked('account catalog operation mismatch')
    rows = catalog.get('accounts') or []
    if len(rows) != catalog.get('account_count') or len({str(x.get('account_id')) for x in rows}) != len(rows):
        raise RouteBlocked('account catalog count or identity conflict')
    matches = [x for x in rows if account in {x.get('account_id'), x.get('name')}]
    if len(matches) != 1:
        raise RouteBlocked('account name or ID missing or ambiguous in canonical catalog')
    row = matches[0]
    if manager_code is not None and row.get('manager_code') != manager_code:
        raise RouteBlocked('account belongs to another manager')
    if channel_id is not None and row.get('channel_id') != channel_id:
        raise RouteBlocked('account belongs to another manager channel')
    return {'status': 'ACCOUNT_RESOLVED', 'snapshot_at_utc': catalog['snapshot_at_utc'], **row}


def _story(ad: dict[str, Any]) -> dict[str, Any]:
    return (ad.get('creative') or {}).get('object_story_spec') or ad.get('_reference_story') or {}


def lookup_page(identifier: str):
    catalog = json.loads((BASE / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT-pages.json').read_text())
    matches = [p for p in catalog.get('pages', []) if identifier in {p.get('page_id'), p.get('name')}]
    if len(matches) != 1:
        raise RouteBlocked('Page name/ID absent or ambiguous in compact BM catalog')
    return {'page_id': matches[0]['page_id'], 'name': matches[0]['name'], 'catalog_coverage': catalog.get('coverage')}


def build_manifest(request: dict[str, Any], source: dict[str, Any], number: int,
                   account_config: dict[str, Any]) -> dict[str, Any]:
    # These fields are produced after strict intake validation, not user inputs.
    # Keep schedule_adjustment in the resolved request for audit/continuation.
    validate_request({k: v for k, v in request.items()
                      if k not in {'_resolved_assets', 'schedule_adjustment'}})
    if account_config.get('shein_profile'):
        from .shein_general import build
        return build(request, source, number, account_config)
    # Legacy fixture/config compatibility; deployed general accounts use the compiler above.
    if request.get('status') != 'PAUSED' or request.get('authorized_by') != RODOLFO_ID:
        raise RouteBlocked('legacy fixture requires PAUSED Rodolfo request')
    if request.get('account') not in {ACCOUNT_ID, ACCOUNT_ALIAS}:
        raise RouteBlocked('legacy fixture account mismatch')
    if account_config.get('alias') != ACCOUNT_ALIAS or account_config.get('operation') != 'SHEIN-US-DIRECT':
        raise RouteBlocked('account registration mismatch')
    if 'pure_clone' not in (account_config.get('supported_modes') or []):
        raise RouteBlocked('account does not support pure_clone')
    campaign, adset, ads = source['campaign'], source['adset'], source['ads']
    source_number = int(request['source_number'])
    old = f'b01fb01c{source_number:03d}'
    new = f'b01fb01c{number:03d}'
    if (str(campaign.get('account_id')) != ACCOUNT_ID or campaign.get('objective') != 'OUTCOME_SALES'
            or int(campaign.get('daily_budget') or 0) <= 0):
        raise RouteBlocked('source account, sales objective or CBO budget invalid')
    if (adset.get('optimization_goal') != 'OFFSITE_CONVERSIONS'
            or (adset.get('promoted_object') or {}).get('custom_event_type') != 'ADD_TO_WISHLIST'):
        raise RouteBlocked('source event must be OFFSITE_CONVERSIONS / ADD_TO_WISHLIST')
    if not 1 <= len(ads) <= 5 or len({a.get('id') for a in ads}) != len(ads):
        raise RouteBlocked('one through five unique source ads required')
    source_name = str(campaign.get('name') or '')
    if not re.match(r'^' + str(source_number) + r'\s*-', source_name) or '(' + old + ')' not in source_name:
        raise RouteBlocked('source campaign number or account tracking prefix mismatch')
    if old + 'g01' not in str(adset.get('name') or ''):
        raise RouteBlocked('source adset tracking mismatch')
    local_start = aware_time(request['start_time']).astimezone(account_timezone())
    name = re.sub(r'\s+COPY\s+C\d+\s*$', '', source_name)
    name = re.sub(r'^' + str(source_number) + r'\b', str(number), name).replace(old, new)
    name = re.sub(r'\s+\d{2}/\d{2}(?=\s|$)', '', name)
    name = name.replace('(' + new + ')', '(' + new + ') ' + local_start.strftime('%d/%m')) + f' COPY C{source_number}'
    out_ads = []
    for ad in sorted(ads, key=lambda x: str(x.get('name') or '')):
        creative, story = ad.get('creative') or {}, _story(ad)
        post = str(creative.get('effective_object_story_id') or '')
        page = str(story.get('page_id') or '')
        if not ad.get('id') or str(ad['id']) == '0' or not page or not post.startswith(page + '_'):
            raise RouteBlocked('source ad or Page/post lineage invalid')
        if str(ad.get('adset_id')) != str(adset['id']):
            raise RouteBlocked('source ad does not belong to source adset')
        video = story.get('video_data') or {}
        link = (video.get('call_to_action') or {}).get('value', {}).get('link')
        parsed = urlparse(str(link or ''))
        if parsed.scheme != 'https' or parsed.hostname != 'yolokfx.com' or parsed.path != '/quiz/us/sh2-g002/':
            raise RouteBlocked('source destination outside this account route')
        effective = dict(parse_qsl(parsed.query, keep_blank_values=True))
        tags = dict(parse_qsl(str(creative.get('url_tags') or ''), keep_blank_values=True))
        effective.update(tags)
        expected = {'utm_source': 'facebook', 'utm_medium': 'g002-s', 'utm_campaign': old, 'utm_adgroup': old + 'g01'}
        if any(effective.get(k) != v for k, v in expected.items()):
            raise RouteBlocked('source effective tracking mismatch')
        target_tags = {**tags, 'utm_source': 'facebook', 'utm_medium': 'g002-s', 'utm_campaign': new, 'utm_adgroup': new + 'g01'}
        out_ads.append({'name': str(ad['name']), 'source_ad_id': str(ad['id']), 'creative_payload': {
            'name': f'SHEIN G002 C{number} {ad["name"]} COPY C{source_number}', 'object_story_id': post,
            'url_tags': urlencode(target_tags), 'degrees_of_freedom_spec': _individual_dof(creative)}})
    rid = request['request_id']
    return {'schema_version': 3, 'request_id': rid, 'operation': 'SHEIN-US-DIRECT', 'graph_version': 'v26.0',
            'created_at': datetime.now(timezone.utc).isoformat(), 'prevalidated': False, 'execution_mode': 'pure_clone',
            'campaigns': [{'idempotency_key': rid, 'app_key': account_config['app_key'], 'account_id': ACCOUNT_ID,
                'mode': 'pure_clone', 'creative_materialization_route': 'existing_post_two_phase',
                'source_campaign_id': str(campaign['id']), 'source_adset_id': str(adset['id']),
                'name': name, 'adset_name': adset['name'].replace(old, new), 'start_time': local_start.isoformat(),
                'status': 'PAUSED', 'campaign_updates': {'daily_budget': str(budget_minor(request['budget_usd'])),
                    'bid_strategy': campaign['bid_strategy']}, 'ads': out_ads}]}


def _same_time(a: Any, b: Any) -> bool:
    from .shein_continuation import schedule_matches
    return schedule_matches(b, a)


def verify_media_ads(desired, source, live, warnings):
    actual = {a.get('name'): a for a in live['ads']['data']}
    if len(actual) != len(desired['ads']):
        raise RouteBlocked('new-media ad names/count mismatch')
    source_posts = {a.get('creative', {}).get('effective_object_story_id') for a in source['ads']}
    for expected in desired['ads']:
        ad = actual.get(expected['name']) or {}
        cr = ad.get('creative') or {}
        cp = expected['creative_payload']; story = cr.get('object_story_spec') or {}
        image = expected['media'].get('media_type') == 'image'
        media_key = 'link_data' if image else 'video_data'
        vd = story.get(media_key) or {}; wanted = cp['object_story_spec'][media_key]
        if image and (story.get('video_data') or vd.get('image_hash') != expected['media']['image_hash'] or vd.get('link') != wanted.get('link')):
            raise RouteBlocked('exact image hash/type/destination mismatch')
        if ad.get('status') != desired['status'] or ad.get('issues_info') or str(ad.get('source_ad_id')) != str(expected['source_ad_id']):
            raise RouteBlocked('new-media status/lineage/issues mismatch')
        if str(ad.get('adset_id')) != str(live['adsets']['data'][0]['id']) or story.get('page_id') != cp['object_story_spec']['page_id']:
            raise RouteBlocked('new-media Page/adset mismatch')
        if not cr.get('effective_object_story_id') or cr['effective_object_story_id'] in source_posts:
            raise RouteBlocked('new-media creative reused a source post')
        for field in (['name', 'message', 'description'] if image else ['title', 'message', 'link_description']):
            if vd.get(field) != wanted.get(field):
                raise RouteBlocked('new-media copy mismatch')
        if (vd.get('call_to_action') or {}).get('type') != wanted['call_to_action']['type'] or (vd.get('call_to_action') or {}).get('value', {}).get('link') != wanted['call_to_action']['value']['link']:
            raise RouteBlocked('new-media CTA/destination mismatch')
        if dict(parse_qsl(cr.get('url_tags') or '')) != dict(parse_qsl(cp['url_tags'])):
            raise RouteBlocked('new-media tracking mismatch')
        if not image and desired['mode'] == 'from_zero_prestaged' and vd.get('video_id') != expected['media']['vertical_video_id']:
            raise RouteBlocked('direct creation media ID mismatch')
        if desired.get('reference') and cp.get('degrees_of_freedom_spec'):
            from .shein_reference import verify_degrees
            verify_degrees(cr.get('degrees_of_freedom_spec'), cp['degrees_of_freedom_spec'])
    return warnings


def verify_readback(payload: dict[str, Any], source: dict[str, Any], live: dict[str, Any]) -> list[str]:
    if payload['campaigns'][0]['mode'] in {'pure_clone', 'clone_prestaged', 'clone_page_switch'}:
        from .creative_copy_policy import effective as copy_effective, verify_creative as verify_copy_creative
        payload = copy.deepcopy(payload)
        for spec in payload['campaigns']:
            for slot in spec['ads']:
                slot['creative_payload'] = copy_effective(slot['creative_payload'])
        expected_by_name = {a['name']: a for a in payload['campaigns'][0]['ads']}
        for ad in live['ads'].get('data') or []:
            if ad.get('name') not in expected_by_name:
                raise RouteBlocked('copy policy unknown ad slot')
            verify_copy_creative(ad.get('creative') or {}, expected_by_name[ad['name']]['creative_payload'])
    desired, campaign = payload['campaigns'][0], live['campaign']
    expected_updates = desired.get('campaign_updates') or {k: desired['campaign_create'][k] for k in ['daily_budget', 'bid_strategy']}
    if any(str(campaign.get(k)) != str(v) for k, v in {'account_id': desired['account_id'], 'name': desired['name'],
            'status': desired['status'], **expected_updates}.items()):
        raise RouteBlocked('campaign readback mismatch')
    if desired['status'] == 'PAUSED' and campaign.get('effective_status') not in {'PAUSED', 'IN_PROCESS', 'PENDING_REVIEW'}:
        raise RouteBlocked('paused campaign effective status mismatch')
    from .shein_copy_schedule import proven_now_copy_time
    def schedule_ok(observed):
        return _same_time(observed, desired['start_time']) or (
            proven_now_copy_time(
                desired['start_time'], observed, request_id=payload['request_id'],
                account_id=desired['account_id'], campaign_id=campaign['id'],
                idempotency_key=desired['idempotency_key']))
    if not schedule_ok(campaign.get('start_time')):
        raise RouteBlocked('campaign schedule mismatch')
    sets, ads = live['adsets'].get('data') or [], live['ads'].get('data') or []
    if len(sets) != 1 or len(ads) != len(desired['ads']):
        raise RouteBlocked('target hierarchy count mismatch')
    target_set = sets[0]
    from .shein_reviewed_targeting import active_context, allows
    if active_context() is not None:
        allows(payload, source, live)
    if target_set.get('status') != desired['status'] or target_set.get('name') != desired['adset_name']:
        raise RouteBlocked('adset name/status mismatch')
    if not schedule_ok(target_set.get('start_time')):
        raise RouteBlocked('adset schedule mismatch')
    source_set = desired.get('adset_create') or source['adset']
    bid_expected = desired.get('adset_updates') if desired.get('bid_override') is True else source_set
    for field in ['bid_amount','bid_constraints']:
        if field not in bid_expected:
            continue
        observed = target_set.get(field)
        expected = bid_expected[field]
        equal = str(observed or '0') == str(expected) if field == 'bid_amount' else (observed or {}) == expected
        if not equal:
            raise RouteBlocked('target bid readback mismatch: ' + field)
    for field in ['attribution_spec', 'promoted_object', 'billing_event', 'optimization_goal', 'is_dynamic_creative']:
        if target_set.get(field) != source_set.get(field):
            raise RouteBlocked('source versus target adset field mismatch: ' + field)
    source_target = copy.deepcopy(source_set.get('targeting') or {})
    target_target = copy.deepcopy(target_set.get('targeting') or {})
    warnings = []
    from .reviewed_copy_omissions import warning as omission_review_warning
    if omission_review_warning():warnings.append(omission_review_warning())
    if source_target != target_target:
        source_flags = source_target.get('targeting_automation', {}).pop('individual_setting', None)
        target_flags = target_target.get('targeting_automation', {}).pop('individual_setting', None)
        # Recognize only the two observed optional age/gender omissions.
        # A preserved device suggestion is not a missing targeting constraint.
        known_source_flags = ({'age': 1, 'gender': 1}, {'age': 1, 'gender': 1, 'device': 1})
        expected_target_flags = {'device': 1} if source_flags == known_source_flags[1] else None
        if (source_flags not in known_source_flags or target_flags != expected_target_flags
                or source_target != target_target):
            from .shein_reviewed_targeting import allows
            if not allows(payload, source, live):
                raise RouteBlocked('unrecognized targeting divergence')
            warnings.append('Human review accepted only the sealed exact targeting deltas and existing IDs; copy is not literally identical')
        else:
            warnings.append('Meta omitted source optional age/gender suggestion flags; copy is not literally identical')
    if desired['mode'] != 'pure_clone':
        return verify_media_ads(desired, source, live, warnings)
    desired_ads = {x['source_ad_id']: x for x in desired['ads']}
    seen = set()
    for ad in ads:
        sid = str(ad.get('source_ad_id') or '')
        if sid not in desired_ads or sid in seen:
            raise RouteBlocked('ad lineage readback mismatch')
        seen.add(sid)
        expected = desired_ads[sid]
        creative = ad.get('creative') or {}
        if desired.get('creative_materialization_route') in {'source_definition_native_inherit','source_reference_destination_canary'}:
            from .shein_native_inheritance import verify_features
            verify_features(creative, expected['creative_payload'])
        if ad.get('status') != desired['status'] or ad.get('name') != expected['name'] or ad.get('issues_info'):
            raise RouteBlocked('ad name/status/issues mismatch')
        if str(ad.get('adset_id')) != str(target_set['id']):
            raise RouteBlocked('target adset association mismatch')
        from .shein_reviewed_background import effective, verify_creative
        from .creative_copy_policy import effective as copy_effective, verify_creative as verify_copy_creative
        resolved = copy_effective(expected['creative_payload'])
        verify_copy_creative(creative, expected['creative_payload'])
        verify_creative(creative, resolved)
        cp = effective(resolved)
        if cp.get('asset_feed_spec') or cp.get('object_story_spec'):
            source_creative = None
            if desired.get('creative_materialization_route') == 'source_definition_two_phase' and not expected.get('media'):
                source_matches = [row for row in source['ads'] if str(row['id']) == sid]
                if len(source_matches) != 1:
                    raise RouteBlocked('pure clone source creative identity ambiguous')
                source_creative = source_matches[0].get('creative')
            if not media_creative_matches(creative, cp, source_creative=source_creative):
                raise RouteBlocked('flexible media/copy/tracking readback mismatch')
        elif (creative.get('object_story_id') != cp['object_story_id']
                or creative.get('effective_object_story_id') != cp['object_story_id']
                or dict(parse_qsl(str(creative.get('url_tags') or ''))) != dict(parse_qsl(cp['url_tags']))):
            raise RouteBlocked('post or tracking readback mismatch')
    return warnings


class ReadOnlyClient:
    def __init__(self, common):
        self.common = common
        self.http_requests = 0
        self.logical_gets = 0

    def graph_get(self, path, token, params):
        self.http_requests += 1
        self.logical_gets += 1
        return self.common.graph_get(path, token, params)

    def graph_batch_get(self, token, requests):
        self.http_requests += 1
        self.logical_gets += len(requests)
        return self.common.graph_batch_get(token, requests)


def _batch(common, token, requests):
    http, rows, _ = common.graph_batch_get(token, requests)
    if http != 200 or not isinstance(rows, list) or len(rows) != len(requests):
        raise RouteBlocked('read-only Graph batch failed')
    if {row.get('name') for row in rows} != {item['name'] for item in requests}:
        raise RouteBlocked('read-only Graph batch identity mismatch')
    queries = {item['name']: item for item in requests}
    result = {}
    for row in rows:
        body = row.get('body')
        err = (body.get('error') or {}) if isinstance(body, dict) else {}
        if row.get('code') != 200 and err.get('code') == 4 and err.get('is_transient') is True:
            # Retry only this failed GET via the same guarded identity/transport.
            # Successful children are retained; the common helper owns backoff.
            query = queries[row['name']]
            retry_http, retry_body, _ = common.graph_get(query['path'], token, query.get('params'))
            row = {'name': row['name'], 'code': retry_http, 'body': retry_body}
            body = retry_body
            err = (body.get('error') or {}) if isinstance(body, dict) else {}
        if row.get('code') != 200 or not isinstance(body, dict) or err:
            raise RouteBlocked('read-only endpoint rejected: ' + str(row.get('name')) + '; code=' + str(err.get('code')))
        result[row['name']] = body
    return result


def _complete_edge(value: dict[str, Any]) -> list[dict[str, Any]]:
    if (value.get('paging') or {}).get('next'):
        raise RouteBlocked('pagination incomplete; no campaign write permitted')
    return list(value.get('data') or [])


def read_social(common, corporate_token, page_id: str, post_ids: list[str], *, page_token=None):
    unique = sorted(set(post_ids))
    if not unique or any(not post.startswith(page_id + '_') for post in unique):
        raise RouteBlocked('social read mixes or omits Page identity')
    if not page_token:
        http, page, _ = common.graph_get(page_id, corporate_token, {'fields': 'id,name,access_token'})
        if http != 200 or str(page.get('id')) != page_id or not page.get('access_token'):
            raise RouteBlocked('Page read identity unavailable')
        page_token = page['access_token']
    results = []
    for offset in range(0, len(unique), 50):
        chunk = unique[offset:offset + 50]
        rows = _batch(common, page_token, [{'name': 'post-' + str(i), 'path': post, 'params': {
            'fields': 'id,reactions.limit(0).summary(true),comments.limit(0).summary(true),shares'}} for i, post in enumerate(chunk, 1)])
        for i, post in enumerate(chunk, 1):
            body = rows['post-' + str(i)]
            if body.get('id') != post:
                raise RouteBlocked('social post identity mismatch')
            results.append({'post_id': post, 'reactions': (body.get('reactions') or {}).get('summary', {}).get('total_count'),
                'comments': (body.get('comments') or {}).get('summary', {}).get('total_count'),
                'shares': (body.get('shares') or {}).get('count')})
    return results


def _load_common():
    spec = importlib.util.spec_from_file_location('ares_shein_single_meta', BASE / 'scripts/ares-meta-common.py')
    if spec is None or spec.loader is None:
        raise RouteBlocked('canonical credential helper unavailable')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.GRAPH_VERSION = 'v26.0'
    return module


def seal_creation_pair(draft, config, registry):
    """Keep the approved ACTIVE intent immutable; stage multi-item creation PAUSED."""
    validate_account_policy(Manifest.from_dict(draft), config)
    target = prevalidate_payload(draft, registry)
    policy = config.get('shein_batch_activation') or {}
    barrier = len(draft['campaigns']) >= int(policy.get('minimum_quantity', 2)) and policy.get('enabled') is True
    if barrier and any(c['status'] == 'ACTIVE' for c in draft['campaigns']):
        creation = copy.deepcopy(draft)
        for campaign in creation['campaigns']:
            campaign['status'] = 'PAUSED'
        validate_account_policy(Manifest.from_dict(creation), config)
        creation = prevalidate_payload(creation, registry)
    else:
        creation = target
    return creation, target, barrier


def numbering_inventory(inventory):
    """Exclude exact operator-designated test IDs only from sequence calculation.

    Full inventory remains intact for identity, collision and write guards.
    Policies live in the account-bound canonical SHEIN profile, not requests.
    """
    profile = CURRENT_PROFILE.get() or {}
    policy = profile.get('campaign_numbering_exclusions')
    if policy is None:
        return inventory
    if (not isinstance(policy, dict) or policy.get('account_id') != profile.get('account_id')
            or policy.get('source_channel_id') != profile.get('channel_id')
            or not all(re.fullmatch(r'[0-9]{17,20}', str(policy.get(key) or ''))
                       for key in ['authorized_by', 'source_thread_id', 'source_message_id'])
            or not isinstance(policy.get('campaigns'), list) or not policy['campaigns']):
        raise RouteBlocked('invalid account-bound numbering exclusion policy')
    excluded = {}
    for item in policy['campaigns']:
        if (not isinstance(item, dict) or not re.fullmatch(r'[0-9]{5,30}', str(item.get('campaign_id') or ''))
                or not re.fullmatch(r'[1-9][0-9]*', str(item.get('number') or ''))
                or item['campaign_id'] in excluded):
            raise RouteBlocked('invalid exact numbering exclusion identity')
        excluded[item['campaign_id']] = int(item['number'])
    kept = []
    for row in inventory:
        if row.get('id') not in excluded:
            kept.append(row)
            continue
        number = re.match(r'^\s*([0-9]+)\s*-', str(row.get('name') or ''))
        if (not number or int(number[1]) != excluded[row['id']]
                or row.get('account_id', profile['account_id']) != profile['account_id']):
            raise RouteBlocked('numbering exclusion live identity changed')
    return kept


def reconcile_number(request, inventory, common, token):
    if 'target_number' not in request:
        sequence_rows = numbering_inventory(inventory)
        if request.get('source_account') and not sequence_rows:
            return 1
        return next_campaign_numbers(sequence_rows, 1)[0]
    number = int(request['target_number'])
    http, old, _ = common.graph_get(str(request['replaces_campaign_id']), token,
                                  {'fields': 'id,account_id,name,status,configured_status,effective_status'})
    label = re.match(r'^([0-9]+)\s*-', str(old.get('name') or ''))
    if http != 200 or old.get('account_id') != account_id() or not label or int(label[1]) != number or old.get('configured_status', old.get('status')) != 'DELETED':
        raise RouteBlocked('replacement slot not released by confirmed DELETED target')
    for row in inventory:
        label = re.match(r'^([0-9]+)\s*-', str(row.get('name') or ''))
        if label and int(label[1]) == number and row.get('status') != 'DELETED':
            raise RouteBlocked('replacement number is occupied by another live object')
    return number


def resolve_intent(request, source, *, now=None, profile=None):
    resolved = copy.deepcopy(request)
    account_profile = profile or CURRENT_PROFILE.get() or {}
    instant = now or datetime.now(timezone.utc)
    from .shein_schedule import elapsed_start_is_immediate
    if elapsed_start_is_immediate(request, account_profile, now=instant):
        resolved['start_now'] = True
        resolved['schedule_adjustment'] = {
            'requested_start_time': request['start_time'],
            'resolved_at': instant.isoformat(),
            'reason': 'EXPLICIT_SAME_ACCOUNT_DAY_ELAPSED',
            'intent': 'IMMEDIATE_AFTER_QA',
        }
    if request.get('budget_from_reference') is True:
        raw = str(source['campaign'].get('daily_budget') or '')
        if not re.fullmatch(r'[1-9][0-9]*', raw):
            raise RouteBlocked('source has no exact positive CBO daily budget to inherit')
        resolved['budget_usd'] = str(Decimal(raw) / Decimal(100))
    if request.get('start_next_midnight') is True and resolved.get('start_now') is not True:
        account_profile = profile or CURRENT_PROFILE.get() or {}
        if not account_profile.get('timezone'): raise RouteBlocked('default midnight requires verified account timezone')
        instant = now or datetime.now(timezone.utc)
        received, _ = request_clock(request)
        if received: instant = received
        if instant.tzinfo is None: raise RouteBlocked('midnight resolution requires timezone')
        local = instant.astimezone(ZoneInfo(account_profile['timezone']))
        next_date = local.date() + timedelta(days=1)
        resolved['start_time'] = datetime.combine(next_date, datetime.min.time(), tzinfo=ZoneInfo(account_profile['timezone'])).isoformat()
    if resolved.get('start_now') is True:
        resolved.pop('start_next_midnight', None)
        instant = now or datetime.now(timezone.utc)
        if instant.tzinfo is None: raise RouteBlocked('NOW resolution requires timezone')
        resolved['start_time'] = (instant.astimezone(timezone.utc) + timedelta(seconds=30)).replace(microsecond=0).isoformat()
    return resolved


def _exact_same_account_source(request):
    if 'selected_source_campaign_id' not in request:
        return None
    cid = request['selected_source_campaign_id']
    if (request.get('mode', 'pure_clone') != 'pure_clone' or 'source_account' in request
            or 'source_campaign_id' in request or 'website_url' in request
            or not isinstance(cid, str) or not re.fullmatch(r'[1-9][0-9]{1,31}', cid)):
        raise RouteBlocked('exact same-account source ID is supported only in pure_clone')
    return cid


def _campaign_number(name):
    match = re.match(r'^([0-9]+)\s*-', str(name or ''))
    return int(match[1]) if match else None


def _select_same_account_source(request, inventory):
    selected = _exact_same_account_source(request)
    candidates = {item['id'] for item in inventory
                  if _campaign_number(item.get('name')) == int(request['source_number'])}
    if selected is not None:
        if selected not in candidates:
            raise RouteBlocked('selected campaign ID does not match the same-account source number')
        return selected
    if len(candidates) != 1:
        raise RouteBlocked('source campaign missing or ambiguous')
    return next(iter(candidates))


def _prepare(request, config, common, token, *, reference_only=False, source_only=False):
    profile = CURRENT_PROFILE.get() or {}
    reference = profile.get('reference_profile')
    exact_source = _exact_same_account_source(request)
    if exact_source and reference:
        raise RouteBlocked('selected campaign ID requires a same-account source')
    queries = [
        {'name': 'account', 'path': 'act_' + account_id(), 'params': {'fields': 'id,name,currency,timezone_name,account_status,disable_reason,user_tasks'}},
        {'name': 'identity', 'path': 'me', 'params': {'fields': 'id,name,client_business_id'}},
        {'name': 'campaigns', 'path': 'act_' + account_id() + '/campaigns', 'params': {'fields': 'id,name,status,daily_budget', 'limit': 500}}]
    if reference:
        capability = config.get('shein_cross_account_reference') or {}
        if capability.get('enabled') is not True or capability.get('approved_by') != RODOLFO_ID:
            raise RouteBlocked('cross-account central capability unavailable before media preparation')
        if config['accounts'][reference['account_id']]['token_item'] != config['accounts'][account_id()]['token_item']:
            raise RouteBlocked('reference requires separately supported corporate credential binding')
        queries.append({'name': 'reference_account', 'path': 'act_' + reference['account_id'], 'params': {'fields': 'id,name,currency,timezone_name,account_status,disable_reason,user_tasks'}})
    pre = _batch(common, token, queries)
    a = pre['account']
    if (a.get('id') != 'act_' + account_id() or a.get('name') != account_alias() or a.get('currency') != 'USD'
            or a.get('timezone_name') != str(account_timezone()) or a.get('account_status') != 1
            or a.get('disable_reason') != 0 or 'ADVERTISE' not in (a.get('user_tasks') or [])):
        raise RouteBlocked('live account identity, health or access mismatch')
    if str(pre['identity'].get('id')) != SYSTEM_USER_ID or str(pre['identity'].get('client_business_id')) != BUSINESS_ID:
        raise RouteBlocked('corporate credential identity mismatch')
    inventory = _complete_edge(pre['campaigns'])
    if reference:
        ra = pre['reference_account']
        if (ra.get('id') != 'act_' + reference['account_id'] or ra.get('name') != reference['account_name']
                or ra.get('currency') != reference['currency'] or ra.get('timezone_name') != reference['timezone']
                or ra.get('account_status') != 1 or ra.get('disable_reason') != 0
                or not {'ANALYZE', 'ADVERTISE'}.issubset(ra.get('user_tasks') or [])):
            raise RouteBlocked('live reference account identity, health or access mismatch')
    cid = request['source_campaign_id'] if reference else _select_same_account_source(request, inventory)
    raw = _batch(common, token, [
        {'name': 'campaign', 'path': cid, 'params': {'fields': 'id,account_id,name,status,objective,daily_budget,bid_strategy,buying_type,special_ad_categories,special_ad_category_country'}},
        {'name': 'adsets', 'path': cid + '/adsets', 'params': {'fields': 'id,name,status,start_time,bid_amount,bid_constraints,bid_strategy,billing_event,optimization_goal,targeting,attribution_spec,promoted_object,is_dynamic_creative,regional_regulated_categories,regional_regulation_identities', 'limit': 50}},
        {'name': 'ads', 'path': cid + '/ads', 'params': {'fields': 'id,name,status,source_ad_id,adset_id,ad_schedule_start_time,ad_schedule_end_time,creative{id,name,object_story_id,effective_object_story_id,object_story_spec,asset_feed_spec,instagram_user_id,contextual_multi_ads,media_sourcing_spec,url_tags,degrees_of_freedom_spec}', 'limit': 50}}])
    expected_source_account = (reference or profile).get('account_id') or account_id()
    if raw['campaign'].get('id') != cid or raw['campaign'].get('account_id') != expected_source_account:
        raise RouteBlocked('live source campaign/account binding mismatch')
    if exact_source and (_campaign_number(raw['campaign'].get('name')) != int(request['source_number'])
                         or raw['campaign'].get('status') in {'DELETED', 'ARCHIVED'}):
        raise RouteBlocked('selected source number or eligibility changed in live readback')
    sets = [x for x in _complete_edge(raw['adsets']) if x.get('status') not in {'DELETED', 'ARCHIVED'}]
    ads = [x for x in _complete_edge(raw['ads']) if x.get('status') not in {'DELETED', 'ARCHIVED'}]
    if len(sets) != 1 or not 1 <= len(ads) <= 5:
        raise RouteBlocked('single-clone route requires one adset and one through five ads')
    # An existing-post source can omit object_story_spec; resolve one verified lineage hop.
    missing = [x for x in ads if not (x.get('creative') or {}).get('object_story_spec')]
    if missing:
        if any(not x.get('source_ad_id') or str(x['source_ad_id']) == '0' for x in missing):
            raise RouteBlocked('source post lacks a resolvable ad lineage')
        lineage = _batch(common, token, [{'name': str(x['id']), 'path': str(x['source_ad_id']), 'params': {
            'fields': 'id,creative{effective_object_story_id,object_story_spec,asset_feed_spec,instagram_user_id}'}} for x in missing])
        for ad in missing:
            parent = lineage[str(ad['id'])].get('creative') or {}
            if parent.get('effective_object_story_id') != ad['creative'].get('effective_object_story_id') or not parent.get('object_story_spec'):
                raise RouteBlocked('upstream Page/post lineage does not match')
            ad['_reference_story'] = parent['object_story_spec']
            if parent.get('asset_feed_spec'):
                ad['creative']['asset_feed_spec'] = parent['asset_feed_spec']
                ad['creative']['object_story_spec'] = parent['object_story_spec']
                ad['creative']['instagram_user_id'] = parent.get('instagram_user_id')
    source = {'campaign': raw['campaign'], 'adset': sets[0], 'ads': ads, 'ad_schedule_fields_verified': True}
    if inherited_destination_request(request):
        validate_inherited_source(request, profile, source)
    if raw['campaign'].get('status') in {'DELETED', 'ARCHIVED'}:
        raise RouteBlocked('reference campaign is terminal')
    source_video_ids = sorted({vid for ad in ads for vid in video_slots({**ad['creative'], 'object_story_spec': _story(ad)}).values()})
    source['video_metadata'] = {}
    for offset in range(0, len(source_video_ids), 50):
        group = source_video_ids[offset:offset+50]
        source['video_metadata'].update(_batch(common, token, [{'name': vid, 'path': vid, 'params': {'fields': 'id,title,length,status'}} for vid in group]))
    number = reconcile_number(request, inventory, common, token)
    pages = {str(_story(x)['page_id']) for x in ads}
    if len(pages) != 1:
        raise RouteBlocked('source uses multiple Pages')
    source_page_id = next(iter(pages))
    # A new campaign uses the approved target identity; a read-only reference
    # does not implicitly move its advertiser Page to another account.
    page_id = str(request.get('target_page_id') or profile['page_id']) if reference else source_page_id
    compiler_config = copy.deepcopy(config['accounts'][account_id()])
    if CURRENT_PROFILE.get():
        # A sampled Page is an observation, not an exclusive site/account binding.
        compiler_profile = copy.deepcopy(profile)
        compiler_profile['page_id'] = page_id
        links = []
        alternate_host = False
        allow_inherited_link = inherited_link_policy(request, profile)
        for ad in ads:
            for link in source_links(ad.get('creative') or {}, _story(ad)):
                from .shein_reference import validate_destination
                validate_destination(link)
                approved_source = reference or compiler_profile
                if urlparse(link).hostname != urlparse(approved_source['destination_base']).hostname:
                    if not allow_inherited_link or reference:
                        raise RouteBlocked('source destination does not match approved account site')
                    alternate_host = True
                links.append(link.split('?')[0])
        if len(set(links)) != 1:
            raise RouteBlocked('source uses multiple unresolved destination bases')
        if reference:
            reference = copy.deepcopy(reference)
            reference.update(page_id=source_page_id, destination_base=links[0])
            compiler_config['shein_reference_profile'] = reference
            from .shein_reference import require_binding
            require_binding(request, source, compiler_profile, reference)
            if int(compiler_profile['reference_target_token'].split('c')[-1]) != number:
                raise RouteBlocked('literal target tracking does not match next free slot')
        else:
            compiler_profile['destination_base'] = links[0]
            standing_base = (profile.get('inherited_destination_pure_clone_policy') or {}).get('destination_base')
            if allow_inherited_link and (profile.get('inherited_destination_request_policy') is not None
                                         or not standing_base or links[0] == standing_base):
                from .shein_naming import quiz_version
                inherited_link_fallback = alternate_host
                try:
                    quiz_version(links[0], compiler_config.get('shein_naming') or {})
                except ValueError:
                    inherited_link_fallback = True
                compiler_config['shein_verified_inherited_link'] = inherited_link_fallback
        compiler_config['shein_profile'] = compiler_profile
    gate_queries = [
        {'name': 'page', 'path': page_id, 'params': {'fields': 'id,name,access_token'}},
        {'name': 'assignment', 'path': page_id + '/assigned_users', 'params': {'business': BUSINESS_ID, 'fields': 'id,name,tasks', 'limit': 100}},
        {'name': 'pixels', 'path': 'act_' + account_id() + '/adspixels', 'params': {'fields': 'id,name', 'limit': 100}}]
    if reference:
        gate_queries.extend([
            {'name': 'reference_page', 'path': source_page_id, 'params': {'fields': 'id,name'}},
            {'name': 'reference_assignment', 'path': source_page_id + '/assigned_users', 'params': {'business': BUSINESS_ID, 'fields': 'id,tasks', 'limit': 100}},
            {'name': 'reference_pixels', 'path': 'act_' + reference['account_id'] + '/adspixels', 'params': {'fields': 'id,name', 'limit': 100}}])
    gate = _batch(common, token, gate_queries)
    page_token = gate['page'].pop('access_token', None)
    if gate['page'].get('id') != page_id or not page_token:
        raise RouteBlocked('Page read identity unavailable')
    if not any(str(x.get('id')) == SYSTEM_USER_ID and 'ADVERTISE' in x.get('tasks', []) for x in _complete_edge(gate['assignment'])):
        raise RouteBlocked('Page ADVERTISE assignment missing')
    pixel = sets[0]['promoted_object']['pixel_id']
    if not any(str(x.get('id')) == str(pixel) for x in _complete_edge(gate['pixels'])):
        raise RouteBlocked('source pixel not associated with account')
    if reference:
        if (gate['reference_page'].get('id') != source_page_id
                or not any(str(x.get('id')) == SYSTEM_USER_ID and 'ADVERTISE' in x.get('tasks', []) for x in _complete_edge(gate['reference_assignment']))
                or not any(str(x.get('id')) == str(pixel) for x in _complete_edge(gate['reference_pixels']))):
            raise RouteBlocked('reference Page/pixel access unconfirmed')
        identities = {str(x['creative'].get('instagram_user_id') or _story(x).get('instagram_user_id') or '') for x in ads}
        if len(identities) != 1:
            raise RouteBlocked('reference Instagram identity is ambiguous')
        if page_id == source_page_id:
            compiler_config['shein_profile']['instagram_user_id'] = next(iter(identities)) or None
        else:
            identity = _batch(common, page_token, [{'name': 'target_instagram', 'path': page_id,
                'params': {'fields': 'id,instagram_business_account'}}])['target_instagram']
            if identity.get('id') != page_id:
                raise RouteBlocked('target Page Instagram read identity mismatch')
            compiler_config['shein_profile']['instagram_user_id'] = (identity.get('instagram_business_account') or {}).get('id')
    compiled_request = resolve_intent(request, source)
    if reference_only or source_only:
        if reference_only and not reference:
            raise RouteBlocked('reference preflight requires explicit cross-account origin')
        return {'source': source, 'account': a, 'reference_account': pre.get('reference_account'),
                'prerequisites': gate, 'number': number, 'page_id': page_id,
                'compiler_config': compiler_config, 'resolved_request': compiled_request,
                'campaign_writes': 0, 'media_uploads': 0, 'inventory_reservations': 0}, page_token
    if request.get('mode', 'pure_clone') != 'pure_clone':
        from .shein_media_handoff import load_ready_assets
        compiled_request['_resolved_assets'] = load_ready_assets(request, profile, BASE, common, token)
    draft = build_manifest(compiled_request, source, number, compiler_config)
    manifest, target_manifest, barrier = seal_creation_pair(draft, config, MediaRegistry(BASE / 'data/ares/meta-ads/engine-v3/media-registry.json'))
    return {'source': source, 'account': a, 'prerequisites': gate, 'number': number,
            'page_id': page_id, 'manifest': manifest,
            'target_manifest': target_manifest, 'batch_barrier': barrier,
            'new_media_assets': compiled_request.get('_resolved_assets', []), 'resolved_request': compiled_request}, page_token


def _engine_tree(config, request_id, campaign_id):
    path = Path(config['audit_root']) / (request_id + '.json')
    if not path.exists(): return None
    audit = json.loads(path.read_text())
    finished = audit.get('finished_at')
    if not finished or not 0 <= (datetime.now(timezone.utc) - aware_time(finished)).total_seconds() <= 15:
        return None
    for lane in (audit.get('lanes') or {}).values():
        for record in lane.get('bundles') or []:
            ids = record.get('campaign_ids') or []
            if campaign_id not in ids or record.get('status') != 'COMPLETE': continue
            suffix = '_' + str(ids.index(campaign_id) + 1)
            rows = {r['name']: r['body'] for r in record.get('readback_results') or [] if r['code'] == 200}
            keys = ['campaign', 'adsets', 'ads']
            if all('readback_' + k + suffix in rows for k in keys):
                return {k: rows['readback_' + k + suffix] for k in keys}
    return None


def _readback(common, token, campaign_id):
    live = _batch(common, token, [
        {'name': 'campaign', 'path': campaign_id, 'params': {'fields': 'id,account_id,name,status,effective_status,daily_budget,bid_strategy,start_time'}},
        {'name': 'adsets', 'path': campaign_id + '/adsets', 'params': {'fields': 'id,name,bid_amount,bid_constraints,bid_strategy,status,start_time,targeting,attribution_spec,promoted_object,billing_event,optimization_goal,is_dynamic_creative', 'limit': 50}},
        {'name': 'ads', 'path': campaign_id + '/ads', 'params': {'fields': 'id,name,status,adset_id,source_ad_id,issues_info,creative{id,object_story_id,effective_object_story_id,object_story_spec,asset_feed_spec,instagram_user_id,contextual_multi_ads,media_sourcing_spec,url_tags,degrees_of_freedom_spec}', 'limit': 50}}])
    for key in ['adsets', 'ads']:
        _complete_edge(live[key])
    return live


def apply_request_defaults(request, operation):
    resolved = copy.deepcopy(request)
    policy = operation.get('request_defaults') or {}
    needs_status = 'status' not in resolved
    needs_budget = (policy.get('reference_budget_default') == 'INHERIT_FOR_PURE_CLONE'
                    and resolved.get('source_number') and resolved.get('mode', 'pure_clone') == 'pure_clone'
                    and 'budget_usd' not in resolved and 'budget_from_reference' not in resolved)
    needs_schedule = (policy.get('default_start') == 'NEXT_LOCAL_DAY_MIDNIGHT'
                      and 'start_time' not in resolved and resolved.get('start_now') is not True
                      and 'start_next_midnight' not in resolved)
    if needs_status or needs_budget or needs_schedule:
        if (operation.get('operation_id') != 'SHEIN-US-DIRECT' or policy.get('final_status') != 'ACTIVE'
                or policy.get('authority') != RODOLFO_ID or policy.get('scope') != 'new_creation_requests_only'):
            raise RouteBlocked('approved SHEIN request-default policy unavailable')
    if needs_status: resolved['status'] = 'ACTIVE'
    if needs_budget: resolved['budget_from_reference'] = True
    if needs_schedule: resolved['start_next_midnight'] = True
    return resolved


def run_request(request: dict[str, Any], *, confirm_execute: bool = False, reference_only=False) -> dict[str, Any]:
    from .shein_channel_authority import CACHE
    marker = CACHE.set({})
    try:
        from .reviewed_copy_omissions import review_context
        with review_context(request):
            return _run_request_scoped(request, confirm_execute=confirm_execute, reference_only=reference_only)
    finally:
        CACHE.reset(marker)


def _run_request_scoped(request: dict[str, Any], *, confirm_execute: bool = False, reference_only=False) -> dict[str, Any]:
    from .shein_manual_takeover import deny_replay
    from .shein_prewrite_amendment import require_request
    deny_replay(BASE, request['request_id'])
    require_request(BASE, request)
    request = copy.deepcopy(request)
    if request.get('start_now') is True and 'start_time' in request:
        raise RouteBlocked('choose explicit NOW or an exact scheduled time, not both')
    if request.get('start_next_midnight') is True and ('start_time' in request or request.get('start_now') is True):
        raise RouteBlocked('default midnight cannot override explicit NOW or scheduled time')
    if request.get('budget_from_reference') is True and 'budget_usd' in request:
        raise RouteBlocked('choose source budget or an exact budget, not both')
    if set(request) - REQUEST_FIELDS:
        raise RouteBlocked('unknown request field')
    row = lookup_account(request.get('account', ''))
    path = BASE / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT-profiles.json'
    if path.exists():
        profile = copy.deepcopy(json.loads(path.read_text())['profiles'][row['account_id']])
        from .shein_general import authorize
        operation = json.loads((BASE / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json').read_text())
        profile['channel_authorization_policy'] = operation.get('channel_authorization_policy') or {}
        profile['inherited_destination_pure_clone_policy'] = (
            (operation.get('inherited_destination_pure_clone_by_account') or {}).get(row['account_id'])
            or operation.get('inherited_destination_pure_clone_policy') or {})
        profile['inherited_destination_request_policy'] = (operation.get('inherited_destination_pure_clone_by_request') or {}).get(request['request_id'])
        profile['expired_schedule_policy'] = (operation.get('request_defaults') or {}).get('expired_explicit_start_policy') or {}
        authorize(request, profile)
        request = apply_request_defaults(request, operation)
        if request.get('source_account'):
            from .shein_reference import configure
            profiles = json.loads(path.read_text())['profiles']
            profile, reference = configure(request, profile, profiles, operation, lookup_account)
            profile['reference_profile'] = reference
        if request.get('mode') == 'from_zero_prestaged' and not request.get('source_number'):
            if not profile.get('reference_campaign_number'):
                raise RouteBlocked('empty account requires an approved same-account creation specification')
            request['source_number'] = profile['reference_campaign_number']
    else:
        raise RouteBlocked('canonical account profile source unavailable for every requester')
    marker = CURRENT_PROFILE.set(profile)
    try:
        return _run_bound_request(request, confirm_execute=confirm_execute, reference_only=reference_only)
    finally:
        CURRENT_PROFILE.reset(marker)


def inherited_destination_request(request):
    """Explicit same-account source selection supplies the Meta field by reference.

    A profile alone, an implicit from-zero template, or a site operation does not.
    Live source binding must still pass before assets are prepared or reserved.
    """
    return (not request.get('source_account') and not request.get('website_url')
            and request.get('mode', 'pure_clone') in {'pure_clone', 'clone_prestaged'}
            and re.fullmatch(r'[1-9][0-9]*', str(request.get('source_number') or '')) is not None)


def inherited_link_policy(request, profile):
    """Narrow standing authority for the exact intake; not a site grant."""
    scoped = profile.get('inherited_destination_request_policy')
    p = scoped if scoped is not None else (profile.get('inherited_destination_pure_clone_policy') or {})
    thread = request.get('source_thread_id')
    parent = request.get('source_channel_id')
    return (p.get('enabled') is True and p.get('approved_by') == RODOLFO_ID
            and p.get('non_verified_quiz_naming_label') == 'LINK'
            and bool(p.get('source_message_id') and thread and parent and profile.get('account_id'))
            and p.get('account_id') == profile['account_id']
            and p.get('parent_channel_id') == parent == profile.get('channel_id')
            and p.get('thread_id') == thread
            and inherited_destination_request(request)
            and request.get('mode', 'pure_clone') == 'pure_clone'
            and 'target_quiz_version' not in request and request.get('preserve_posts') is not True
            and (scoped is None or (p.get('request_id') == request.get('request_id')
                and p.get('request_message_id') == request.get('source_message_id')
                and p.get('requester_id') == request.get('authorized_by')
                and str(p.get('source_number')) == str(request.get('source_number'))
                and bool(p.get('source_campaign_id') and p.get('destination_base')))))


def validate_inherited_source(request, profile, source):
    from .shein_general import authorize
    from .shein_reference import validate_destination
    authorize(request, profile)
    campaign = source['campaign']; adset = source['adset']; ads = source['ads']
    number = re.match(r'^([0-9]+)\s*-', str(campaign.get('name') or ''))
    if (not inherited_destination_request(request)
            or request.get('account') not in {profile['account_id'], profile['account_name']}
            or campaign.get('account_id') != profile['account_id'] or not campaign.get('id')
            or not number or int(number[1]) != int(request['source_number'])
            or not adset.get('id') or not ads):
        raise RouteBlocked('inherited destination requires exact same-account live source')
    if (campaign.get('objective') != 'OUTCOME_SALES'
            or adset.get('optimization_goal') != 'OFFSITE_CONVERSIONS'
            or adset.get('promoted_object', {}).get('custom_event_type') != 'ADD_TO_WISHLIST'):
        raise RouteBlocked('source fixed SHEIN event mismatch')
    host = validate_destination(profile['destination_base']).hostname
    token = re.search(r'\((' + re.escape(profile['tracking_prefix']) + r'c([0-9]+))\)', campaign['name'])
    if not token or int(token[2]) != int(request['source_number']) or token[1] + 'g01' not in adset['name']:
        raise RouteBlocked('source literal tracking/number mismatch')
    bases = set()
    for ad in ads:
        creative = ad.get('creative') or {}; story = _story(ad)
        if (ad.get('adset_id') != adset['id'] or not story.get('page_id')
                or not str(creative.get('effective_object_story_id') or '').startswith(str(story['page_id']) + '_')):
            raise RouteBlocked('source Page/adset/post lineage mismatch')
        links = source_links(creative, story)
        if not links:
            raise RouteBlocked('source campaign destination unavailable')
        for link in links:
            parsed = validate_destination(link)
            if parsed.hostname != host and not inherited_link_policy(request, profile):
                raise RouteBlocked('source destination does not match account reference')
            params = dict(parse_qsl(parsed.query)); params.update(dict(parse_qsl(creative.get('url_tags') or '')))
            if (params.get('utm_medium') != profile['utm_medium'] or params.get('utm_campaign') != token[1]
                    or params.get('utm_adgroup') != token[1] + 'g01'):
                raise RouteBlocked('source effective tracking mismatch')
            bases.add(link.split('?')[0])
    if len(bases) != 1:
        raise RouteBlocked('source uses multiple unresolved destination bases')
    scoped = profile.get('inherited_destination_request_policy')
    standing_base = (profile.get('inherited_destination_pure_clone_policy') or {}).get('destination_base')
    if scoped is None and standing_base and any(validate_destination(base).hostname != host for base in bases):
        if bases != {standing_base}:
            raise RouteBlocked('source destination outside standing literal alternate base')
    if scoped is not None and (not inherited_link_policy(request, profile)
            or campaign['id'] != scoped['source_campaign_id']
            or bases != {scoped['destination_base']}):
        raise RouteBlocked('source or destination differs from request-scoped approval')


def preflight_inherited_destination(request, profile, config, common, token):
    """Read-only source/account/Page/pixel gates, before any asset side effect."""
    if not inherited_destination_request(request):
        return None
    from .shein_general import authorize
    from .shein_channel_authority import CACHE
    # Share one fresh authority proof within this serial preflight only. Direct
    # prepare-media callers do not necessarily have run_request's cache context.
    auth_marker = CACHE.set(CACHE.get() if CACHE.get() is not None else {})
    marker = CURRENT_PROFILE.set(profile)
    try:
        authorize(request, profile, force=True)
        validate_request_destinations(request, profile)
        prepared, _ = _prepare(request, config, ReadOnlyClient(common), token, source_only=True)
        return prepared
    finally:
        CURRENT_PROFILE.reset(marker)
        CACHE.reset(auth_marker)


def validate_request_destinations(request, profile):
    # Rodolfo 1571230350749859881: an explicit Meta URL is data, not a site target.
    if request.get('source_account') and request.get('website_url'):
        from .shein_reference import validate_destination
        validate_destination(request['website_url'])
        return
    if inherited_destination_request(request):
        from .shein_general import authorize
        from .shein_reference import validate_destination
        authorize(request, profile)
        if request.get('account') not in {profile.get('account_id'), profile.get('account_name')}:
            raise RouteBlocked('inherited destination account binding mismatch')
        validate_destination(profile.get('destination_base'))
        return  # Admission only; _prepare validates the live selected source.
    import subprocess
    destination = profile.get('destination_base')
    if profile and not destination:
        raise RouteBlocked('account has no approved destination/reference; onboarding prerequisite, not requester restriction')
    scope = subprocess.run(['python3', str(BASE / 'scripts/mgs-domain-scope.py'), 'check', '--agent', 'ares', destination or 'yolokfx.com'],
                           capture_output=True, text=True, timeout=20)
    if scope.returncode != 0:
        raise RouteBlocked('operational domain scope rejected')


def _run_bound_request(request: dict[str, Any], *, confirm_execute: bool = False, reference_only=False) -> dict[str, Any]:
    from .shein_manual_takeover import deny_replay
    from .shein_prewrite_amendment import require_request
    deny_replay(BASE, request['request_id'])
    require_request(BASE, request)
    import subprocess
    validate_request(request)
    catalog_account = lookup_account(request['account'])
    if catalog_account.get('account_id') != account_id():
        raise RouteBlocked('single-clone account catalog binding mismatch')
    started = time.perf_counter()
    started_at = datetime.now(timezone.utc)
    received, timing_basis = request_clock(request)
    if received and received > started_at:
        raise RouteBlocked('request receipt timestamp is in the future')
    validate_request_destinations(request, CURRENT_PROFILE.get() or {})
    auth = json.loads((BASE / 'data/authorized-users.json').read_text())
    if request['authorized_by'] not in auth['agents']['ares']['authorized_user_discord_ids']:
        if not (CURRENT_PROFILE.get() or {}).get('channel_authorization_policy', {}).get('enabled'):
            raise RouteBlocked('canonical requester authorization absent')
        from .shein_general import authorize
        authorize(request, CURRENT_PROFILE.get())
    config = json.loads((BASE / 'data/ares/meta-ads/engine-v3/config.json').read_text())
    if confirm_execute:
        from .preview_renderer import validate_runtime
        validate_runtime(config.get('shein_media_qa') or {})
    registered = config.get('accounts', {}).get(account_id()) or {}
    runtime = registered.get('single_clone_runtime') or {}
    if runtime.get('enabled') is not True or registered.get('alias') != account_alias():
        raise RouteBlocked('single-clone runtime registration disabled or mismatched')
    operation = json.loads((BASE / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json').read_text())
    if operation.get('operation_id') != 'SHEIN-US-DIRECT':
        raise RouteBlocked('operation contract mismatch')
    rid = request['request_id']
    if reference_only:
        if confirm_execute:
            raise RouteBlocked('reference preflight never accepts execute confirmation')
        common_module = _load_common()
        token, _ = common_module.get_token_from_1password(registered['token_item'])
        common = ReadOnlyClient(common_module)
        prepared, _ = _prepare(request, config, common, token, reference_only=True)
        return {'status': 'REFERENCE_PREFLIGHT_OK', 'request_id': rid,
                'account_id': account_id(), 'source_account_id': prepared['source']['campaign']['account_id'],
                'source_campaign_id': prepared['source']['campaign']['id'], 'number': prepared['number'],
                'budget_usd': prepared['resolved_request']['budget_usd'], 'target_page_id': prepared['page_id'],
                'pixel_id': prepared['source']['adset']['promoted_object']['pixel_id'],
                'read_http_requests': common.http_requests, 'logical_gets': common.logical_gets,
                'campaign_writes': 0, 'media_uploads': 0, 'inventory_reservations': 0,
                'serving_verified': False, 'source_mutations': 0}
    state_dir = BASE / 'data/ares/meta-ads/state/shein-campaigns/single-clone' / rid
    state_dir.mkdir(parents=True, exist_ok=True)
    state_path = state_dir / 'state.json'
    lock_path = state_dir.parent / ('account-' + account_id() + '.lock')
    with lock_path.open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RouteBlocked('single-clone account already has an in-flight request') from exc
        old = json.loads(state_path.read_text()) if state_path.exists() else None
        if old and old.get('request') != request:
            raise RouteBlocked('request_id reused with different immutable parameters')
        common_module = _load_common()
        token, _ = common_module.get_token_from_1password(registered['token_item'])
        common = ReadOnlyClient(common_module)
        if old and old.get('phase') in {'COMPLETE_PAUSED', 'COMPLETE_FUTURE_ACTIVE'} and old.get('summary'):
            ids = (old.get('engine_result') or {}).get('campaign_ids') or []
            if not ids: raise RouteBlocked('terminal request lacks confirmed campaign IDs')
            trees = [_readback(common, token, cid) for cid in ids]
            return {**old['summary'], 'idempotent_replay': True, 'new_meta_writes': 0,
                    'current_platform_statuses': [tree['campaign']['status'] for tree in trees]}
        state = old
        page_token = None
        resume_phases = {'ENGINE_PENDING', 'RECOVERY_PENDING', 'POSTPROCESS_PENDING', 'COMPLETE_PAUSED', 'COMPLETE_FUTURE_ACTIVE', 'ACTIVATION_PENDING', 'ACTIVATION_DEFERRED', 'GLOBAL_QA_COMPLETE'}
        if state and state.get('phase') == 'PREPARED' and not state.get('prewrite_amendment_pending'):
            prepared_at = state.get('prepared_at') or state['manifest'].get('created_at')
            age = (started_at - aware_time(prepared_at)).total_seconds() if prepared_at else float('inf')
            if 0 <= age <= int((config.get('shein_media_qa') or {}).get('source_snapshot_ttl_seconds', 120)):
                from .shein_schedule import elapsed_start_is_immediate
                # PREPARED is pre-write; expire only an unexecuted scheduled snapshot.
                # Existing ENGINE/RECOVERY states keep their original manifests/IDs.
                already_immediate = all(c.get('start_intent') == 'IMMEDIATE' for c in state['manifest']['campaigns'])
                schedule_preflight_ready = (state['source'].get('ad_schedule_fields_verified') is True
                                            or not (state.get('resolved_request') or request).get('start_now'))
                if schedule_preflight_ready and (already_immediate or not elapsed_start_is_immediate(request, CURRENT_PROFILE.get() or {}, now=started_at)):
                    resume_phases.add('PREPARED')
        if not state or state.get('phase') not in resume_phases:
            if request.get('start_now') is not True and request.get('start_next_midnight') is not True and aware_time(request['start_time']) <= started_at:
                from .shein_schedule import elapsed_start_is_immediate
                if not elapsed_start_is_immediate(request, CURRENT_PROFILE.get() or {}, now=started_at):
                    raise RouteBlocked('requested schedule is outside the approved elapsed-same-day policy')
            prepared, page_token = _prepare(request, config, common, token)
            original_clock = (old or {}).get('execution_started_at') or (received or started_at).isoformat()
            state = {'schema_version': 1, 'request': request, 'phase': 'PREPARED', 'prepared_at': started_at.isoformat(), 'execution_started_at': original_clock, **prepared}
            atomic_json(state_path, state)
            atomic_json(state_dir / 'manifest-sealed.json', state['manifest'])
        resolved_request = state.get('resolved_request') or request
        # Trusted account-scoped source API snapshot, never user-supplied data.
        config['source_bid_strategies'] = {state['source']['campaign']['id']: state['source']['campaign']['bid_strategy']}
        manifest = Manifest.from_dict(state['manifest'])
        validate_account_policy(manifest, config)
        dry_engine = CampaignEngine(config, transport_factory=lambda account: FakeBatchTransport(account))
        plan = dry_engine.dry_run(manifest)
        timings: dict[str, Any] = {'preparation_ms': round((time.perf_counter() - started) * 1000, 3)}
        if not confirm_execute:
            # A dry-run never enters execute, including when inspecting a resumable request.
            return {'status': 'DRY_RUN_OK', 'request_id': rid, 'account_id': account_id(),
                    'source_campaign_id': state['source']['campaign']['id'], 'number': state['number'],
                    'name': manifest.campaigns[0].name, 'budget_usd': budget_minor(resolved_request['budget_usd']) / 100,
                    'start_time': manifest.campaigns[0].start_time, 'delivery_status': request['status'],
                    'plan': plan['plan'], 'timings': timings, 'campaign_writes': 0,
                    'effective_payload_recovery': plan['effective_payload_recovery'],
                    'creation_status': manifest.campaigns[0].status, 'batch_qa_before_activation': bool(state.get('batch_barrier')),
                    'read_http_requests': common.http_requests, 'logical_gets': common.logical_gets}
        # Seal request-scoped authority before the first engine call; crashes resume this exact manifest.
        try:
            from .shein_general import authorize
            authorize(request, CURRENT_PROFILE.get() or {}, force=True)
            if not state.get('engine_result'):
                if state['phase'] == 'PREPARED':
                    http, inventory, _ = common.graph_get('act_' + account_id() + '/campaigns', token,
                                                          {'fields': 'id,name,status', 'limit': 500})
                    if http != 200:
                        raise RouteBlocked('final slot reconciliation failed')
                    rows = _complete_edge(inventory)
                    if reconcile_number(request, rows, common, token) != state['number'] or any(x.get('name') == manifest.campaigns[0].name and x.get('status') != 'DELETED' for x in rows):
                        raise RouteBlocked('target sequential slot changed before write; prepare same request again')
                state['phase'] = 'ENGINE_PENDING'
                atomic_json(state_path, state)
                secret = os.environ.get('ARES_META_APP_SECRET')
                if config.get('require_appsecret_proof') is True and not secret:
                    raise RouteBlocked('required corporate app proof unavailable')
                engine = CampaignEngine(config, transport_factory=lambda account: GraphBatchTransport(
                    account, manifest.graph_version, token, app_secret=secret))
                tick = time.perf_counter()
                result = engine.execute(manifest)
                timings['engine_ms'] = round((time.perf_counter() - tick) * 1000, 3)
                state['engine_result'] = result
                if result.get('status') == 'PARTIAL_DEFERRED_QUOTA':
                    state.pop('engine_result', None)
                    state['phase'] = 'RECOVERY_PENDING'
                    atomic_json(state_path, state)
                    return {'status': 'RECOVERY_PENDING', 'request_id': rid, 'retry_after_seconds': result.get('retry_after_seconds'),
                            'campaign_ids': result.get('campaign_ids'), 'timings': timings}
                if result.get('status') not in {'COMPLETE_PAUSED', 'COMPLETE_FUTURE_ACTIVE'} or len(result.get('campaign_ids') or []) != len(manifest.campaigns):
                    state.pop('engine_result', None)
                    raise RouteBlocked('engine did not reach one complete campaign in requested delivery state')
                state['phase'] = 'POSTPROCESS_PENDING'
                atomic_json(state_path, state)
            tick = time.perf_counter()
            verified_campaigns = []; warnings = []; posts = []; all_live = []
            activation_needed = bool(state.get('batch_barrier')) and state['request']['status'] == 'ACTIVE'
            if activation_needed and state.get('qa_proof'):
                all_live = copy.deepcopy(state['qa_proof']['trees'])
                warnings = state.get('qa_warnings', [])
            else:
                for index, cid in enumerate(state['engine_result']['campaign_ids']):
                    if (len(manifest.campaigns) == 1 and manifest.campaigns[index].reference
                            and manifest.campaigns[index].mode == 'from_zero_prestaged'
                            and manifest.campaigns[index].status == 'PAUSED'
                            and not state.get('staging_children_paused')):
                        from .activation import ensure_staging_paused
                        staging_engine = CampaignEngine(config, transport_factory=lambda account: GraphBatchTransport(
                            account, manifest.graph_version, token, app_secret=os.environ.get('ARES_META_APP_SECRET')))
                        live_one = ensure_staging_paused(staging_engine, manifest, cid)
                        state['staging_children_paused'] = True
                        atomic_json(state_path,state)
                    else:
                        from .shein_reviewed_targeting import active_context
                        # The sealed copy receipt predates the targeting repair.
                        # A reviewed exception must always exercise fresh live QA.
                        live_one = (_readback(common, token, cid) if active_context() is not None
                                    else _engine_tree(config, rid, cid) or _readback(common, token, cid))
                    one_payload = {**state['manifest'], 'campaigns': [state['manifest']['campaigns'][index]]}
                    warnings.extend(verify_readback(one_payload, state['source'], live_one))
                    from .shein_qa import verify_media, proof_covers
                    media_proof = (state.get('media_qa') or {}).get(cid) or {}
                    if not proof_covers(media_proof, live_one):
                        media_proof = verify_media(common, token, live_one, one_payload['campaigns'][0], state['source'], config.get('shein_media_qa') or {})
                    state.setdefault('media_qa', {})[cid] = media_proof
                    atomic_json(state_path, state)
                    all_live.append(live_one)
            for live_one in all_live:
                posts.extend(x['creative']['effective_object_story_id'] for x in live_one['ads']['data'])
                verified_campaigns.append({'campaign_id': live_one['campaign']['id'], 'name': live_one['campaign']['name'], 'ads': len(live_one['ads']['data'])})
            cid = state['engine_result']['campaign_ids'][0]; live = all_live[0]
            if state.get('media_postprocess_complete'):
                social = state.get('creation_social', [])
            elif state['manifest']['execution_mode'] == 'pure_clone':
                preserved_posts = [a['creative_payload']['object_story_id'] for c in state['manifest']['campaigns'] for a in c['ads'] if a['creative_payload'].get('object_story_id')]
                social = read_social(common, token, state['page_id'], preserved_posts, page_token=page_token) if preserved_posts else []
            else:
                from .shein_media_handoff import finalize_ready_assets
                for index, live_one in enumerate(all_live):
                    shell = state['manifest']['campaigns'][index]; selected_ids = {s['media']['asset_id'] for s in shell['ads']}
                    partial = {**state, 'manifest': {**state['manifest'], 'campaigns': [shell]},
                               'new_media_assets': [a for a in state['new_media_assets'] if a['asset_id'] in selected_ids]}
                    finalize_ready_assets(partial, live_one, BASE, common, token)
                social = []
            state.update(media_postprocess_complete=True, creation_social=social)
            atomic_json(state_path, state)
            terminal_result = state['engine_result']
            if activation_needed:
                target_manifest = Manifest.from_dict(state['target_manifest'])
                if not state.get('qa_proof'):
                    state['qa_proof'] = {'verified': True, 'request_id': rid, 'creation_digest': manifest.digest,
                                         'target_digest': target_manifest.digest, 'trees': copy.deepcopy(all_live), 'media_qa': copy.deepcopy(state.get('media_qa') or {}), 'execution_started_at': state.get('execution_started_at') or state.get('prepared_at')}
                    state['qa_warnings'] = warnings
                    state['phase'] = 'GLOBAL_QA_COMPLETE'
                    atomic_json(state_path, state)
                state['phase'] = 'ACTIVATION_PENDING'
                atomic_json(state_path, state)
                secret = os.environ.get('ARES_META_APP_SECRET')
                if config.get('require_appsecret_proof') is True and not secret:
                    raise RouteBlocked('required corporate app proof unavailable')
                activation_engine = CampaignEngine(config, transport_factory=lambda account: GraphBatchTransport(
                    account, manifest.graph_version, token, app_secret=secret))
                authorize(request, CURRENT_PROFILE.get() or {}, force=True)
                terminal_result = activation_engine.activate_verified(target_manifest, manifest, state['qa_proof'])
                state['activation_result'] = terminal_result
                if terminal_result.get('status') in {'ACTIVATION_DEFERRED', 'E2E_TARGET_EXCEEDED'}:
                    state['phase'] = 'ACTIVATION_DEFERRED'
                    atomic_json(state_path, state)
                    return terminal_result
                all_live = []
                for index, activated_id in enumerate(terminal_result['campaign_ids']):
                    activation_trees = terminal_result.get('trees') or []
                    activated = next((t for t in activation_trees if t['campaign']['id'] == activated_id), None) or _readback(common, token, activated_id)
                    verify_readback({**state['target_manifest'], 'campaigns': [state['target_manifest']['campaigns'][index]]}, state['source'], activated)
                    all_live.append(activated)
                live = all_live[0]
            budget_rows = _batch(common, token, [{'name': 'budgets', 'path': 'act_' + account_id() + '/campaigns', 'params': {'fields': 'id,status,daily_budget', 'limit': 500}}])['budgets']
            _complete_edge(budget_rows)
            timings['postprocess_ms'] = round((time.perf_counter() - tick) * 1000, 3)
            finished_at = datetime.now(timezone.utc)
            timings['runner_total_ms'] = round((time.perf_counter() - started) * 1000, 3)
            original_clock = aware_time(state.get('execution_started_at') or state.get('prepared_at') or started_at.isoformat())
            timings['original_request_e2e_ms'] = round((finished_at - original_clock).total_seconds() * 1000, 3)
            sla = config.get('shein_execution_sla') or {}
            if sla.get('enabled') is True and len(manifest.campaigns) == int(sla.get('quantity', 1)):
                timings['e2e_target_seconds'] = int(sla['target_seconds'])
                timings['e2e_target_met'] = timings['original_request_e2e_ms'] <= int(sla['target_seconds']) * 1000
            timings['request_to_readback_ms'] = round((finished_at - received).total_seconds() * 1000, 3) if received else None
            summary = {'status': terminal_result['status'], 'request_id': rid, 'account_id': account_id(), 'number': state['number'],
                'campaign_id': cid, 'name': live['campaign']['name'], 'source_campaign_id': state['source']['campaign']['id'],
                'budget_usd': budget_minor(resolved_request['budget_usd']) / 100, 'start_time': live['campaign']['start_time'],
                'ads': sum(c['ads'] for c in verified_campaigns), 'campaigns': verified_campaigns, 'posts_preserved': state['manifest']['execution_mode'] == 'pure_clone' and all(a['creative_payload'].get('object_story_id') for c in state['manifest']['campaigns'] for a in c['ads']), 'social': social, 'warnings': warnings,
                'account_active_daily_budget_usd': sum(int(x.get('daily_budget') or 0) for x in budget_rows['data'] if x.get('status') == 'ACTIVE') / 100,
                'request_active_budget_delta_usd': len(verified_campaigns) * budget_minor(resolved_request['budget_usd']) / 100 if request['status'] == 'ACTIVE' else 0, 'timings': timings, 'read_http_requests': common.http_requests,
                'logical_gets': common.logical_gets, 'engine_replayed': bool(state['engine_result'].get('idempotent_replay')),
                'timing_basis': timing_basis}
            state.update(phase=terminal_result['status'], final_readback=all_live, summary=summary, completed_at=finished_at.isoformat())
            state.pop('last_error_type', None)
            atomic_json(state_path, state)
            audit = BASE / 'data/ares/meta-ads/audit/shein/campaigns/single-clone' / (rid + '-final.json')
            atomic_json(audit, state)
            return summary
        except Exception as exc:
            if state.get('phase') in {'ENGINE_PENDING', 'RECOVERY_PENDING', 'POSTPROCESS_PENDING', 'GLOBAL_QA_COMPLETE', 'ACTIVATION_PENDING'}:
                state['phase'] = 'ACTIVATION_PENDING' if state.get('qa_proof') else ('POSTPROCESS_PENDING' if state.get('engine_result') else 'RECOVERY_PENDING')
                state['last_error_type'] = type(exc).__name__
                atomic_json(state_path, state)
            raise


def add_parser(subparsers):
    command = subparsers.add_parser('single-clone', help='One account-scoped PAUSED SHEIN pure clone through Engine v3')
    command.add_argument('--input', type=Path, required=True)
    command.add_argument('--confirm-execute', action='store_true')
    command.add_argument('--dry-run', action='store_true')
    campaign = subparsers.add_parser('campaign', help='Same SHEIN creation/clone pipeline for all canonical managers/accounts')
    campaign.add_argument('--input', type=Path, required=True)
    campaign.add_argument('--confirm-execute', action='store_true')
    campaign.add_argument('--dry-run', action='store_true')
    reference = subparsers.add_parser('reference-preflight', help='Read-only reference/account/Page/pixel checks; no upload, reservation or manifest')
    reference.add_argument('--input', type=Path, required=True)
    reference.add_argument('--dry-run', action='store_true')
    reference.add_argument('--confirm-execute', action='store_true')
    prepare = subparsers.add_parser('prepare-media', help='Verify and reserve explicit manager-folder groups, then canonical account-scoped pre-stage')
    prepare.add_argument('--input', type=Path, required=True)
    prepare.add_argument('--confirm-execute', action='store_true')
    prepare.add_argument('--dry-run', action='store_true')
    lookup = subparsers.add_parser('account-lookup', help='Read canonical exact-name account/manager/channel mapping')
    lookup.add_argument('--account', required=True)
    lookup.add_argument('--manager-code', choices=['G001', 'G002', 'G003', 'G004', 'G005', 'G006'])
    lookup.add_argument('--channel-id')
    page_lookup = subparsers.add_parser('page-lookup', help='Independent BM Page name/ID lookup; no exclusive account/site mapping')
    page_lookup.add_argument('--page', required=True)


def cli_run(args):
    if args.dry_run and args.confirm_execute:
        raise RouteBlocked('dry-run and execute confirmation are mutually exclusive')
    request = json.loads(args.input.read_text())
    if not isinstance(request, dict):
        raise RouteBlocked('request must be a JSON object')
    try:
        # Maintenance-layer contention gate; never alter the sealed Engine manifest.
        if args.confirm_execute and not args.dry_run and args.command != 'reference-preflight':
            from .shein_request_queue import gate
            queued = gate(request, args.command, BASE)
            if queued is not None:
                return queued
        if args.command == 'prepare-media':
            if args.dry_run or not args.confirm_execute:
                raise RouteBlocked('media preparation requires explicit confirmation; no implicit uploads')
            from .shein_grouped_media import prepare
            out = prepare(request)
            return {'status': 'PRESTAGED_GROUPS_READY', 'request_id': out['request_id'], 'assets': len(out['asset_refs']), 'campaigns': len(out['campaign_groups'])}
        return run_request(request, confirm_execute=args.confirm_execute, reference_only=args.command == 'reference-preflight')
    except RouteBlocked as exc:
        if args.confirm_execute and not args.dry_run and args.command != 'reference-preflight':
            from .shein_request_queue import defer_conflict
            queued = defer_conflict(request, args.command, str(exc), BASE)
            if queued is not None:
                return queued
        raise
    except ValueError as exc:
        if args.confirm_execute and not args.dry_run and args.command != 'reference-preflight':
            from .shein_request_queue import defer_conflict
            queued = defer_conflict(request, args.command, str(exc), BASE)
            if queued is not None:
                return queued
        raise RouteBlocked(str(exc)) from exc
    except Exception as exc:
        # Never expose a raw provider exception, URL or credential in the operational CLI.
        raise RouteBlocked('runtime failure; resumable state retained; type=' + type(exc).__name__) from exc
