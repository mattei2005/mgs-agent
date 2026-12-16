import copy
import unittest

from ares_campaign_v3.creative_media import definition_creative, source_links

BASE = 'https://ads.example/quiz/'
OLD = 'b01fb06c168'
NEW = 'b01fb06c169'
MACRO = 'placement={{placement}}'
UTMS = f'utm_source=facebook&utm_medium=paid&utm_campaign={OLD}&utm_adgroup={OLD}g01'
TARGET = UTMS.replace(OLD, NEW)


def build(query, url_tags='', *, inherited=False, variants=False):
    url = f'{BASE}?{query}#anchor'
    story = {'link_data': {'link': url, 'call_to_action': {'value': {'link': url}}, 'message': 'copy'}}
    creative = {'object_story_spec': story, 'url_tags': url_tags}
    if variants:
        creative['asset_feed_spec'] = {'link_urls': [{'website_url': url}], 'bodies': [{'text': 'unchanged'}]}
    snapshot = copy.deepcopy(creative)
    result = definition_creative(creative, story, TARGET, 'new', link_rotation=(OLD, NEW, BASE) if inherited else None)
    assert creative == snapshot
    return result


class SheinPureClonePlacement(unittest.TestCase):
    def test_literal_kept_once_at_end_on_every_variant(self):
        result = build(f'{UTMS}&{MACRO}&other=a%2Fb', variants=True)
        expected = f'{BASE}?{TARGET}&other=a%2Fb&{MACRO}#anchor'
        self.assertEqual(result['url_tags'], '')
        self.assertEqual(result['object_story_spec']['link_data']['link'], expected)
        self.assertEqual(source_links(result, result['object_story_spec']), [expected])
        self.assertEqual(result['object_story_spec']['link_data']['message'], 'copy')
        self.assertEqual(result['asset_feed_spec']['bodies'], [{'text': 'unchanged'}])

    def test_missing_macro_added_without_moving_utm_fields(self):
        for inherited in (False, True):
            with self.subTest(inherited=inherited):
                result = build(UTMS, inherited=inherited)
                self.assertEqual(result['url_tags'], '')
                self.assertEqual(source_links(result, result['object_story_spec']), [f'{BASE}?{TARGET}&{MACRO}#anchor'])

    def test_previous_encoded_source_is_inherited_as_one_literal_macro(self):
        result = build(UTMS + '&placement=%7B%7Bplacement%7D%7D')
        self.assertEqual(source_links(result, result['object_story_spec']), [f'{BASE}?{TARGET}&{MACRO}#anchor'])

    def test_macro_in_tags_stays_literal_and_website_is_unchanged(self):
        result = build('other=a%2Fb', url_tags=f'{UTMS}&{MACRO}')
        self.assertEqual(result['url_tags'], f'{TARGET}&{MACRO}')
        self.assertEqual(source_links(result, result['object_story_spec']), [f'{BASE}?other=a%2Fb#anchor'])

    def test_existing_macro_location_is_preserved_with_mixed_tracking(self):
        result = build(f'other=a%2Fb&{MACRO}', url_tags=UTMS)
        self.assertEqual(result['url_tags'], TARGET)
        self.assertEqual(source_links(result, result['object_story_spec']), [f'{BASE}?other=a%2Fb&{MACRO}#anchor'])

    def test_conflicting_or_ambiguous_macros_fail_closed(self):
        for query, tags in [(f'{UTMS}&placement=feed', ''), (f'{UTMS}&{MACRO}&{MACRO}', ''), (f'{UTMS}&{MACRO}', f'{UTMS}&{MACRO}')]:
            with self.subTest(query=query, tags=tags), self.assertRaisesRegex(ValueError, 'placement'):
                build(query, url_tags=tags)
