"""Offline acceptance for an operation that shares production accounts with BOT."""
from datetime import datetime, timedelta, timezone
import json
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest
from test_ares_campaign_engine_v3 import from_zero_campaign
from ares_campaign_v3 import cli, eggbev_creation_naming as naming, operation_binding as routing
from ares_campaign_v3.engine import CampaignEngine
from ares_campaign_v3.prevalidation import prevalidate_payload, validate_account_policy
from ares_campaign_v3.schema import Manifest, ManifestError

ROUTES = {'1034081997659047': '1580936718218170419', '1001115192056600': '1580936731316854918',
          '1481815942722118': '1580936751915077752'}
PARENT, GUILD = '1580936712937283639', '1185714635991679006'
APP, DIRECT, BOT = 'mgs-meta-app-1299247318762949', 'Eggbev-US-CC-EN-DIRECT', 'Eggbev-US-CC-EN-BOT'
ACTOR, MESSAGE = '344196393512075265', '1581100000000000000'


def payload(account):
    c = from_zero_campaign(1, account)
    c.update(app_key=APP, name='Offline quiz fixture', adset_name='Quiz fixture set')
    c['campaign_create']['special_ad_category_country'] = ['US']
    c['adset_create'].update(destination_type='WEBSITE', targeting={'geo_locations': {'countries': ['US']}},
                             promoted_object={'pixel_id': 'fixture-pixel', 'custom_event_type': 'OTHER',
                                              'custom_event_str': 'fixture-quiz-event'})
    for a in c['ads']:
        a['creative_payload']['url_tags'] = 'utm_campaign=fixture&utm_adgroup=fixture-set'
    return dict(schema_version=3, request_id='eggbev-direct-'+MESSAGE, operation=DIRECT,
                graph_version='v26.0', created_at=datetime.now(timezone.utc).isoformat(),
                discord_origin={'message_id': MESSAGE, 'thread_id': ROUTES[account]}, campaigns=[c])


@pytest.fixture
def config(tmp_path):
    cfg = cli.load_json(cli.DEFAULT_CONFIG)
    cfg.update(state_root=str(tmp_path/'state'), audit_root=str(tmp_path/'audit'))
    return cfg


def discord(monkeypatch, account, *, author_id=ACTOR, bot=False, parent=PARENT, msg_thread=None):
    thread = ROUTES[account]
    replies = {f'/channels/{thread}': {'id': thread, 'guild_id': GUILD, 'parent_id': parent, 'type': 12},
               f'/channels/{thread}/messages/{MESSAGE}': {'id': MESSAGE, 'channel_id': msg_thread or thread,
                                                         'author': {'id': author_id, 'bot': bot}, 'type': 19}}
    read = Mock(side_effect=replies.__getitem__)
    monkeypatch.setattr(routing, 'read_discord', read)
    return read


def test_cli_readbacks_announce_hold(config, monkeypatch, tmp_path, capsys):
    account = next(iter(ROUTES))
    discord(monkeypatch, account)
    cfg, draft = (tmp_path / n for n in ('config.json', 'draft.json'))
    cfg.write_text(json.dumps(config)); draft.write_text(json.dumps(payload(account)))
    for command, status in [('validate', 'VALID'), ('plan', 'DRY_RUN_OK')]:
        assert cli.main(['--config', str(cfg), command, '--manifest', str(draft)]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out['status'] == status and out['admission'] == 'PLAN_ONLY' and out['writes_enabled'] is False


@pytest.mark.parametrize('account', ROUTES)
def test_engine_plan_authenticates_each_bound_origin_without_bot_or_transport(config, monkeypatch, account):
    reader = discord(monkeypatch, account)
    deny_naming = Mock(side_effect=AssertionError('BOT naming must not run'))
    monkeypatch.setattr(naming, 'validate_manifest', deny_naming)
    transport = Mock(side_effect=AssertionError('Meta transport must not run'))
    engine = CampaignEngine(config, transport_factory=transport, read_only=True)
    m = Manifest.from_dict(payload(account))
    result = engine.dry_run(m)
    assert result['admission'] == 'PLAN_ONLY' and result['writes_enabled'] is False
    assert result['writes'] == result['meta_calls'] == 0
    assert set(result['plan']['lanes']) == {account}
    assert reader.call_count == 2
    deny_naming.assert_not_called()
    transport.assert_not_called()
    binding = routing.account_binding(config, DIRECT, account)
    assert binding['token_type'] == 'business_integration_system_user_access_token'
    assert binding['token_user_id'] == '122095869861482193'
    assert binding['thread_id'] == ROUTES[account] and binding['naming_policy'] != 'BOT'
    old = config['accounts'].get(account)
    assert routing.account_binding(config, BOT, account) is old
    if old:
        assert old['token_item'] != binding['token_item']


@pytest.mark.parametrize('case, expected', [
    ('wrong_app', 'app_key mismatch'), ('wrong_account', 'not registered'),
    ('wrong_thread', 'account and Discord thread'), ('wrong_parent', 'thread identity mismatch'),
    ('unauthorized_author', 'authorized human'), ('bot_author', 'authorized human'),
    ('wrong_message_channel', 'authorized human'), ('messenger', 'WEBSITE'),
    ('pg', 'BOT pg naming'), ('wrong_token', 'approved corporate Meta identity'),
    ('wrong_request_id', 'original message ID'), ('missing_origin', 'exact Discord origin'),
    ('closed_config', 'not safely configured'), ('two_accounts', 'one account'),
])
def test_plan_denies_cross_binding_and_ambiguous_origin(config, monkeypatch, case, expected):
    a, b, _ = ROUTES
    data = payload(a)
    c, origin = data['campaigns'][0], data['discord_origin']
    p = config['operation_accounts'][DIRECT]
    discord(monkeypatch, a, parent='999' if case == 'wrong_parent' else PARENT,
            author_id='999' if case == 'unauthorized_author' else ACTOR, bot=case == 'bot_author',
            msg_thread=ROUTES[b] if case == 'wrong_message_channel' else None)
    if case == 'wrong_app': c['app_key'] = config['accounts'][a]['app_key']
    if case == 'wrong_account': c['account_id'] = '1234567890123456'
    if case == 'wrong_thread': origin['thread_id'] = ROUTES[b]
    if case == 'messenger': c['adset_create']['destination_type'] = 'MESSENGER'
    if case == 'pg': c['name'] = 'Copy (pg_12345)'
    if case == 'wrong_token': p['credential']['token_item'] = config['accounts'][a]['token_item']
    if case == 'wrong_request_id': data['request_id'] = 'eggbev-direct-1581100000000000001'
    if case == 'missing_origin': data.pop('discord_origin')
    if case == 'closed_config': p['write_enabled'] = True
    if case == 'two_accounts': data['campaigns'] += payload(b)['campaigns']
    with pytest.raises(ManifestError, match=expected):
        validate_account_policy(Manifest.from_dict(data), config)


@pytest.mark.parametrize('alias', [BOT, 'SHEIN-US-DIRECT', 'Creditoparaveiculo-BR-CAR-BR'])
def test_no_alias(config, alias):
    data = payload(next(iter(ROUTES)))
    data.update(operation=alias, request_id='another-manifest')
    with pytest.raises(ManifestError, match='cannot be routed through another operation'):
        validate_account_policy(Manifest.from_dict(data), config)


def test_bot_reservation_and_transport_keep_legacy_binding(config, monkeypatch):
    a = next(iter(ROUTES))
    legacy = config['accounts'][a]
    policy = legacy['campaign_policy']['by_mode']['from_zero_prestaged']
    data = payload(a)
    data.update(operation=BOT, request_id='offline-bot-control')
    data.pop('discord_origin')
    c = data['campaigns'][0]
    c.update(app_key=legacy['app_key'], name='300 - Fixture Page - ENG - US - (pg_23156) - C01',
             adset_name='ADGROUP 01', status='ACTIVE',
             start_time=(datetime.now(ZoneInfo('America/New_York')) + timedelta(days=2)).replace(
                 hour=0, minute=0, second=0, microsecond=0).isoformat())
    c['campaign_create'].update(policy['required_campaign_create'])
    c['adset_create'].update(policy['required_adset_create'])
    page_id = '1364201870103565'
    c['adset_create']['promoted_object'] = {**c['adset_create']['promoted_object'], 'page_id': page_id}
    for ad in c['ads']:
        ad['creative_payload']['object_story_spec']['page_id'] = page_id
        ad['creative_payload']['url_tags'] = 'utm_campaign=pg_23156'
    m = Manifest.from_dict(data)
    monkeypatch.setattr(naming, 'allocation', Mock(return_value=None))
    with pytest.raises(ManifestError, match='atomic naming reservation required'):
        validate_account_policy(m, config)
    monkeypatch.setattr(naming, 'allocation', Mock(return_value={'count': 1, 'account_id': a,
                         'names': [c['name']], 'page_id': page_id, 'page_token': 'pg_23156'}))
    validate_account_policy(m, config)
    assert CampaignEngine(config, transport_factory=Mock(), read_only=True).dry_run(m)['network_calls'] == 0
    provider = Mock()
    provider.get_token_from_1password.return_value = ('synthetic-never-used', 'fixture')
    monkeypatch.setattr(cli, 'load_common', lambda: provider)
    constructor = Mock()
    monkeypatch.setattr(cli, 'GraphBatchTransport', constructor)
    cli.real_transport_factory(config, m)(a)
    provider.configure_account_cache.assert_called_once_with(legacy)
    provider.get_token_from_1password.assert_called_once_with(item_name=legacy['token_item'])
    assert constructor.call_args.args[0] == a


def test_hold_blocks_before_sealing_credentials_and_writer(config, monkeypatch, tmp_path, capsys):
    data = payload(next(iter(ROUTES)))
    m = Manifest.from_dict(data)
    provider, transport = Mock(side_effect=AssertionError('No credentials')), Mock(side_effect=AssertionError('No Meta'))
    monkeypatch.setattr(cli, 'load_common', provider)
    engine = CampaignEngine(config, transport_factory=transport)
    with pytest.raises(ManifestError, match='plan-only'):
        cli.real_transport_factory(config, m)
    with pytest.raises(ManifestError, match='plan-only'):
        engine.execute(m)
    with pytest.raises(ManifestError, match='plan-only'):
        prevalidate_payload(data, Mock())
    cfg, draft, seal = (tmp_path / n for n in ('config.json', 'draft.json', 'seal.json'))
    cfg.write_text(json.dumps(config)); draft.write_text(json.dumps(data))
    prefix = ['--config', str(cfg)]
    assert cli.main(prefix+['prevalidate', '--manifest', str(draft), '--output', str(seal)]) == 2
    assert json.loads(capsys.readouterr().out)['status'] == 'BLOCKED'
    assert cli.main(prefix+['execute', '--manifest', str(draft), '--confirm-execute']) == 2
    assert json.loads(capsys.readouterr().out)['status'] == 'BLOCKED'
    provider.assert_not_called(); transport.assert_not_called()
    assert not seal.exists() and not engine.audit_root.exists()
