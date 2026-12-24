"""Shared Engine binding by operation and account without replacing legacy lanes.

Eggbev quiz is installed for authenticated validate/plan only. The asset and
serving contract is deliberately not inferred from BOT, CAR or SHEIN.
"""
from __future__ import annotations

import re
from typing import Any

from .schema import Manifest, ManifestError

EGGBEV_DIRECT = 'Eggbev-US-CC-EN-DIRECT'
EGGBEV_BOT = 'Eggbev-US-CC-EN-BOT'
HOLD = 'Eggbev Direct is plan-only: verified Page, pixel, event and quiz tracking are required before enabling writes'


def _direct_policy(config: dict[str, Any]) -> dict[str, Any]:
    policy = (config.get('operation_accounts') or {}).get(EGGBEV_DIRECT) or {}
    if policy.get('admission') != 'PLAN_ONLY' or policy.get('write_enabled') is not False:
        raise ManifestError('Eggbev Direct operation binding is missing or not safely configured')
    return policy


def account_binding(config: dict[str, Any], operation: str, account_id: str) -> dict[str, Any] | None:
    if operation != EGGBEV_DIRECT:
        # Legacy consumers still see their original account mapping and credential migration policy.
        return (config.get('accounts') or {}).get(account_id)
    policy = _direct_policy(config)
    scoped = (policy.get('accounts') or {}).get(account_id)
    if not scoped or not scoped.get('thread_id'):
        raise ManifestError('account is not registered for Eggbev Direct')
    identity = policy.get('credential') or {}
    if (identity.get('app_key') != 'mgs-meta-app-1299247318762949'
            or identity.get('meta_app_id') != '1299247318762949'
            or identity.get('token_type') != 'business_integration_system_user_access_token'
            or identity.get('token_user_id') != '122095869861482193'
            or identity.get('token_item') != 'Meta BISU - CAR+SHEIN - Digital Trust - G001-G006'):
        raise ManifestError('Eggbev Direct requires the approved corporate Meta identity')
    return {
        **identity, 'operation': EGGBEV_DIRECT, 'account_id': account_id,
        'thread_id': scoped['thread_id'], 'write_enabled': False,
        'naming_policy': 'direct_quiz_pending_approval',
    }


def read_discord(path: str) -> dict[str, Any]:
    # Reuse the existing authenticated GET transport and rate limiter only.
    # SHEIN channel policy, request intake and campaign adapters are not involved.
    from .shein_channel_authority import _get
    return _get(path)


def verify_discord_origin(origin: Any, policy: dict[str, Any], thread_id: str) -> None:
    if not isinstance(origin, dict) or set(origin) != {'thread_id', 'message_id'}:
        raise ManifestError('Eggbev Direct requires exact Discord origin and human message IDs')
    message_id = origin['message_id']
    if (origin['thread_id'] != thread_id or not isinstance(message_id, str)
            or not re.fullmatch(r'[1-9][0-9]{16,19}', message_id)
            or not re.fullmatch(r'[1-9][0-9]{16,19}', thread_id)):
        raise ManifestError('Eggbev Direct account and Discord thread do not match')
    try:
        thread = read_discord(f'/channels/{thread_id}')
        if (thread.get('id') != thread_id or thread.get('guild_id') != policy['guild_id']
                or thread.get('parent_id') != policy['parent_channel_id'] or thread.get('type') not in {11, 12}):
            raise ManifestError('Eggbev Direct Discord thread identity mismatch')
        message = read_discord(f'/channels/{thread_id}/messages/{message_id}')
    except ManifestError:
        raise
    except (ValueError, OSError, KeyError, AttributeError) as exc:
        raise ManifestError('Eggbev Direct could not authenticate its Discord origin') from exc
    author = message.get('author') or {}
    if (message.get('id') != message_id or message.get('channel_id') != thread_id
            or message.get('webhook_id') or author.get('bot') or author.get('system')
            or author.get('id') not in policy['authorized_user_ids'] or message.get('type') not in {0, 19}):
        raise ManifestError('Eggbev Direct requires an authorized human message in the bound Discord thread')


def validate_direct_plan(manifest: Manifest, config: dict[str, Any]) -> None:
    policy = _direct_policy(config)
    accounts = {c.account_id for c in manifest.campaigns}
    if len(accounts) != 1:
        raise ManifestError('Eggbev Direct plan must use one account and its own Discord thread')
    binding = account_binding(config, EGGBEV_DIRECT, next(iter(accounts)))
    assert binding is not None
    modes = {campaign.mode for campaign in manifest.campaigns}
    if modes == {'pure_clone'}:
        from .eggbev_direct_clone_plan import validate as validate_clone_plan
        validate_clone_plan(manifest, binding, policy)
        return
    for campaign in manifest.campaigns:
        if campaign.app_key != binding['app_key']:
            raise ManifestError('Eggbev Direct app_key mismatch')
        if campaign.mode != 'from_zero_prestaged' or campaign.status != 'PAUSED':
            raise ManifestError('Eggbev Direct currently supports only a PAUSED from-zero plan; no clone or activation')
        if campaign.adset_create.get('destination_type') != 'WEBSITE':
            raise ManifestError('Eggbev Direct requires a WEBSITE destination')
        if any(re.search(r'\bpg_[0-9]+\b', name, re.I) for name in (campaign.name, campaign.adset_name)):
            raise ManifestError('Eggbev Direct cannot reuse BOT pg naming')
    origin = manifest.raw.get('discord_origin')
    verify_discord_origin(origin, policy, binding['thread_id'])
    if manifest.request_id != 'eggbev-direct-' + origin['message_id']:
        raise ManifestError('Eggbev Direct plan must be bound to its original message ID')


def reject_direct_origin_alias(manifest: Manifest, config: dict[str, Any]) -> None:
    if manifest.operation == EGGBEV_DIRECT:
        return
    policy = (config.get('operation_accounts') or {}).get(EGGBEV_DIRECT) or {}
    threads = {a['thread_id'] for a in (policy.get('accounts') or {}).values()}
    origin = manifest.raw.get('discord_origin')
    if (manifest.request_id.startswith('eggbev-direct-') or
            (isinstance(origin, dict) and origin.get('thread_id') in threads)):
        raise ManifestError('Eggbev Direct origin cannot be routed through another operation')


def require_live_writer(manifest: Manifest, config: dict[str, Any]) -> None:
    if manifest.operation == EGGBEV_DIRECT:
        from .eggbev_direct_publication import enabled, manifest_admitted
        if not (enabled(config) and manifest_admitted(manifest)):
            raise ManifestError(HOLD)
    reject_direct_origin_alias(manifest, config)
