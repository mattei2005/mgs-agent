"""Structural preview only: never admit, seal, claim a lease or contact Meta."""
from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlsplit

from .creative_media import source_links, video_slots
from .operation_binding import verify_discord_origin
from .schema import ManifestError


def require(condition, message):
    if not condition:
        raise ManifestError(message)


def validate(manifest, binding, policy):
    account = binding['account_id']
    route = policy['accounts'][account].get('pure_clone_read_only')
    require(account == '1481815942722118' and route is True,
            'Eggbev Direct clone preview is not enabled for this account')
    from .eggbev_direct_publication import manifest_admitted
    from .prevalidation import verify_prevalidation
    require((manifest.raw.get('prevalidated') is False and 'prevalidation' not in manifest.raw)
            or (manifest_admitted(manifest) and verify_prevalidation(manifest.raw)),
            'Eggbev Direct clone preview cannot be sealed outside the exact publisher')
    origin = manifest.raw.get('discord_origin')
    verify_discord_origin(origin, policy, binding['thread_id'])
    require(manifest.request_id == 'eggbev-direct-' + origin['message_id'],
            'Eggbev Direct plan must be bound to its original message ID')
    seen = set()
    for c in manifest.campaigns:
        require(c.app_key == binding['app_key'] and c.status == 'PAUSED'
                and c.creative_materialization_route == 'source_definition_two_phase',
                'Eggbev Direct clone preview requires corporate binding and PAUSED source-definition clone')
        require(all(re.fullmatch(r'[1-9][0-9]{14,20}', str(i or '')) for i in (c.source_campaign_id, c.source_adset_id))
                and bool(c.ads) and len({a.source_ad_id for a in c.ads}) == len(c.ads)
                and len({a.name for a in c.ads}) == len(c.ads), 'Eggbev Direct clone preview requires explicit unique source ad slots')
        budget = c.campaign_updates.get('daily_budget')
        require(set(c.campaign_updates) == {'daily_budget'} and isinstance(budget, str)
                and re.fullmatch(r'[1-9][0-9]{0,9}', budget), 'Eggbev Direct clone preview requires exact daily budget in cents')
        require(not c.adset_updates and not c.bid_override and c.start_intent == 'SCHEDULED',
                'Eggbev Direct clone preview cannot override targeting, bid or activation')
        tokens = re.findall(r'\((b01fb03c[0-9]{3,})\)', c.name)
        require(len(tokens) == 1 and tokens[0] not in seen and c.adset_name.count('(' + tokens[0] + 'g01)') == 1
                and not re.search(r'\bpg_[0-9]+\b', f'{c.name} {c.adset_name}', re.I),
                'Eggbev Direct clone preview requires unique account-03 tracking tokens; no BOT pg naming')
        token = tokens[0]; seen.add(token)
        for ad in c.ads:
            require(re.fullmatch(r'[1-9][0-9]{14,20}', str(ad.source_ad_id or '')) and ad.media is None,
                    'Eggbev Direct clone preview requires source lineage without new media')
            creative = ad.creative_payload
            require(creative.get('url_tags') == '', 'Eggbev Direct clone preview keeps tracking in Website URL')
            try:
                links = source_links(creative, creative['object_story_spec'])
                slots = video_slots(creative)
                parsed = [urlsplit(url) for url in links]
            except (KeyError, TypeError, ValueError) as exc:
                raise ManifestError('Eggbev Direct clone preview has incomplete source video or website definition') from exc
            require(len(links) == 1 and bool(slots), 'Eggbev Direct clone preview requires a single website destination and source video')
            p = parsed[0]
            require(p.scheme == 'https' and bool(p.hostname) and p.username is None and p.password is None
                    and p.query.endswith('&placement={{placement}}'), 'Eggbev Direct clone preview requires a literal placement macro on the website link')
            try:
                pairs = parse_qsl(p.query, keep_blank_values=True, strict_parsing=True)
            except ValueError as exc:
                raise ManifestError('Eggbev Direct clone preview has malformed tracking') from exc
            expected = {'utm_source': 'facebook', 'utm_medium': 'g006-s', 'utm_campaign': token,
                        'utm_adgroup': token + 'g01', 'placement': '{{placement}}'}
            require(all([v for k, v in pairs if k == key] == [want] for key, want in expected.items()),
                    'Eggbev Direct clone preview has mismatched or duplicate tracking')