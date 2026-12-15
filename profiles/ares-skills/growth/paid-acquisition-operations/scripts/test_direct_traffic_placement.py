"""Offline regressions of the Campaign Ops link preflight."""
import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from direct_traffic_placement import prepare

SUFFIX = '&placement={{placement}}'
UTM = 'utm_source=facebook&utm_medium=g002-s&utm_campaign=b01fb01c01&utm_adgroup=b01fb01c01g01'
URL = 'https://example.com/quiz/?' + UTM
SCRIPT = Path(__file__).with_name('direct_traffic_placement.py')


class PlacementTest(unittest.TestCase):
    def test_from_zero_literal_url(self):
        raw = URL + '&internal=A%2fB+X'
        self.assertEqual(prepare(raw), {'website_url': raw + SUFFIX, 'url_tags': None})

    def test_duplicate_preserves_source(self):
        source = {'website_url': URL, 'url_tags': None}
        saved = copy.deepcopy(source)
        target = prepare(**source)
        self.assertEqual(source, saved)
        self.assertEqual(target['website_url'], URL + SUFFIX)

    def test_clone_tracking_field_preserved(self):
        base = 'https://example.com/offer/?keep=a%2Fb'
        self.assertEqual(prepare(base, UTM), {'website_url': base, 'url_tags': UTM + SUFFIX})

    def test_explicit_empty_tracking_field(self):
        self.assertEqual(prepare(URL, ''), {'website_url': URL, 'url_tags': 'placement={{placement}}'})

    def test_idempotence(self):
        expected = prepare(URL + SUFFIX)
        self.assertEqual(prepare(**expected), expected)
        expected_tags = prepare('https://example.com/', UTM + SUFFIX)
        self.assertEqual(prepare(**expected_tags), expected_tags)

    def test_reorder_when_needed_without_touching_other_pairs(self):
        self.assertEqual(prepare(URL + SUFFIX + '&trace=1')['website_url'], URL + '&trace=1' + SUFFIX)

    def test_preserve_fragment(self):
        self.assertEqual(prepare(URL + '#keep%20me')['website_url'], URL + SUFFIX + '#keep%20me')

    def test_conflicts_fail_closed(self):
        for candidate, fields in ((URL + SUFFIX * 2, None), (URL + '&placement=literal', None),
                                  (URL + '&%70lacement={{placement}}', None),
                                  (URL + SUFFIX, UTM), ('https://example.com/', None),
                                  ('https://user:secret@example.com/?' + UTM, None)):
            with self.subTest(candidate=candidate, fields=fields):
                with self.assertRaises(ValueError):
                    prepare(candidate, fields)

    def test_check_cli_on_preflight_and_readback(self):
        run = lambda url: subprocess.run([sys.executable, str(SCRIPT), '--check', url], capture_output=True, text=True)
        valid = run(URL + SUFFIX)
        self.assertEqual(valid.returncode, 0)
        self.assertEqual(json.loads(valid.stdout)['website_url'], URL + SUFFIX)
        for candidate in (URL, URL + SUFFIX + '&another=1'):
            wrong = run(candidate)
            self.assertNotEqual(wrong.returncode, 0)
            self.assertFalse(wrong.stdout)


if __name__ == '__main__':
    unittest.main()
