"""Interpret editorial review separately from authorized campaign status writes."""
from datetime import datetime
from pathlib import Path
import json

POLICY = Path('data/ares/meta-ads/policies/meta-ad-review-observation-policy.json')


def read_policy(base):
    policy = json.loads((base / POLICY).read_text())
    rules = policy['rules']
    if not (policy['schema_version'] == 1 and policy['policy_id'] == 'ares.meta.ad-review.observation-only'
            and policy['authority']['author_id'] == '344196393512075265'
            and all(rules.get(k) is True for k in (
                'editorial_feedback_is_observation_not_local_gate',
                'apply_authorized_campaign_status_even_if_ads_disapproved',
                'never_change_ads_or_request_review_based_on_feedback_alone',
                'respect_platform_write_refusal_and_serving_restriction',
                'preserve_technical_qa_and_all_other_gates'))):
        raise ValueError('invalid editorial observation policy')
    return policy


def rejection_only(issue, row, now):
    """Forgive only proven ad-level rejection here, not a missing serving path for other reasons."""
    if not issue or issue.get('reason') != 'no_active_ad_path':
        return False
    ready_sets = {s['id'] for s in row['adsets']['data']
        if s.get('configured_status') == 'ACTIVE' and not s.get('issues_info')
        and s.get('effective_status') not in {'DISAPPROVED','WITH_ISSUES','ARCHIVED','DELETED'}
        and (not s.get('start_time') or datetime.fromisoformat(s['start_time']) <= now)
        and (not s.get('end_time') or datetime.fromisoformat(s['end_time']) > now)}
    eligible = [a for a in row['ads']['data'] if a.get('configured_status') == 'ACTIVE' and a['adset_id'] in ready_sets]
    return bool(eligible) and all(a.get('effective_status') == 'DISAPPROVED' and not a.get('issues_info') for a in eligible)
