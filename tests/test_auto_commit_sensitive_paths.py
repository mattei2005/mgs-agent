"""Regression checks for the watcher's exact reviewed-path exceptions."""
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WATCHER = ROOT / "scripts/auto-commit-watcher.sh"


class SensitivePathGuardTests(unittest.TestCase):
    def test_exact_eggbev_rollback_exclusion(self):
        target = ('data/ares/meta-ads/audit/eggbev-direct-three-1581019341489569915/'
                  'zeus-engine-integration/rollback/scripts/ares_campaign_v3/credential_routing.py')
        included = [target + '.copy', 'work/' + target,
                    target.replace('1581019341489569915', 'another'),
                    target.replace('credential_routing.py', 'other_credentials.txt'),
                    target.replace('credential_routing.py', 'engine.py'),
                    'scripts/ares_campaign_v3/credential_routing.py']
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(['git', 'init', '-q', directory], check=True)
            (Path(directory) / '.gitignore').write_text((ROOT / '.gitignore').read_text())
            for path in [target] + included:
                with self.subTest(path=path):
                    result = subprocess.run(['git', '-C', directory, 'check-ignore', '-q', '--', path])
                    self.assertEqual(result.returncode, 0 if path == target else 1)

    def test_exact_dr_rollback_exclusion(self):
        target = "reports/automation-recovery-b072e2d339b0565639ed5d4a/rollback/mgs_private_control_store.py"
        included = [target + ".other", "work/" + target,
                    target.replace("b072e2d339b0565639ed5d4a", "other"),
                    target.replace("mgs_private_control_store.py", "credentials.json"),
                    "scripts/mgs_private_control_store.py",
                    target.replace("rollback/", "rollback-other/")]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text((ROOT / ".gitignore").read_text())
            for path in [target] + included:
                with self.subTest(path=path):
                    result = subprocess.run(["git", "-C", directory, "check-ignore", "-q", "--", path], check=False)
                    self.assertEqual(result.returncode, 0 if path == target else 1)

    def test_exact_wrapper_exception_and_negative_paths(self):
        # Evaluate only variable declarations, never the persistent watcher.
        declarations = WATCHER.read_text().split(
            "# Não commitar artefatos/runtime state", 1
        )[0]
        predicate = '''
if printf '%s\\n' "$1" | grep -Ei "$SENSITIVE_PATH_REGEX" | grep -Eiv "$SENSITIVE_ALLOWLIST_REGEX" >/dev/null; then
    exit 1
else
    exit 0
fi
'''
        cases = {
            "scripts/mgs_sb_token_monitor_continuity.py": 0,
            "tests/test_sb_token_monitor_continuity.py": 0,
            "work/scripts/mgs_sb_token_monitor_continuity.py": 1,
            "work/tests/test_sb_token_monitor_continuity.py": 1,
            "scripts/mgs_sb_token_monitor_continuity.py.bak": 1,
            "tests/test_sb_token_monitor_continuity.py.bak": 1,
            "scripts/mgs_sb_token_monitor_continuity_other.py": 1,
            "tests/test_sb_token_monitor_continuity_other.py": 1,
            "scripts/mgs_sb_token_monitor_continuity.json": 1,
            "tests/test_sb_token_monitor_continuity.json": 1,
            "scripts/sb_token_monitor_credentials.json": 1,
            "scripts/ares_campaign_v3/credential_routing.py": 0,
            "work/scripts/ares_campaign_v3/credential_routing.py": 1,
            "scripts/ares_campaign_v3/credential_routing.py.bak": 1,
            "scripts/ares_campaign_v3/credential_routing_other.py": 1,
            "scripts/ares_campaign_v3/credentials.json": 1,
            "skills/content-publish-wordpress/scripts/resolve-credentials.sh": 0,
            "work/skills/content-publish-wordpress/scripts/resolve-credentials.sh": 1,
            "skills/content-publish-wordpress/scripts/resolve-credentials.sh.bak": 1,
            "skills/content-publish-wordpress/scripts/other-credentials.sh": 1,
            "data/credentials.json": 1,
            "data/token.json": 1,
            "data/password.json": 1,
            "data/mgs-router-favicon-private-indexing-receipt.json": 0,
            "data/mgs-router-favicon-private-indexing-validation.json": 0,
            "docs/mgs-private-panels-indexing-policy.md": 0,
            "work/data/mgs-router-favicon-private-indexing-receipt.json": 1,
            "data/mgs-router-favicon-private-indexing-receipt.json.bak": 1,
            "data/mgs-router-favicon-private-indexing-other.json": 1,
            "work/docs/mgs-private-panels-indexing-policy.md": 1,
            "docs/mgs-private-panels-indexing-policy.md.bak": 1,
            "docs/other-private-policy.md": 1,
            "data/private.key": 1,
            ".env": 1,
            "tests/test_sb_token_ack_authorization.py": 0,
            "work/tests/test_sb_token_ack_authorization.py": 1,
            "tests/test_sb_token_ack_authorization.py.bak": 1,
            "tests/test_sb_token_ack_authorization_other.py": 1,
            "tests/live_token.json": 1,
            "profiles/zeus-skills/ops/onepassword-service-account-vault-operations/SKILL.md": 0,
            "profiles/zeus-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations.md": 0,
            "work/profiles/zeus-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations.md": 1,
            "profiles/zeus-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations.md.bak": 1,
            "profiles/zeus-skills/growth/adspower-segurador-token-collector/references/other-operations.md": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations.md": 0,
            "work/profiles/ares-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations.md": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations.md.bak": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/references/pc1-remote-adspower-operations-other.md": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/references/live-token.json": 1,
            "profiles/zeus-skills/growth/adspower-segurador-token-collector/references/live-token.json": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/SKILL.md": 0,
            "work/profiles/ares-skills/growth/adspower-segurador-token-collector/SKILL.md": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/SKILL.md.bak": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/live-token.json": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/credentials.json": 1,
            "profiles/ares-skills/growth/adspower-segurador-token-collector/references/other.md": 1,
            "reports/codex-rootcause-20261016-1560486954515046455-evidence/staged/agent/credential_pool.py": 0,
            "work/reports/codex-rootcause-20261016-1560486954515046455-evidence/staged/agent/credential_pool.py": 1,
            "reports/codex-rootcause-20261016-1560486954515046455-evidence/staged/agent/credential_pool.py.bak": 1,
            "reports/codex-rootcause-20261016-1560486954515046455-evidence/staged/agent/other_credentials.py": 1,
            "reports/codex-rootcause-20261016-1560486954515046455-evidence/staged/agent/credentials.json": 1,
            "reports/codex-rootcause-20261016-1560486954515046455-evidence/staged/agent/token.json": 1,
            "profiles/zeus-skills/ops/google-drive-agent-automation/references/private-vps-owner-connector.md": 0,
            "work/profiles/zeus-skills/ops/google-drive-agent-automation/references/private-vps-owner-connector.md": 1,
            "profiles/zeus-skills/ops/google-drive-agent-automation/references/private-vps-owner-connector.md.bak": 1,
            "profiles/zeus-skills/ops/google-drive-agent-automation/references/private-vps-owner-connector-other.md": 1,
            "profiles/zeus-skills/ops/google-drive-agent-automation/references/private-owner.json": 1,
            "profiles/zeus-skills/ops/google-drive-agent-automation/references/credentials.json": 1,
            "profiles/zeus-skills/ops/google-drive-agent-automation/references/token.json": 1,
            "data/ares/creative-ops/30tb-archive/owner-connector/private-https-recovery-1562905531394301997.json": 0,
            "work/data/ares/creative-ops/30tb-archive/owner-connector/private-https-recovery-1562905531394301997.json": 1,
            "data/ares/creative-ops/30tb-archive/owner-connector/private-https-recovery-1562905531394301997.json.bak": 1,
            "data/ares/creative-ops/30tb-archive/owner-connector/private-https-recovery-other.json": 1,
            "data/ares/creative-ops/30tb-archive/owner-connector/credentials.json": 1,
            "scripts/mgs_private_backup_transport.py": 0,
            "tests/test_private_backup_transport.py": 0,
            "work/scripts/mgs_private_backup_transport.py": 1,
            "work/tests/test_private_backup_transport.py": 1,
            "scripts/mgs_private_backup_transport.py.bak": 1,
            "tests/test_private_backup_transport.py.bak": 1,
            "scripts/mgs_private_backup_transport_other.py": 1,
            "tests/test_private_backup_transport_other.py": 1,
            "scripts/private_backup_credentials.json": 1,
            "tests/private_backup_token.json": 1,
            "scripts/mgs_private_control_store.py": 0,
            "tests/test_private_control_store.py": 0,
            "scripts/mgs_private_drive_http.py": 0,
            "work/scripts/mgs_private_control_store.py": 1,
            "work/tests/test_private_control_store.py": 1,
            "work/scripts/mgs_private_drive_http.py": 1,
            "scripts/mgs_private_control_store.py.bak": 1,
            "tests/test_private_control_store.py.bak": 1,
            "scripts/mgs_private_drive_http.py.bak": 1,
            "scripts/mgs_private_control_store_other.py": 1,
            "tests/test_private_control_store_other.py": 1,
            "scripts/mgs_private_drive_http_other.py": 1,
            "scripts/private_control_credentials.json": 1,
            "data/private_control_token.json": 1,
            "scripts/mgs_private_backup_upload.py": 0,
            "tests/test_private_backup_upload.py": 0,
            "work/scripts/mgs_private_backup_upload.py": 1,
            "work/tests/test_private_backup_upload.py": 1,
            "scripts/mgs_private_backup_upload.py.bak": 1,
            "tests/test_private_backup_upload.py.bak": 1,
            "scripts/mgs_private_backup_upload_other.py": 1,
            "tests/test_private_backup_upload_other.py": 1,
            "scripts/private_backup_upload_credentials.json": 1,
            "data/private_backup_upload_token.json": 1,
            "tests/test_private_control_scope.py": 0,
            "work/tests/test_private_control_scope.py": 1,
            "tests/test_private_control_scope.py.bak": 1,
            "tests/test_private_control_scope_other.py": 1,
            "tests/private_control_scope_credentials.json": 1,
            "tests/private_control_scope_token.json": 1,
            "scripts/mgs_private_stock_transport.py": 0,
            "work/scripts/mgs_private_stock_transport.py": 1,
            "scripts/mgs_private_stock_transport.py.bak": 1,
            "scripts/mgs_private_stock_transport_other.py": 1,
            "scripts/private_stock_credentials.json": 1,
            "data/private_stock_token.json": 1,
            "data/ares/creative-ops/executions/intake-1565379383017873569/mgs_private_stock_transport.py.last.json": 0,
            "work/data/ares/creative-ops/executions/intake-1565379383017873569/mgs_private_stock_transport.py.last.json": 1,
            "data/ares/creative-ops/executions/intake-1565379383017873569/mgs_private_stock_transport.py.last.json.bak": 1,
            "data/ares/creative-ops/executions/intake-1565379383017873569/mgs_private_stock_transport.py.other.json": 1,
            "data/ares/creative-ops/executions/intake-other/mgs_private_stock_transport.py.last.json": 1,
            "data/ares/creative-ops/executions/intake-1565379383017873569/private_credentials.json": 1,
            "data/ares/creative-ops/executions/intake-1565379383017873569/token.json": 1,
            "docs/finance-meta-read-credential.md": 0,
            "work/docs/finance-meta-read-credential.md": 1,
            "docs/finance-meta-read-credential.md.bak": 1,
            "docs/finance-meta-read-credential-other.md": 1,
            "docs/finance-meta-read-credential.json": 1,
            "docs/finance-meta-token.json": 1,
            "docs/credentials.json": 1,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-before.json": 0,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-after.json": 0,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-request.json": 0,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-validation.json": 0,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-validation-corrected.json": 0,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-write-response.json": 0,
            "work/reports/vagaaqui-cloudflare-1567024655431245884/token-policy-before.json": 1,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-before.json.bak": 1,
            "reports/vagaaqui-cloudflare-1567024655431245884/token-policy-other.json": 1,
            "reports/vagaaqui-cloudflare-other/token-policy-before.json": 1,
            "reports/vagaaqui-cloudflare-1567024655431245884/token.json": 1,
            "reports/vagaaqui-cloudflare-1567024655431245884/credentials.json": 1,
            "tests/test_ares_credential_metadata.py": 0,
            "work/tests/test_ares_credential_metadata.py": 1,
            "tests/test_ares_credential_metadata.py.bak": 1,
            "tests/test_ares_credential_metadata_other.py": 1,
            "tests/test_ares_credential_metadata.json": 1,
            "tests/ares_credentials.json": 1,
            "tests/ares_token.json": 1,
            "tests/test_sb_token_monitor_auth_readiness.py": 0,
            "work/tests/test_sb_token_monitor_auth_readiness.py": 1,
            "tests/test_sb_token_monitor_auth_readiness.py.bak": 1,
            "tests/test_sb_token_monitor_auth_readiness_other.py": 1,
            "tests/test_sb_token_monitor_auth_readiness.json": 1,
            "tests/sb_token_monitor_credentials.json": 1,
            "tests/sb_token_monitor_token.json": 1,
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                result = subprocess.run(
                    ["bash", "-s", "--", path],
                    input=declarations + predicate,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, expected)

    def test_bash_syntax(self):
        subprocess.run(["bash", "-n", str(WATCHER)], check=True)

    def test_exact_active_kanban_candidate_exclusion(self):
        ignored = [
            "work/t_7ab9e9ba/candidate/scripts/mgs_private_backup_upload.py",
            "work/t_7ab9e9ba/candidate/tests/test_private_control_scope.py",
            "work/t_7ab9e9ba/candidate/scripts/shein_grouped_media.py",
        ]
        included = [
            "work/t_7ab9e9ba/image-tests.txt",
            "work/t_7ab9e9ba/candidate-other/scripts/mgs_private_backup_upload.py",
            "work/other/candidate/scripts/mgs_private_backup_upload.py",
            "scripts/mgs_private_backup_upload.py",
            "tests/test_private_control_scope.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_active_sourcing_stage_and_rollback_exclusions(self):
        ignored = [
            "work/t_9bf5723f/stage/tests/test_private_backup_transport.py",
            "work/t_9bf5723f/stage/tests/test_sb_token_ack_authorization.py",
            "work/t_9bf5723f/stage/ares_campaign_v3/shein_general.py",
            "work/t_9bf5723f/rollback/ares_campaign_v3/engine.py",
        ]
        included = [
            "work/t_9bf5723f/baseline-hashes.json",
            "work/t_9bf5723f/regression-stage.json",
            "work/t_9bf5723f/stage-other/tests/test_private_backup_transport.py",
            "work/t_9bf5723f/rollback-other/ares_campaign_v3/engine.py",
            "work/other/stage/tests/test_private_backup_transport.py",
            "work/other/rollback/ares_campaign_v3/engine.py",
            "tests/test_private_backup_transport.py",
            "scripts/ares_campaign_v3/engine.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_local_meta_fleet_preflight_exclusion(self):
        base = "reports/meta-app-fleet-1566805898364584050/"
        ignored = [base + "b013-credential-preflight.json"]
        included = [
            base + "final-verification.json",
            base + "b013-credential-preflight.json.other",
            base + "b012-credential-preflight.json",
            "reports/meta-app-fleet-other/b013-credential-preflight.json",
            "work/" + base + "b013-credential-preflight.json",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_local_meta_holder_receipt_exclusions(self):
        base = "reports/meta-b0015-token-1568291734985646181/"
        ignored = [
            base + "cross-token-check.json",
            base + "report-readback.json",
            base + "scheduled-recovery.json",
            base + "validation.json",
        ]
        included = [
            base + "other-token.json",
            base + "credentials.json",
            base + "validation.json.other",
            "reports/meta-b0015-token-other/validation.json",
            "work/" + base + "validation.json",
            "scripts/monitor-meta-app-roles.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_local_fleet_audit_receipt_exclusions(self):
        base = "reports/fleet-token-1568297168245362822/"
        ignored = [base + "results.jsonl", base + "summary.json"]
        included = [
            base + "credentials.json",
            base + "other-token.json",
            base + "summary.json.other",
            "reports/fleet-token-other/summary.json",
            "work/" + base + "summary.json",
            "scripts/monitor-meta-app-roles.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_local_b013_subscription_receipt_exclusion(self):
        base = "reports/b013-delivery-audit-1569737162293911624/"
        ignored = [base + "app-webhook-readback.json"]
        included = [
            base + "drip-progress.json",
            base + "other-webhook.json",
            base + "credentials.json",
            base + "app-webhook-readback.json.other",
            "reports/b013-delivery-audit-other/app-webhook-readback.json",
            "work/" + base + "app-webhook-readback.json",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_maintenance_staging_exclusion(self):
        base = "data/ares/meta-ads/audit/maintenance/t_ee2d9949/"
        ignored = [
            base + "staging/scripts/mgs_private_backup_upload.py",
            base + "staging/tests/test_ares_credential_metadata.py",
            base + "staging/scripts/ares_campaign_v3/engine.py",
        ]
        included = [
            base + "HANDOFF.md",
            base + "staging-other/scripts/mgs_private_backup_upload.py",
            "data/ares/meta-ads/audit/maintenance/other/staging/scripts/mgs_private_backup_upload.py",
            "work/" + base + "staging/scripts/mgs_private_backup_upload.py",
            "scripts/mgs_private_backup_upload.py",
            "tests/test_ares_credential_metadata.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_eggbev_maintenance_isolated_exclusion(self):
        base = "data/ares/meta-ads/audit/maintenance/t_247b861d/"
        ignored = [
            base + "isolated/scripts/mgs_private_backup_transport.py",
            base + "isolated/tests/test_sb_token_ack_authorization.py",
            base + "isolated/scripts/ares_campaign_v3/engine.py",
        ]
        included = [
            base + "HANDOFF.md",
            base + "isolated-other/scripts/mgs_private_backup_transport.py",
            "data/ares/meta-ads/audit/maintenance/other/isolated/scripts/mgs_private_backup_transport.py",
            "work/" + base + "isolated/scripts/mgs_private_backup_transport.py",
            "scripts/mgs_private_backup_transport.py",
            "tests/test_sb_token_ack_authorization.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_cross_account_maintenance_staged_exclusion(self):
        base = "data/ares/meta-ads/audit/maintenance/t_e524bad0/"
        ignored = [
            base + "staged/scripts/mgs_private_backup_transport.py",
            base + "staged/tests/test_ares_credential_metadata.py",
            base + "staged/scripts/ares_campaign_v3/engine.py",
        ]
        included = [
            base + "launch.py",
            base + "staged-other/scripts/mgs_private_backup_transport.py",
            "data/ares/meta-ads/audit/maintenance/other/staged/scripts/mgs_private_backup_transport.py",
            "work/" + base + "staged/scripts/mgs_private_backup_transport.py",
            "scripts/mgs_private_backup_transport.py",
            "tests/test_ares_credential_metadata.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_active_intake_journal_exclusions(self):
        base = (
            "data/ares/creative-ops/executions/intake-1571355399272145028/"
            "recovery-1571372290707562638/"
        )
        ignored = [
            base + "last-private-result.json",
            base + "private-journal.json",
            base + "private-progress.json",
            base + "private-journal-before-negative-intent-reconciliation.json",
        ]
        included = [
            base + "phase.json",
            base + "move-plan.json",
            base + "private-credentials.json",
            base + "private-progress.json.other",
            base + "private-journal-before-negative-intent-reconciliation.json.other",
            base + "private-journal-before-other-reconciliation.json",
            base.replace("1571372290707562638", "other") + "private-journal-before-negative-intent-reconciliation.json",
            "work/" + base + "private-journal-before-negative-intent-reconciliation.json",
            base.replace("1571372290707562638", "other") + "private-progress.json",
            "work/" + base + "private-progress.json",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_cross_account_foreground_backup_exclusion(self):
        base = "data/ares/meta-ads/audit/maintenance/t_e524bad0/"
        ignored = [base + "foreground-before-install/tests/test_ares_credential_metadata.py",
                   base + "foreground-before-install/scripts/ares_campaign_v3/engine.py"]
        included = [base + "foreground-before-install-other/tests/test_ares_credential_metadata.py",
                    base + "credentials.txt", base + "foreground_install.py",
                    base.replace("t_e524bad0", "other") + "foreground-before-install/tests/test_ares_credential_metadata.py",
                    "work/" + ignored[0], "tests/test_ares_credential_metadata.py"]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text((ROOT / ".gitignore").read_text())
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(["git", "-C", directory, "check-ignore", "-q", "--", path], check=False)
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)

    def test_exact_local_duplicate_reader_receipt_exclusion(self):
        target = "data/storage-work-duplicates-1571695234532778046/private-reader-recovery.json"
        included = [target + ".other", "work/" + target,
                    target.replace("1571695234532778046", "other"),
                    target.replace("private-reader-recovery.json", "credentials.json"),
                    target.replace("private-reader-recovery.json", "review-final.json")]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text((ROOT / ".gitignore").read_text())
            for path in [target] + included:
                with self.subTest(path=path):
                    result = subprocess.run(["git", "-C", directory, "check-ignore", "-q", "--", path], check=False)
                    self.assertEqual(result.returncode, 0 if path == target else 1)

    def test_exact_own_metadata_baseline_exclusion(self):
        target = "data/ares/meta-ads/audit/maintenance/bot-self-metadata-1571975883286257726/baseline/tests/test_ares_credential_metadata.py"
        included = [target + ".other", "work/" + target,
                    target.replace("1571975883286257726", "other"),
                    target.replace("test_ares_credential_metadata.py", "credentials.txt"),
                    target.replace("baseline/tests", "baseline-other/tests"),
                    "tests/test_ares_credential_metadata.py"]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text((ROOT / ".gitignore").read_text())
            for path in [target] + included:
                with self.subTest(path=path):
                    result = subprocess.run(["git", "-C", directory, "check-ignore", "-q", "--", path], check=False)
                    self.assertEqual(result.returncode, 0 if path == target else 1)

    def test_exact_route_rollback_exclusion(self):
        target = "data/ares/meta-ads/audit/maintenance/eggbev03-route-cutover-1571996433999990885/credential-routing-before-parent-name-fix.py"
        included = [target + ".other", "work/" + target,
                    target.replace("1571996433999990885", "other"),
                    target.replace("credential-routing-before-parent-name-fix.py", "credentials.txt"),
                    "scripts/ares_campaign_v3/credential_routing.py"]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text((ROOT / ".gitignore").read_text())
            for path in [target] + included:
                with self.subTest(path=path):
                    result = subprocess.run(["git", "-C", directory, "check-ignore", "-q", "--", path], check=False)
                    self.assertEqual(result.returncode, 0 if path == target else 1)

    def test_exact_local_sb_preflight_exclusions(self):
        # Ignore only these local evidence artifacts, not sibling code or
        # similarly named files. No production file or secret is read.
        base = "work/sb-shein-adaccounts-1556517376651169892/"
        ignored = [
            base + "credential-preflight-safe.json",
            base + "new-credential-preflight-safe.json",
        ]
        included = [
            base + "account-final-verification.json",
            base + "credential-preflight-safe.json.other",
            "work/other/credential-preflight-safe.json",
            "work/other/new-credential-preflight-safe.json",
            base + "sb_apply_confirmed.py",
        ]
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            (Path(directory) / ".gitignore").write_text(
                (ROOT / ".gitignore").read_text()
            )
            for path in ignored + included:
                with self.subTest(path=path):
                    result = subprocess.run(
                        ["git", "-C", directory, "check-ignore", "-q", "--", path],
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0 if path in ignored else 1)


if __name__ == "__main__":
    unittest.main()
