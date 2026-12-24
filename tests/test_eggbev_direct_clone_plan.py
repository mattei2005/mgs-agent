"""Account-03 clone previews never unlock a Meta writer or a BOT alias."""
from copy import deepcopy
from typing import Any
from unittest.mock import Mock

import pytest
from test_eggbev_direct_operation_binding import discord, payload

from ares_campaign_v3.engine import CampaignEngine
from ares_campaign_v3 import cli, operation_binding as routing
from ares_campaign_v3.prevalidation import validate_account_policy
from ares_campaign_v3.schema import Manifest, ManifestError


ACCOUNT = '1481815942722118'


@pytest.fixture
def setup(tmp_path, monkeypatch):
    cfg = cli.load_json(cli.DEFAULT_CONFIG)
    cfg.update(state_root=str(tmp_path/'state'), audit_root=str(tmp_path/'audit'))
    cfg['operation_accounts'][routing.EGGBEV_DIRECT]['accounts'][ACCOUNT]['pure_clone_read_only'] = True
    read = discord(monkeypatch, ACCOUNT)
    base: dict[str, Any] = payload(ACCOUNT)
    base['prevalidated'] = False
    app = base['campaigns'][0]['app_key']
    base['campaigns'] = []
    for i in range(6):
        tag = f'b01fb03c{901+i}'
        base['campaigns'].append(dict(
            idempotency_key=f'preview-{i}', account_id=ACCOUNT, app_key=app, mode='pure_clone',
            status='PAUSED', start_time='2099-01-01T00:00:00-05:00', name=f'Preview ({tag})',
            adset_name=f'Preview ({tag}g01)', campaign_updates={'daily_budget': '5000'},
            creative_materialization_route='source_definition_two_phase',
            source_campaign_id='1000000000000001' if i==0 else '1000000000000002',
            source_adset_id='1000000000000003' if i==0 else '1000000000000004',
            ads=[dict(name=f'Ad {j}', source_ad_id=str(1000000000000020+j), creative_payload={
                'name':f'Preview creative {i}-{j}', 'url_tags':'', 'object_story_spec':{
                    'page_id':'1000000000000050', 'video_data':{'video_id':'1000000000000040',
                        'call_to_action':{'type':'LEARN_MORE','value':{'link':
                            f'https://example.invalid/quiz?utm_source=facebook&utm_medium=g006-s&utm_campaign={tag}&utm_adgroup={tag}g01&placement={{{{placement}}}}'}}}}}) for j in range(4)],
        ))
    return cfg, base, read


def test_clone_preview_has_six_slots_with_no_transport_or_write(setup):
    cfg, base, read = setup
    transport = Mock(side_effect=AssertionError('Meta transport forbidden'))
    engine = CampaignEngine(cfg, transport_factory=transport, read_only=True)
    m = Manifest.from_dict(base)
    result = engine.dry_run(m)
    assert result['campaign_count'] == 6 and result['writes'] == result['meta_calls'] == 0
    assert result['admission'] == 'PLAN_ONLY' and result['writes_enabled'] is False
    assert [len(b.campaigns) for b in engine.planner.build(m).lanes[ACCOUNT]] == [2,2,2]
    assert read.call_count == 2
    with pytest.raises(ManifestError, match='plan-only'):
        cli.real_transport_factory(cfg, m)
    transport.assert_not_called()


@pytest.mark.parametrize('mutation', ['sealed','active','bot','other_account','duplicate_token','bad_budget','wrong_app','url_tags','wrong_utm','unexpanded_macro'])
def test_clone_preview_rejects_bad_scope_or_payload(setup, mutation):
    cfg, base, _ = setup
    c = base['campaigns'][0]
    ad = c['ads'][0]['creative_payload']
    val = ad['object_story_spec']['video_data']['call_to_action']['value']
    if mutation == 'sealed': base['prevalidated'] = True
    if mutation == 'active': c['status'] = 'ACTIVE'
    if mutation == 'bot': base['operation'] = routing.EGGBEV_BOT
    if mutation == 'other_account':
        for x in base['campaigns']: x['account_id'] = '1034081997659047'
    if mutation == 'duplicate_token':
        base['campaigns'][1]['name'] = c['name']
        base['campaigns'][1]['adset_name'] = c['adset_name']
    if mutation == 'bad_budget': c['campaign_updates']['daily_budget'] = '50.00'
    if mutation == 'wrong_app': c['app_key'] = 'other-app'
    if mutation == 'url_tags': ad['url_tags'] = 'utm_campaign=incorrect'
    if mutation == 'wrong_utm': val['link'] = val['link'].replace('b01fb03c901g01','b01fb03c902g01')
    if mutation == 'unexpanded_macro': val['link'] = val['link'].replace('{{placement}}','%7B%7Bplacement%7D%7D')
    with pytest.raises(ManifestError):
        validate_account_policy(Manifest.from_dict(base),cfg)


def test_account03_preview_requires_explicit_flag(setup):
    cfg, base, _ = setup
    cfg['operation_accounts'][routing.EGGBEV_DIRECT]['accounts'][ACCOUNT].pop('pure_clone_read_only')
    with pytest.raises(ManifestError, match='not enabled for this account'):
        validate_account_policy(Manifest.from_dict(deepcopy(base)),cfg)