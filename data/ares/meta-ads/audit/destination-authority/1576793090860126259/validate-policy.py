"""Offline documentation checks; never calls Meta or destination websites."""
import collections
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path('/root/mgs-agent')
AUDIT = ROOT / 'data/ares/meta-ads/audit/destination-authority/1576793090860126259'
POLICY = ROOT / 'data/ares/meta-ads/policies/mavroa-yolokfx-lp-destination-authority.json'
OPERATION = ROOT / 'data/ares/meta-ads/operations/SHEIN-US-DIRECT.json'
MATRIX = ROOT / 'context/permissions-matrix.md'
SKILL = Path('/root/.hermes/profiles/ares/skills/growth/direct-traffic-shein-operations/SKILL.md')
KEY = 'ares.shein.mavroa-yolokfx.lp-destination-authority'
MESSAGE = '1576793090860126259'
p = json.loads(POLICY.read_text())
assert p['status'] == 'ACTIVE'
assert p['authority']['approved_by'] == '344196393512075265'
assert p['authority']['source_message_id'] == MESSAGE
assert p['canonical_key'] == KEY
assert p['allowed_request_actions'] == ['create', 'duplicate', 'clone']
assert p['repeat_ceo_approval_required_for_listed_destinations'] is False
assert p['repeat_ceo_campaign_approval_required_within_existing_delegation'] is False
actual = {}
counts = collections.Counter()
urls = []
for row in p['destinations']:
    identity = (row['account_family'], row['manager_code'])
    assert identity not in actual
    actual[identity] = {v: row[v] for v in ['V1', 'V2', 'V3']}
    for version in ['V1', 'V2', 'V3']:
        url = row[version]
        parsed = urlsplit(url)
        assert parsed.scheme == 'https' and parsed.hostname
        assert parsed.username is None and parsed.password is None
        assert not parsed.query and not parsed.fragment
        urls.append(url)
        counts[row['account_family']] += 1
expected = {
    (family, f'G{i:03d}'): {
        f'V{v}': f'https://{host}/quiz/us/sh{v}-g{i:03d}/' for v in range(1, 4)
    }
    for family, host in [('Mavroa', 'lp-mav.com'), ('Yolokfx', 'lp-yolo.com')]
    for i in range(1, 7)
}
assert actual == expected
assert len(urls) == len(set(urls)) == 36
assert counts == {'Mavroa': 18, 'Yolokfx': 18}
operation = json.loads(OPERATION.read_text())
old_operation = json.loads((AUDIT / 'before-1-SHEIN-US-DIRECT.json').read_text())
remaining_operation = dict(operation)
pointer = remaining_operation.pop('campaign_destination_authority')
assert remaining_operation == old_operation, 'Unrelated operation data changed'
assert (ROOT / pointer['canonical_source']).resolve() == POLICY.resolve()
assert pointer['canonical_key'] == KEY and pointer['authority_message_id'] == MESSAGE
assert p['requester_and_account_authority_source'].split('#/')[1] in operation
assert p['campaign_authority_source'].split('#/')[1] in operation
matrix_before = (AUDIT / 'before-0-permissions-matrix.md').read_text()
matrix_now = MATRIX.read_text()
start = matrix_now.index('### Destinos de campanha Mavroa/Yolokfx — autorização permanente\n')
end = matrix_now.index('### SHEIN — SLA de desempenho não expira autorização', start)
assert matrix_now[:start] + matrix_now[end:] == matrix_before
assert POLICY.name in matrix_now
skill_before = (AUDIT / 'before-2-SKILL.md').read_text()
skill_now = SKILL.read_text()
addition = 'Destinos Mavroa/Yolokfx sem novo OK: `SHEIN-US-DIRECT.json#/campaign_destination_authority` (Rodolfo `1576793090860126259`); ler política vinculada antes de criar/duplicar/clonar.\n\n'
assert skill_now.replace(addition, '', 1) == skill_before
registry = json.loads((ROOT / 'data/knowledge-registry.json').read_text())
entries = [e for e in registry['entries'] if e['canonical_key'] == KEY and e['status'] == 'active']
assert len(entries) == 1
assert (ROOT / entries[0]['canonical_source']).resolve() == POLICY.resolve()
files = [POLICY, OPERATION, MATRIX, SKILL, ROOT / 'data/knowledge-registry.json', Path(__file__)]
inventory = [{'path': str(f), 'sha256': hashlib.sha256(f.read_bytes()).hexdigest(), 'bytes': f.stat().st_size} for f in files]
result = {
    'status': 'PASS',
    'validated_at': datetime.now(timezone.utc).isoformat(),
    'source_message_id': MESSAGE,
    'canonical_key': KEY,
    'unique_urls': len(urls),
    'urls_by_family': dict(counts),
    'family_manager_bindings': len(actual),
    'single_active_registry_entry': True,
    'operation_delta_only_policy_pointer': True,
    'matrix_delta_only_authority_section': True,
    'skill_delta_only_route_pointer': True,
    'destination_navigation_performed': False,
    'meta_api_or_campaign_writes_performed': False,
    'account_profiles_or_site_catalog_mutated': False,
    'changed_file_inventory': inventory,
}
out = AUDIT / 'validation-inventory.json'
assert not out.exists(), 'Preserve first validation evidence; do not overwrite'
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'changed_file_inventory'}, ensure_ascii=False))
