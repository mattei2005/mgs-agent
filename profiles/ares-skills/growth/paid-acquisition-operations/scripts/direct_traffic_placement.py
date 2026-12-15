#!/usr/bin/env python3
"""Offline preflight for new Direct Traffic links; no transport or writes."""
import argparse
import json
from urllib.parse import unquote_plus, urlsplit


PLACEMENT = 'placement={{placement}}'


def prepare(website_url, url_tags=None):
    url = website_url
    if any(ch.isspace() or ord(ch) < 32 for ch in url):
        raise ValueError('invalid website URL')
    parts = urlsplit(url)
    if parts.scheme not in {'http', 'https'} or not parts.hostname or parts.username is not None or parts.password is not None:
        raise ValueError('expected HTTP(S) website URL without credentials')
    stem, fragment_sep, fragment = url.partition('#')
    base, _, query = stem.partition('?')
    if url_tags is not None and (url_tags.startswith(('?', '&')) or '#' in url_tags or '?' in url_tags or any(ch.isspace() for ch in url_tags)):
        raise ValueError('expected bare url_tags query without leading delimiter')
    groups = [query.split('&') if query else [], url_tags.split('&') if url_tags else []]
    effective = [segment for group in groups for segment in group]
    if not any(segment.startswith('utm_') and '=' in segment for segment in effective):
        raise ValueError('expected existing tracking UTM; resolve the operation contract first')
    if any(not segment for segment in effective):
        raise ValueError('ambiguous empty query segment')
    occurrences = [(i, j) for i, group in enumerate(groups) for j, item in enumerate(group)
                   if unquote_plus(item.partition('=')[0]).casefold() == 'placement']
    if len(occurrences) > 1 or any(groups[i][j] != PLACEMENT for i, j in occurrences):
        raise ValueError('conflicting placement parameter; resolve before the write')
    target = 1 if url_tags is not None else 0
    if occurrences:
        i, j = occurrences[0]
        if i != target:
            raise ValueError('placement is in another tracking field; confirm the approved layout')
        groups[i].pop(j)
    groups[target].append(PLACEMENT)
    website = base + ('?' + '&'.join(groups[0]) if groups[0] else ('?' if '?' in stem else ''))
    website += fragment_sep + fragment
    return {'website_url': website, 'url_tags': '&'.join(groups[1]) if url_tags is not None else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('website_url')
    parser.add_argument('--url-tags')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        result = prepare(args.website_url, args.url_tags)
        if args.check and result != {'website_url': args.website_url, 'url_tags': args.url_tags}:
            raise ValueError('placement is missing or not in the final tracking position')
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
