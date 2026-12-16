"""Pure creative normalization and media QA; no network or mutations."""
from __future__ import annotations
import copy
import json
from typing import Any
from urllib.parse import parse_qsl, quote_plus, unquote_plus, urlencode, urlparse, urlunparse

TWO_PHASE_ROUTES = {'existing_post_two_phase', 'full_media_two_phase'}

def source_links(creative, story):
    data=story.get('video_data') or story.get('link_data') or {}
    direct=(data.get('call_to_action') or {}).get('value',{}).get('link') or data.get('link')
    links=[direct] if direct else []
    links.extend(x.get('website_url') for x in creative.get('asset_feed_spec',{}).get('link_urls',[]) if x.get('website_url'))
    if not links:raise ValueError('source creative has no resolved destination')
    return sorted(set(links))


def strip_output(value: Any) -> Any:
    if isinstance(value,dict):return {k:strip_output(v) for k,v in value.items() if k not in {'id','reasons_to_shop','shops_bundle'}}
    if isinstance(value,list):return [strip_output(v) for v in value]
    return value


def stable(value: Any) -> Any:
    if isinstance(value,dict):return {k:stable(v) for k,v in value.items() if k not in {'id','thumbnail_url','picture','image_url','reasons_to_shop','shops_bundle'}}
    if isinstance(value,list):return [stable(v) for v in value]
    return value


def full_creative(creative, story, tags, name, degrees):
    feed=strip_output(copy.deepcopy(creative.get('asset_feed_spec') or {}))
    if not feed.get('videos') and not feed.get('images'):raise ValueError('flexible reference has no media')
    if not feed.get('link_urls'):raise ValueError('flexible reference has no link package')
    oss={'page_id':story['page_id']}
    ig=creative.get('instagram_user_id') or story.get('instagram_user_id')
    if not ig:raise ValueError('flexible reference Instagram identity not verified')
    oss['instagram_user_id']=ig
    for link in feed['link_urls']:
        parsed=urlparse(link['website_url']);params=dict(parse_qsl(parsed.query,keep_blank_values=True));params.update(dict(parse_qsl(tags)))
        link['website_url']=urlunparse(parsed._replace(query=urlencode(params)))
    result = {'name':name,'object_story_spec':oss,'asset_feed_spec':feed,'url_tags':tags,'degrees_of_freedom_spec':degrees}
    if creative.get('contextual_multi_ads') is not None: result['contextual_multi_ads'] = copy.deepcopy(creative['contextual_multi_ads'])
    return result


def creative_body(payload):
    if payload.get('object_story_id') and payload.get('asset_feed_spec'):
        rules = payload['asset_feed_spec'].get('asset_customization_rules') or []
        defaults = [r for r in rules if r.get('is_default') is True]
        if len(defaults) != 1 or defaults[0].get('use_existing_post') is not True:
            raise ValueError('existing post AFS requires one explicit default use_existing_post=true rule')
        return {k:copy.deepcopy(payload[k]) for k in ['name','object_story_id','asset_feed_spec','url_tags','degrees_of_freedom_spec','contextual_multi_ads'] if k in payload}
    if payload.get('asset_feed_spec') or payload.get('object_story_spec'):
        return {k:copy.deepcopy(payload[k]) for k in ['name','object_story_spec','asset_feed_spec','url_tags','degrees_of_freedom_spec','media_sourcing_spec','contextual_multi_ads'] if k in payload}
    return {k:copy.deepcopy(payload[k]) for k in ['name','object_story_id','url_tags','degrees_of_freedom_spec','contextual_multi_ads'] if k in payload}


def matches(actual, expected, *, source_creative=None):
    if str(actual.get('url_tags') or '') != str(expected.get('url_tags') or ''):return False
    if 'contextual_multi_ads' in expected and actual.get('contextual_multi_ads') != expected['contextual_multi_ads']:return False
    image_hash = ((expected.get('object_story_spec') or {}).get('link_data') or {}).get('image_hash')
    if image_hash:
        from .image_sourcing import valid_observed
        if not valid_observed(actual, expected, source_creative=source_creative):
            return False
    if image_hash and (((actual.get('object_story_spec') or {}).get('link_data') or {}).get('image_hash') != image_hash):
        return False
    if expected.get('object_story_spec') and not expected.get('asset_feed_spec'):
        def semantic_story(value):
            out=stable(value)
            if isinstance(out,dict):
                out={k:semantic_story(v) for k,v in out.items() if k not in {'video_id','image_hash'}}
            elif isinstance(out,list):out=[semantic_story(v) for v in out]
            return out
        wanted=copy.deepcopy(expected['object_story_spec']);observed=copy.deepcopy(actual.get('object_story_spec') or {})
        if wanted.get('instagram_user_id') and not observed.get('instagram_user_id'):
            observed['instagram_user_id']=actual.get('instagram_user_id')
        return semantic_story(observed)==semantic_story(wanted)
    if not expected.get('asset_feed_spec'):
        return (actual.get('object_story_id') or actual.get('effective_object_story_id'))==expected.get('object_story_id')
    existing_post = bool(expected.get('object_story_id'))
    if existing_post:
        if (actual.get('object_story_id') or actual.get('effective_object_story_id')) != expected['object_story_id']:return False
    else:
        actual_story=actual.get('object_story_spec') or {};wanted_story=expected.get('object_story_spec') or {}
        if actual_story.get('page_id')!=wanted_story.get('page_id'):return False
        if (actual.get('instagram_user_id') or actual_story.get('instagram_user_id'))!=wanted_story.get('instagram_user_id'):return False
    af=actual.get('asset_feed_spec') or {};ef=expected['asset_feed_spec']
    for key in set(ef)-{'videos','images'}:
        if existing_post and key == 'asset_customization_rules':
            # Graph readback may omit the two existing-post transport flags.
            def without_transport_flags(rules):
                return [{k:v for k,v in r.items() if k not in {'is_default','use_existing_post'}} for r in rules]
            if stable(without_transport_flags(af.get(key) or [])) != stable(without_transport_flags(ef[key])):return False
            continue
        if stable(af.get(key))!=stable(ef.get(key)):return False
    for kind in ['videos','images']:
        ar=af.get(kind) or [];er=ef.get(kind) or []
        if len(ar)!=len(er):return False
        def shape(row):
            out=stable(row);out.pop('video_id',None);out.pop('url',None);out.pop('thumbnail_hash',None);return out
        if sorted((json.dumps(shape(x), sort_keys=True) for x in ar))!=sorted((json.dumps(shape(x), sort_keys=True) for x in er)):return False
    return True


def video_slots(creative):
    feed=creative.get('asset_feed_spec') or {}
    if feed.get('videos'):
        rows={}
        for index,v in enumerate(feed['videos']):
            names=tuple(sorted(x['name'] for x in v.get('adlabels',[]))) or ('slot-'+str(index),)
            if names in rows:raise ValueError('ambiguous media slot labels')
            rows[names]=str(v['video_id'])
        return rows
    v=(creative.get('object_story_spec') or {}).get('video_data') or {}
    return {('direct',):str(v['video_id'])} if v.get('video_id') else {}


def rotate_literal_number_tokens(raw, old, new):
    """Move only the two number-dependent values; no re-encoding unrelated data."""
    for_source = {'utm_campaign': (old, new), 'utm_adgroup': (old + 'g01', new + 'g01')}
    chunks = []
    for chunk in raw.split('&'):
        key, sep, value = chunk.partition('=')
        change = for_source.get(unquote_plus(key))
        if change:
            if not sep or unquote_plus(value) != change[0]:
                raise ValueError('inherited destination tracking has conflicting source number')
            chunk = key + sep + quote_plus(change[1])
        chunks.append(chunk)
    return '&'.join(chunks)


PLACEMENT_MACRO = 'placement={{placement}}'


def _without_placement(query):
    kept, seen = [], False
    for segment in query.split('&') if query else []:
        key, sep, value = segment.partition('=')
        if unquote_plus(key).casefold() != 'placement':
            kept.append(segment)
            continue
        if seen or key != 'placement' or not sep or unquote_plus(value) != '{{placement}}':
            raise ValueError('conflicting placement parameter in source definition')
        seen = True
    return '&'.join(kept), seen


def _with_placement(query):
    return f'{query}&{PLACEMENT_MACRO}' if query else PLACEMENT_MACRO


def definition_creative(creative, story, tags, name, *, link_rotation=None):
    """Preserve Create ad and the source tracking location; never freeze its post."""
    oss=strip_output(copy.deepcopy(story))
    feed=strip_output(copy.deepcopy(creative.get('asset_feed_spec') or {}))
    ig=creative.get('instagram_user_id') or oss.get('instagram_user_id')
    if ig: oss['instagram_user_id']=ig
    source_tags=str(creative.get('url_tags') or '')
    source_tags_clean, tags_had_placement = _without_placement(source_tags)
    wanted_tags, _ = _without_placement(tags)
    wanted = dict(parse_qsl(wanted_tags, keep_blank_values=True))

    def destinations(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {'link', 'website_url'} and isinstance(item, str) and item and (
                    link_rotation or urlparse(item).scheme in {'https', 'http'}
                ):
                    yield value, key, item
                else:
                    yield from destinations(item)
        elif isinstance(value, list):
            for item in value:
                yield from destinations(item)

    links = list(destinations(oss)) + list(destinations(feed))
    queries = [_without_placement(urlparse(link).query) for _, _, link in links]
    website_had_placement = any(seen for _, seen in queries)
    if tags_had_placement and website_had_placement:
        raise ValueError('conflicting placement fields in source definition')
    placement_in_tags = tags_had_placement or (bool(source_tags_clean) and not website_had_placement)
    for (container, field, link), (query, _) in zip(links, queries, strict=True):
        parsed = urlparse(link)
        if link_rotation:
            from .shein_reference import validate_destination
            validate_destination(link)
            old, new, approved = link_rotation
            head, _, tail = link.partition('?')
            if head != approved:
                raise ValueError('inherited destination has an additional unresolved link')
            rotated = rotate_literal_number_tokens(query, old, new)
            _, fragment_mark, fragment = tail.partition('#')
            final_query = rotated if placement_in_tags else _with_placement(rotated)
            container[field] = head + ('?' + final_query if final_query else '') + fragment_mark + fragment
            continue
        else:
            q = dict(parse_qsl(query, keep_blank_values=True))
            if not source_tags:
                q.update(wanted)
            else:
                q.update({key: val for key, val in wanted.items() if key in q})
            rotated = urlencode(q)
        container[field] = urlunparse(parsed._replace(query=rotated if placement_in_tags else _with_placement(rotated)))
    vd=oss.get('video_data') or {}
    if vd.get('image_hash'):vd.pop('image_url',None)
    degrees=copy.deepcopy(creative.get('degrees_of_freedom_spec') or {})
    degrees.get('creative_features_spec',{}).pop('standard_enhancements',None)
    final_tags = (rotate_literal_number_tokens(source_tags_clean, *link_rotation[:2])
                  if link_rotation else wanted_tags if source_tags else '')
    if placement_in_tags:
        final_tags = _with_placement(final_tags)
    result={'name':name,'object_story_spec':oss,'url_tags':final_tags}
    if feed:result['asset_feed_spec']=feed
    if degrees:result['degrees_of_freedom_spec']=degrees
    if creative.get('media_sourcing_spec'):result['media_sourcing_spec']=strip_output(copy.deepcopy(creative['media_sourcing_spec']))
    if creative.get('contextual_multi_ads') is not None:result['contextual_multi_ads']=copy.deepcopy(creative['contextual_multi_ads'])
    return result
