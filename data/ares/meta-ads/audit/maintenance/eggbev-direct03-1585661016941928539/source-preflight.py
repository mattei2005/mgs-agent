#!/usr/bin/env python3
"""GET-only source attestation for the authorized Eggbev Direct 03 recovery.

Readback is not a write authorization, lease release, or activation decision.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit, parse_qsl

ACCOUNT = '1481815942722118'
THREAD = '1580936751915077752'
REQUEST = '1585646022691127400'
SOURCE_APPROVAL = '1585649406491889696'
OWNER = '344196393512075265'
BUSINESS = '155263197283282'
SOURCES = {'120251549495360507': 1, '120251607518140507': 5}
QUIZ = ('eggbev.com', '/quiz/us/cc-v2/')
TRACKING = {'utm_source', 'utm_medium', 'utm_campaign', 'utm_adgroup'}

class PreflightError(ValueError):
    pass

def require(test, message):
    if not test:
        raise PreflightError(message)

def complete(payload):
    require(isinstance(payload.get('data'), list) and not (payload.get('paging') or {}).get('next'), 'Incomplete edge; population not attested')
    return payload['data']

def attest(cid, campaign, sets, ads, read_links):
    require(cid in SOURCES and campaign.get('id') == cid and campaign.get('account_id') == ACCOUNT, 'Source/account mismatch')
    require(campaign.get('objective') == 'OUTCOME_SALES' and len(sets) == 1 and len(ads) == 4, 'Source objective/hierarchy mismatch')
    adset = sets[0]
    pid = adset.get('id'); destination = adset.get('destination_type')
    pixel = adset.get('promoted_object') or {}
    require(pid and adset.get('campaign_id') == cid and destination in {'UNDEFINED','WEBSITE'}, 'Source ad set or destination mismatch')
    require(pixel.get('pixel_id') and pixel.get('custom_event_type') == 'ADD_TO_WISHLIST', 'Source pixel or event mismatch')
    require(len({ad.get('id') for ad in ads}) == len(ads), 'Duplicate source ad')
    page_ids, rows = set(), []
    for ad in ads:
        creative = ad.get('creative') or {}; story = creative.get('object_story_spec') or {}
        require(ad.get('id') and ad.get('campaign_id') == cid and ad.get('adset_id') == pid and creative.get('id') and story.get('page_id'), 'Ad/creative lineage mismatch')
        page_ids.add(story['page_id'])
        links = read_links(creative, story)
        require(bool(links), 'No evidenced website URL')
        for link in links:
            u = urlsplit(link)
            require(u.scheme == 'https' and (u.netloc, u.path) == QUIZ, 'Source quiz URL mismatch')
            query = parse_qsl(u.query, keep_blank_values=True, strict_parsing=True)
            require(all(sum(key == k and bool(value) for key, value in query) == 1 and sum(key == k for key, _ in query) == 1 for k in TRACKING), 'Source tracking missing or duplicated')
        rows.append({'ad_id': ad['id'], 'creative_id': creative['id']})
    require(len(page_ids) == 1, 'Source Page differs by slot')
    return {'campaign_id':cid, 'adset_id':pid, 'copies':SOURCES[cid], 'ads':rows, 'page_id':next(iter(page_ids)), 'pixel_id':pixel['pixel_id'], 'event':pixel['custom_event_type'], 'optimization_goal':adset.get('optimization_goal'), 'bid_strategy':campaign.get('bid_strategy'), 'meta_destination_type':destination, 'verified_quiz_host':QUIZ[0], 'verified_quiz_path':QUIZ[1]}

def main():
    from datetime import datetime, timezone
    from ares_campaign_v3 import cli
    from ares_campaign_v3.creative_media import source_links
    from ares_campaign_v3.operation_binding import EGGBEV_DIRECT, account_binding, read_discord, verify_discord_origin
    cfg=cli.load_json(cli.DEFAULT_CONFIG)
    policy=cfg['operation_accounts'][EGGBEV_DIRECT]
    binding=account_binding(cfg, EGGBEV_DIRECT, ACCOUNT)
    require(binding['thread_id'] == THREAD, 'Wrong Direct binding')
    for message_id in (REQUEST, SOURCE_APPROVAL):
        verify_discord_origin({'thread_id':THREAD,'message_id':message_id}, policy, THREAD)
        msg=read_discord(f'/channels/{THREAD}/messages/{message_id}')
        require((msg.get('author') or {}).get('id') == OWNER, 'Unexpected source approver')
        if message_id == SOURCE_APPROVAL:
            require(all(cid in msg.get('content','') for cid in SOURCES), 'Approved IDs no longer match')
    common=cli.load_common()
    common.configure_account_cache(binding)
    token,_=common.get_token_from_1password(binding['token_item'])
    def get(path, fields, **params):
        code,payload,_=common.graph_get(path,token,{'fields':fields,**params})
        if code != 200:
            err=payload.get('error',{})
            raise PreflightError(f'{path}: HTTP {code}, Meta code {err.get("code")}/{err.get("error_subcode")}')
        return payload
    actor=get('me','id,client_business_id')
    require(actor.get('id') == binding['token_user_id'] and str(actor.get('client_business_id')) == BUSINESS, 'Corporate actor/business mismatch')
    account=get('act_'+ACCOUNT,'id,account_status,currency,timezone_name')
    require(account.get('id') == 'act_'+ACCOUNT and account.get('currency') == 'USD' and account.get('account_status') == 1, 'Account is not the approved active USD account')
    rows=[]
    for cid in SOURCES:
        campaign=get(cid,'id,account_id,status,objective,bid_strategy')
        sets=complete(get(cid+'/adsets','id,campaign_id,destination_type,optimization_goal,promoted_object',limit=25))
        ads=complete(get(cid+'/ads','id,campaign_id,adset_id,creative{id,object_story_spec,asset_feed_spec,url_tags,video_id}',limit=25))
        rows.append(attest(cid,campaign,sets,ads,source_links))
    print(json.dumps({'status':'SOURCES_VERIFIED_READ_ONLY','checked_at':datetime.now(timezone.utc).isoformat(),'request_id':'eggbev-direct-'+REQUEST,'origin_thread_id':THREAD,'account':account,'corporate_actor_verified':True,'sources':rows,'planned_copies':sum(r['copies'] for r in rows),'planned_ads':sum(r['copies']*len(r['ads']) for r in rows),'daily_budget_usd_per_copy':50,'writes_enabled':binding['write_enabled'],'meta_writes':0},indent=2))

if __name__ == '__main__':
    # Support execution from incident scratch without altering the installed engine.
    sys.path.insert(0, str(Path('/root/mgs-agent/scripts')))
    try:
        main()
    except PreflightError as exc:
        raise SystemExit(str(exc)) from None
