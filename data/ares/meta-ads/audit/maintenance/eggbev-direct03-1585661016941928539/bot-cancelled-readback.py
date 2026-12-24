#!/usr/bin/env python3
"""GET-only BOT evidence for the canceled 310–314 lease; never releases it."""
from __future__ import annotations
import hashlib
from importlib import import_module
import json
import sys
from pathlib import Path

ROOT = Path('/root/mgs-agent')
ACCOUNT = '1481815942722118'
REQUEST = 'eggbev03-c212-replacement-1571894746719330377'
OWNER = '344196393512075265'
CANCEL = '1585646022691127400'
THREAD = '1580936751915077752'
PARENTS = {'120251066783590507': '120251066786050507',
           '120251066783560507': '120251066786210507'}

class Blocked(ValueError):
    pass

def check(pred, message):
    if not pred:
        raise Blocked(message)

def rows(payload):
    check(isinstance(payload.get('data'), list) and not (payload.get('paging') or {}).get('next'), 'Incomplete hierarchy: no lease evidence')
    return payload['data']

def attest(get):
    evidence = []
    for cid, sid in PARENTS.items():
        parent = get(cid, 'id,account_id,status,effective_status')
        check(parent.get('id') == cid and parent.get('account_id') == ACCOUNT and parent.get('status') == parent.get('effective_status') == 'PAUSED', 'Campaign hierarchy or state differs; manual reconciliation required')
        sets = rows(get(cid+'/adsets', 'id,campaign_id', limit=25))
        check(len(sets) == 1 and sets[0].get('id') == sid and sets[0].get('campaign_id') == cid, 'Canceled campaign has unexpected ad sets')
        ads = rows(get(sid+'/ads', 'id,adset_id,campaign_id,status,effective_status', limit=25))
        check(not ads, 'Ads exist in the canceled request: preserve IDs and reconcile separately')
        evidence.append({'campaign_id': cid, 'adset_id': sid, 'campaign_status': 'PAUSED', 'ads_count': 0})
    return evidence

def main():
    cli = import_module('ares_campaign_v3.cli')
    route = import_module('ares_campaign_v3.operation_binding')
    cfg = cli.load_json(cli.DEFAULT_CONFIG)
    root = Path(cfg['state_root']).resolve()
    receipt = cli.load_json(root/'operator-suspensions'/f'{REQUEST}-{ACCOUNT}.json')
    lease_path = root/'writer-leases'/f'{ACCOUNT}.json'
    lease = cli.load_json(lease_path)
    check(all((receipt.get('account_id') == ACCOUNT, receipt.get('request_id') == REQUEST,
        receipt.get('authority_message_ids') == [CANCEL], receipt.get('authority_thread_id') == THREAD,
        receipt.get('status') == 'CANCELLED_BY_OPERATOR_REPLAY_FENCED',
        receipt.get('reservation_release') is False, receipt.get('lease_released') is False,
        lease.get('request_id') == REQUEST, lease.get('account_id') == ACCOUNT,
        lease.get('status') == 'RECOVERY_PENDING', lease.get('blocks_readers') is True)), 'Receipt/lease identity differs')
    pins = receipt.get('source_record_hashes') or {}
    check(len(pins) == 6, 'Historical evidence incomplete')
    for path, sha in pins.items():
        p = Path(path).resolve()
        check(p.is_relative_to(ROOT/'data/ares/meta-ads') and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == sha, 'Historical receipt pin changed; revalidate')
    origin = route.read_discord(f'/channels/{THREAD}/messages/{CANCEL}')
    author = origin.get('author') or {}
    check(origin.get('id') == CANCEL and origin.get('channel_id') == THREAD and author.get('id') == OWNER and not author.get('bot') and not origin.get('webhook_id') and 'cancela' in origin.get('content','').casefold(), 'Cancellation authority mismatch')
    binding=route.account_binding(cfg, route.EGGBEV_BOT, ACCOUNT)
    check(binding.get('operation') == route.EGGBEV_BOT and binding.get('token_type') == 'user_access_token' and binding.get('token_identity') == 'Ana Cunha', 'Original BOT identity does not match')
    common=cli.load_common(); common.configure_account_cache(binding)
    token,_=common.get_token_from_1password(binding['token_item'])
    def unpack(result, label):
        code,payload,_=result
        if code != 200:
            err=(payload or {}).get('error') or {}
            raise Blocked(f'{label}: Meta HTTP {code}, code {err.get("code")}/{err.get("error_subcode")}')
        return payload
    actor=unpack(common.graph_get_credential_metadata(ACCOUNT,token),'Original BOT identity')
    check(str(actor.get('id')) == str(binding.get('token_user_id')) and actor.get('name') == binding.get('token_identity'), 'Wrong Meta actor; no asset requests')
    def get(path, fields, **params):
        return unpack(common.graph_get(path,token,{'fields':fields,**params}),path)
    evidence=attest(get)
    check(hashlib.sha256(lease_path.read_bytes()).hexdigest() == pins[str(lease_path)], 'Lease changed during readback')
    print(json.dumps({'status':'EVIDENCE_VERIFIED_NOT_RELEASED','objects':evidence,'lease_released':False,'meta_writes':0}))

if __name__ == '__main__':
    sys.path.insert(0,str(ROOT/'scripts'))
    try:
        main()
    except (Blocked, RuntimeError) as e:
        print(json.dumps({'status':'BLOCKED','reason':str(e) if isinstance(e,Blocked) else type(e).__name__,'lease_released':False,'meta_writes':0}))
        sys.exit(2)
