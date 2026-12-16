"""OFFLINE: selected source URL is a Meta field, never a website capability."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_shein_general_runtime import case
from ares_campaign_v3 import shein_single_clone as driver, shein_general as general
from ares_campaign_v3 import shein_reference as ref, shein_grouped_media as media, shein_request_queue as queue


def fixture(mode='clone_prestaged'):
    r, s, a, assets = case(5, mode=mode)
    p = a['shein_profile']; old = p['destination_base']
    p['destination_base'] = 'https://destination.example/quiz/us/sh2-g006/'
    for ad in s['ads']:
        value = ad['creative']['object_story_spec']['video_data']['call_to_action']['value']
        value['link'] = value['link'].replace(old, p['destination_base'])
    s['campaign']['status'] = 'ACTIVE'
    s['adset']['status'] = 'ACTIVE'
    s['ads'][0]['status'] = 'ACTIVE'
    r.pop('_resolved_assets', None)
    return r, s, a, assets


class ReadTransport:
    def __init__(self, profile, source):
        self.p, self.s, self.calls = profile, source, []

    def graph_batch_get(self, token, requests):
        self.calls.extend(copy.deepcopy(requests))
        p, s = self.p, self.s
        bodies = {
            'account': dict(id='act_' + p['account_id'], name=p['account_name'], currency='USD',
                            timezone_name=p['timezone'], account_status=1, disable_reason=0, user_tasks=['ADVERTISE']),
            'identity': dict(id=driver.SYSTEM_USER_ID, client_business_id=driver.BUSINESS_ID),
            'campaigns': {'data': [s['campaign']]}, 'campaign': s['campaign'],
            'adsets': {'data': [s['adset']]}, 'ads': {'data': s['ads']},
            'video-source': dict(id='video-source', title='fixture', length=3, status='ready'),
            'page': dict(id=p['page_id'], access_token='OFFLINE_PAGE'),
            'assignment': {'data': [dict(id=driver.SYSTEM_USER_ID, tasks=['ADVERTISE'])]},
            'pixels': {'data': [dict(id=p['pixel_id'])]},
        }
        return 200, [dict(name=q['name'], code=200, body=copy.deepcopy(bodies[q['name']])) for q in requests], {}


class InheritedTests(unittest.TestCase):
    def test_standing_literal_base_keeps_live_source_and_origin_gates(self):
        r, s, a, link = self.alternate()
        p = a['shein_profile']
        p['inherited_destination_pure_clone_policy']['destination_base'] = link['link'].split('?')[0]
        r['request_id'] = 'shein-1570000000000000002'
        with patch.object(general, 'authorize'):
            driver.validate_inherited_source(r, p, s)
            driver.validate_inherited_source({**r, 'request_id': 'shein-1570000000000000003'}, p, s)
            for field in ('source_thread_id', 'source_channel_id', 'account'):
                with self.subTest(field=field), self.assertRaises(driver.RouteBlocked):
                    driver.validate_inherited_source({**r, field: 'different'}, p, s)
            link['link'] = link['link'].replace('%2fkeep', 'elsewhere')
            with self.assertRaisesRegex(driver.RouteBlocked, 'outside standing literal alternate base'):
                driver.validate_inherited_source(r, p, s)

    def test_engine_standing_link_checks_creative_destination_and_legacy_binding(self):
        from ares_campaign_v3.prevalidation import validate_account_policy
        from ares_campaign_v3.schema import Manifest, ManifestError
        r, s, a, link = self.alternate()
        p = a['shein_profile']
        normal = p['destination_base']
        p['destination_base'] = link['link'].split('?')[0]
        a['shein_verified_inherited_link'] = True
        a['supported_modes'] = ['pure_clone']
        a['operation'] = 'SHEIN-US-DIRECT'
        a['pure_clone_link_naming_standing'] = {
            'enabled': True, 'account_id': p['account_id'], 'approved_by': ref.RODOLFO,
            'source_message_id': '1570000000000000001', 'destination_base': p['destination_base'],
            'name_regex': r'[0-9]{3} - [0-9]{2}/[0-9]{2} - LINK - .+ - COPY C110 - \(US_APP\) - event_add_to_wishlist',
        }
        a['campaign_policy'] = {'by_mode': {'pure_clone': {
            'name_regex': r'.* - v2 - .*', 'pure_clone_allowed_update_keys': ['daily_budget', 'bid_strategy'],
        }}}
        a['pure_clone_link_naming_binding'] = {'request_id': 'shein-1570000000000000001', 'source_campaign_id': '990001'}
        r.update(request_id='shein-1570000000000000002', start_time='2099-01-01T09:00:00-05:00')
        payload = general.build(r, s, 114, a)
        cfg = {'accounts': {p['account_id']: a}}
        validate_account_policy(Manifest.from_dict(payload), cfg)
        for case in ('legacy-wrong-source', 'start-lane-request', 'changed-destination'):
            with self.subTest(case=case):
                bad = copy.deepcopy(payload)
                if case == 'legacy-wrong-source':
                    bad['request_id'] = a['pure_clone_link_naming_binding']['request_id']
                elif case == 'start-lane-request':
                    bad['request_id'] = 'unrelated-request'
                else:
                    cp = bad['campaigns'][0]['ads'][0]['creative_payload']
                    value = cp['object_story_spec']['video_data']['call_to_action']['value']
                    value['link'] = value['link'].replace(p['destination_base'], normal)
                with self.assertRaisesRegex(ManifestError, 'LINK'):
                    validate_account_policy(Manifest.from_dict(bad), cfg)

    def test_request_scoped_alternate_pins_origin_source_and_literal_path(self):
        r, s, a, link = self.alternate()
        p = a['shein_profile']
        standing = p.pop('inherited_destination_pure_clone_policy')
        r['source_message_id'] = '1570000000000000002'
        p['inherited_destination_request_policy'] = {
            **standing, 'request_id': r['request_id'], 'request_message_id': r['source_message_id'],
            'requester_id': r['authorized_by'], 'source_number': r['source_number'],
            'source_campaign_id': s['campaign']['id'], 'destination_base': link['link'].split('?')[0],
        }
        with patch('subprocess.run', side_effect=AssertionError('no site lookup')):
            self.assertTrue(driver.preflight_inherited_destination(
                r, p, {'accounts': {p['account_id']:a}}, ReadTransport(p,s), 'OFFLINE'
            )['compiler_config']['shein_verified_inherited_link'])
            for field in ('request_id','source_message_id','authorized_by','source_thread_id',
                          'source_channel_id','source_number','mode'):
                with self.subTest(field=field):
                    self.assertFalse(driver.inherited_link_policy({**r,field:'different'},p))
            with patch.object(general,'authorize'):
                bad = copy.deepcopy(s)
                bad['campaign']['id'] = '99999'
                with self.assertRaisesRegex(driver.RouteBlocked,'differs from request-scoped'):
                    driver.validate_inherited_source(r,p,bad)
                link['link'] = link['link'].replace('%2fkeep','elsewhere')
                with self.assertRaisesRegex(driver.RouteBlocked,'differs from request-scoped'):
                    driver.validate_inherited_source(r,p,s)

    def alternate(self):
        r, s, a, _ = fixture('pure_clone'); p = a['shein_profile']
        p['inherited_destination_pure_clone_policy'] = {
            'enabled': True, 'approved_by': ref.RODOLFO, 'source_message_id': '1570000000000000001',
            'account_id': p['account_id'], 'thread_id': r['source_thread_id'],
            'parent_channel_id': r['source_channel_id'], 'non_verified_quiz_naming_label': 'LINK'}
        a['shein_naming'] = {'enabled': True, 'route_regex': r'/quiz/us/sh([123])-g[0-9]{3}/',
                             'layout_version_map': {'1':'v1', '2':'v2', '3':'v3'}}
        a['pure_clone_setup_policy'] = 'PRESERVE_SOURCE_DEFINITION'
        cr = s['ads'][0]['creative']
        link = cr['object_story_spec']['video_data']['call_to_action']['value']
        link['link'] = link['link'].replace(p['destination_base'], 'https://alternate.example/%2fkeep')
        link['link'] += '&x=%2f+y&x=2&flag#original%20anchor'
        return r, s, a, link

    def test_alternate_destination_end_to_end_read_only_and_manifest_build(self):
        from ares_campaign_v3.shein_naming import product_label
        r, s, a, link = self.alternate(); p = a['shein_profile']; before = copy.deepcopy((s, p))
        cr = s['ads'][0]['creative']
        s['ads'].append(copy.deepcopy(s['ads'][0])); s['ads'][1]['id'] = '11005'
        newer = s['ads'][1]['creative']; newer['id'] = '11006'
        src_token = p['tracking_prefix'] + 'c110'; prefix = p['tracking_prefix']
        new_link = newer['object_story_spec']['video_data']['call_to_action']['value']
        new_link['link'] = new_link['link'].replace('&utm_adgroup='+src_token+'g01','')
        newer['url_tags'] = 'utm_adgroup='+src_token+'g01&&third=%2F+'
        before = copy.deepcopy((s, p)); r.update(quantity=5, budget_usd='150', bid_strategy='COCAP', bid_usd='0.70')
        common = ReadTransport(p, s)
        with patch('subprocess.run', side_effect=AssertionError('no site lookup')):
            prepared = driver.preflight_inherited_destination(r, p, {'accounts': {p['account_id']:a}}, common, 'OFFLINE')
        self.assertTrue(prepared['compiler_config']['shein_verified_inherited_link'])
        self.assertEqual(prepared['compiler_config']['shein_profile']['destination_base'], 'https://alternate.example/%2fkeep')
        shells = general.build(prepared['resolved_request'], s, 114, prepared['compiler_config'])['campaigns']
        self.assertEqual(len(shells), 5)
        for i, shell in enumerate(shells,114):
            self.assertIn(f'{i} - 08/10 - LINK - PRODUCT - COCAP -', shell['name'])
            self.assertEqual(product_label(shell['name']), 'PRODUCT')
            self.assertEqual(shell['campaign_updates'], {'daily_budget':'15000','bid_strategy':'COST_CAP'})
            self.assertEqual(shell['adset_updates']['bid_amount'], '70')
            self.assertEqual(shell['creative_materialization_route'], 'source_definition_two_phase')
            for target, src in zip(shell['ads'], s['ads'], strict=True):
                self.assertEqual(target['source_ad_id'], src['id'])
                expected = src['creative']['object_story_spec']['video_data']['call_to_action']['value']['link']
                cp = target['creative_payload']; rotated = prefix+f'c{i:03d}'
                expected_url = expected.replace(src_token, rotated)
                source_tags = src['creative'].get('url_tags') or ''
                expected_tags = source_tags.replace(src_token, rotated)
                if source_tags:
                    expected_tags += '&placement={{placement}}'
                else:
                    expected_url = expected_url.replace('#original', '&placement={{placement}}#original')
                self.assertEqual(cp['object_story_spec']['video_data']['call_to_action']['value']['link'], expected_url)
                self.assertEqual(cp['url_tags'], expected_tags)
        self.assertEqual((s,p),before)
        self.assertEqual(prepared['campaign_writes'], 0)

    def test_alternate_destination_scope_and_ambiguity_fail_closed(self):
        for delta in ('thread','mode','account','parent','authority','credentials','two_bases','url_override','quiz','post'):
            r, s, a, link = self.alternate(); p = a['shein_profile']
            if delta=='thread': r['source_thread_id']='1570000000000000002'
            if delta=='mode': r['mode']='clone_prestaged'
            if delta=='account': r['account']='act_000000'
            if delta=='parent': r['source_channel_id']='0000000000000000000'
            if delta=='authority': p['inherited_destination_pure_clone_policy']['approved_by']='0000000000000000000'
            if delta=='credentials': link['link']=link['link'].replace('https://','https://user:pass@')
            if delta=='two_bases':
                s['ads'][0]['creative']['asset_feed_spec']={'link_urls':[{'website_url':link['link'].replace('%2fkeep','other')}]}
            if delta=='url_override': r['website_url']='https://override.example/'
            if delta=='quiz': r['target_quiz_version']='v2'
            if delta=='post': r['preserve_posts']=True
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                driver.validate_inherited_source(r,p,s)

    def test_literal_rotation_rejects_conflicting_tracker_and_extra_cta_destination(self):
        for delta in ('conflict','extra'):
            r,s,a,link=self.alternate(); p=a['shein_profile']; a['shein_verified_inherited_link']=True
            p['destination_base']=link['link'].split('?')[0]
            if delta=='conflict': link['link']=link['link'].replace('utm_campaign=','utm_campaign=WRONG&utm_campaign=')
            if delta=='extra': s['ads'][0]['creative']['object_story_spec']['video_data']['link']='https://different.example/'
            with self.subTest(delta=delta), self.assertRaisesRegex(ValueError,'conflicting source number|additional unresolved link'):
                general.build(r,s,114,a)

    def test_selected_same_account_field_avoids_domain_gate_without_mutation(self):
        for mode in ('pure_clone', 'clone_prestaged'):
            r, s, a, _ = fixture(mode); p = a['shein_profile']; before = copy.deepcopy((r, s, p))
            with patch('subprocess.run', side_effect=AssertionError('no website checker')):
                driver.validate_request_destinations(r, p)
                driver.validate_inherited_source(r, p, s)
            self.assertEqual((r, s, p), before)

    def test_profile_only_or_implicit_template_is_still_domain_scoped(self):
        for r in ({}, {'mode': 'from_zero_prestaged', 'source_number': 110}, {'mode': 'site_admin', 'source_number': 110}):
            with patch('subprocess.run', return_value=SimpleNamespace(returncode=3)) as check:
                with self.assertRaises(driver.RouteBlocked):
                    driver.validate_request_destinations(r, {'destination_base': 'https://site.example/'})
                self.assertEqual(check.call_count, 1)
                self.assertIn('mgs-domain-scope.py', check.call_args.args[0][1])

    def test_invalid_reference_or_missing_authority_never_admitted(self):
        for field, value in [('authorized_by', 'UNAUTHORIZED'), ('source_channel_id', 'OTHER'), ('account', 'OTHER')]:
            r, s, a, _ = fixture(); r[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                driver.validate_request_destinations(r, a['shein_profile'])
        for number in (None, 0, -1, '1x', True):
            self.assertFalse(driver.inherited_destination_request({'source_number': number}))

    def test_live_channel_denial_stops_before_any_graph_read(self):
        r, s, a, _ = fixture(); p = a['shein_profile']
        p['channel_authorization_policy'] = dict(enabled=True, approved_by=ref.RODOLFO, channel_ids=[p['channel_id']])
        common = Mock()
        with patch('ares_campaign_v3.shein_channel_authority.verify', return_value={'verified': False}):
            with self.assertRaisesRegex(ValueError, 'authorization'):
                driver.preflight_inherited_destination(r, p, {}, common, 'OFFLINE')
        common.graph_batch_get.assert_not_called()

    def test_malformed_credentials_and_invalid_hosts_are_sanitized(self):
        for url in ('javascript:alert(1)', 'https:///missing', 'https://user:secret@destination.example/x',
                    'https://destination.example:bad/x', 'https://destination.example:0/',
                    'https://bad%2Fhost/x', 'https://-bad.example/x', 'https://a..example/x',
                    'https://destination.example\\@other.example/', 'https://destination.example/\x7f',
                    'https://destination.example/\npath'):
            r, s, a, _ = fixture(); s['ads'][0]['creative']['object_story_spec']['video_data']['call_to_action']['value']['link'] = url
            with self.subTest(url=url), self.assertRaises(ValueError) as error:
                driver.validate_inherited_source(r, a['shein_profile'], s)
            self.assertNotIn(url, str(error.exception))

    def test_source_account_number_event_parent_and_tracking_fail_closed(self):
        for delta in ('account', 'number', 'event', 'parent', 'tracking', 'host', 'empty'):
            r, s, a, _ = fixture()
            if delta == 'account': s['campaign']['account_id'] = 'OTHER'
            if delta == 'number': s['campaign']['name'] = '999 - Other'
            if delta == 'event': s['adset']['promoted_object']['custom_event_type'] = 'PURCHASE'
            if delta == 'parent': s['ads'][0]['adset_id'] = 'OTHER'
            if delta == 'tracking': s['ads'][0]['creative']['url_tags'] = 'utm_campaign=WRONG'
            if delta == 'host': a['shein_profile']['destination_base'] = 'https://other.example/x/'
            if delta == 'empty': s['ads'] = []
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                driver.validate_inherited_source(r, a['shein_profile'], s)

    def test_source_preflight_only_never_loads_assets_or_seals_manifest(self):
        r, s, a, _ = fixture(); p = a['shein_profile']; common = ReadTransport(p, s); before = copy.deepcopy(s)
        cfg = {'accounts': {p['account_id']: a}}
        with patch.object(driver, 'seal_creation_pair', side_effect=AssertionError('no sealing')), \
             patch('ares_campaign_v3.shein_media_handoff.load_ready_assets', side_effect=AssertionError('no assets')):
            prepared = driver.preflight_inherited_destination(r, p, cfg, common, 'OFFLINE')
        self.assertEqual(prepared['source']['campaign']['id'], s['campaign']['id'])
        self.assertEqual(prepared['compiler_config']['shein_profile']['destination_base'], p['destination_base'])
        self.assertEqual([prepared[k] for k in ('campaign_writes', 'media_uploads', 'inventory_reservations')], [0, 0, 0])
        self.assertEqual(before, s)
        self.assertIsNone(driver.CURRENT_PROFILE.get())

    def test_wrong_live_source_account_rejected_before_video_or_assets(self):
        r, s, a, _ = fixture(); p = a['shein_profile']; s['campaign']['account_id'] = 'OTHER'
        common = ReadTransport(p, s)
        with self.assertRaisesRegex(ValueError, 'campaign/account'):
            driver.preflight_inherited_destination(r, p, {'accounts': {p['account_id']: a}}, common, 'OFFLINE')
        self.assertFalse(any(q['name'] == 'video-source' for q in common.calls))

    def test_new_tracking_per_number_and_original_location_with_source_immutable(self):
        for mode in ('pure_clone', 'clone_prestaged'):
            r, s, a, assets = fixture(mode); before = copy.deepcopy(s); r['quantity'] = 2
            if mode != 'pure_clone':
                r['_resolved_assets'] = assets[:2]
            shells = general.build(r, s, 114, a)['campaigns']
            for number, shell in zip((114, 115), shells):
                creative = shell['ads'][0]['creative_payload']
                effective = json.dumps(creative)
                self.assertIn(f"{a['shein_profile']['tracking_prefix']}c{number:03d}", effective)
                if mode == 'clone_prestaged':
                    link = creative['object_story_spec']['video_data']['call_to_action']['value']['link']
                    self.assertTrue(link.startswith(a['shein_profile']['destination_base'] + '?'))
                    self.assertIn(f'c{number:03d}g01', link)
                self.assertEqual(shell['source_campaign_id'], s['campaign']['id'])
            self.assertEqual(s, before)

    def test_eight_groups_fifteen_ads_preserve_literals_and_new_target_tokens(self):
        r, s, a, pool = fixture(); before = copy.deepcopy(s)
        counts = [3, 2, 2, 2, 3, 1, 1, 1]; groups = []; assets = []
        for i, count in enumerate(counts):
            filenames = []
            for j in range(count):
                item = copy.deepcopy(pool[0]); item.update(asset_id=f'asset-{i}-{j}', checksum=f'{i*5+j+1:064x}',
                    vertical_video_id=f'video-{i}-{j}', canonical_filename=f'SHEIN_US_EN_VID_PRODUCT_{i}_PV_{j+1:03d}.mp4')
                assets.append(item); filenames.append(item['canonical_filename'])
            groups.append(dict(files=filenames, product_label=f'PRODUCT {i}', primary_text=f'EXACT {i}', description='⭐⭐⭐⭐⭐'))
        r.update(quantity=8, campaign_groups=groups, _resolved_assets=assets, budget_usd='35', bid_strategy='COCAP', bid_usd='0.90')
        out = general.build(r, s, 114, a)['campaigns']
        self.assertEqual([len(c['ads']) for c in out], counts)
        self.assertEqual(sum(len(c['ads']) for c in out), 15)
        self.assertEqual(sum(int(c['campaign_updates']['daily_budget']) for c in out), 28000)
        for number, shell, group in zip(range(114, 122), out, groups):
            self.assertEqual(shell['adset_updates']['bid_amount'], '90')
            self.assertEqual(shell['campaign_updates']['bid_strategy'], 'COST_CAP')
            for ad in shell['ads']:
                creative = ad['creative_payload']; vd = creative['object_story_spec']['video_data']
                self.assertEqual(vd['message'], group['primary_text']); self.assertEqual(vd['link_description'], '⭐⭐⭐⭐⭐')
                self.assertTrue(vd['call_to_action']['value']['link'].startswith(a['shein_profile']['destination_base'] + '?'))
                for key, value in [('utm_campaign', f'b01fb06c{number:03d}'), ('utm_adgroup', f'b01fb06c{number:03d}g01')]:
                    self.assertIn(key + '=' + value, vd['call_to_action']['value']['link'])
                    self.assertIn(key + '=' + value, creative['url_tags'])
        self.assertEqual(s, before)

    def test_media_preparation_stops_before_drive_when_source_preflight_fails(self):
        r, s, a, assets = fixture(); p = a['shein_profile']
        r.update(quantity=1, campaign_groups=[dict(files=[assets[0]['canonical_filename']], product_label='EXACT', primary_text='EXACT')])
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw); cfg = base / 'data/ares/meta-ads/engine-v3/config.json'; cfg.parent.mkdir(parents=True)
            cfg.write_text(json.dumps({'accounts': {p['account_id']: {**a, 'token_item': 'OFFLINE'}}}))
            op = base / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json'; op.parent.mkdir(parents=True)
            op.write_text(json.dumps({'channel_authorization_policy': {}}))
            common = Mock(); common.get_token_from_1password.return_value = ('OFFLINE', 'field')
            with patch.object(driver, 'lookup_account', return_value={'account_id': p['account_id']}), \
                 patch.object(driver, '_load_common', return_value=common), \
                 patch.object(driver, 'preflight_inherited_destination', side_effect=ValueError('source rejected')) as preflight, \
                 patch('ares_campaign_v3.shein_media_handoff._ops') as ops:
                with self.assertRaisesRegex(ValueError, 'source rejected'):
                    media._prepare_locked(r, base=base)
                preflight.assert_called_once(); ops.assert_not_called(); common.graph_get.assert_not_called()

    def test_queue_reservation_transfer_stops_if_live_source_rejected(self):
        from test_shein_request_queue import RequestQueueTests
        harness = RequestQueueTests(); harness.setUp()
        try:
            harness.state('shein-1111', 'COMPLETE_FUTURE_ACTIVE'); before = harness.inv.read_bytes()
            r = {**harness.req, 'source_number': 110, 'mode': 'clone_prestaged'}
            root = harness.root; cfg = root / 'engine-v3/config.json'; cfg.parent.mkdir(parents=True)
            cfg.write_text(json.dumps({'accounts': {'123': {'token_item': 'OFFLINE'}}}))
            op = root / 'operations'; op.mkdir()
            (op / 'SHEIN-US-DIRECT.json').write_text(json.dumps({'channel_authorization_policy': {}}))
            (op / 'SHEIN-US-DIRECT-profiles.json').write_text(json.dumps({'profiles': {'123': {}}}))
            common = Mock(); common.get_token_from_1password.return_value = ('OFFLINE', 'field')
            with patch.object(driver, '_load_common', return_value=common), \
                 patch.object(driver, 'preflight_inherited_destination', side_effect=ValueError('source rejected')) as preflight:
                with self.assertRaisesRegex(ValueError, 'source rejected'):
                    queue.claim_terminal(r, '123', harness.base)
                preflight.assert_called_once()
            self.assertEqual(before, harness.inv.read_bytes())
        finally:
            harness.tearDown()


if __name__ == '__main__':
    unittest.main()
