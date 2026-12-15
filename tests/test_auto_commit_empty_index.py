"""Exercise the real persistent watcher in isolated local Git repositories."""
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WATCHER = ROOT / "scripts/auto-commit-watcher.sh"
EGGBEV_ROLLBACK = ('data/ares/meta-ads/audit/eggbev-direct-three-1581019341489569915/'
                   'zeus-engine-integration/rollback/scripts/ares_campaign_v3/credential_routing.py')
LOCAL_SMS_PILOT = ('scripts/eggbev-sms-private-pilot.py',
                   'tests/eggbev-sms-private-pilot-native.php',
                   'tests/test_eggbev_sms_private_pilot.py')


class EmptyIndexWatcherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "repo"
        self.bin = self.base / "bin"
        self.bin.mkdir()
        git_path = shutil.which("git")
        assert git_path is not None
        self.real_git = git_path
        self.log = self.base / "watcher.log"
        self.git("init", "-q", "-b", "main", str(self.repo), cwd=self.base)
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("commit", "-q", "--allow-empty", "-m", "baseline")
        self.initial = self.git("rev-parse", "HEAD")
        # Deterministic inotify source; status/add/commit are still real Git.
        self.executable("inotifywait", "#!/bin/bash\nsleep 0.2\nprintf 'MODIFY\\n'\nsleep 20\n")
        self.env = dict(os.environ, PATH=str(self.bin) + os.pathsep + os.environ["PATH"],
                        MGS_AUTOCOMMIT_REPO_DIR=str(self.repo),
                        MGS_AUTOCOMMIT_LOG_FILE=str(self.log),
                        MGS_AUTOCOMMIT_BATCH_TARGET="1", MGS_AUTOCOMMIT_MAX_FILE_BYTES="1000")

    def executable(self, name, content):
        path = self.bin / name
        path.write_text(content)
        path.chmod(0o700)

    def git(self, *args, cwd=None):
        return subprocess.run([self.real_git, *args], cwd=cwd or self.repo,
                              text=True, capture_output=True, check=True).stdout.strip()

    def run_until(self, marker):
        process = subprocess.Popen(["bash", str(WATCHER)], env=self.env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.monotonic() + 10
            text = ""
            while time.monotonic() < deadline:
                text = self.log.read_text() if self.log.exists() else ""
                if marker in text:
                    self.assertIsNone(process.poll(), text)
                    return text
                if process.poll() is not None:
                    self.fail("Watcher exited: " + text + process.communicate()[1])
                time.sleep(0.05)
            self.fail("Watcher timed out: " + text)
        finally:
            if process.poll() is None:
                process.terminate()
            process.communicate(timeout=10)

    def test_vanished_untracked_file_is_noop_not_commit_error(self):
        (self.repo / "queue.sqlite3-wal").write_text("transient")
        self.executable("git", f'''#!/bin/bash
if [[ "$1" == add && "${{@: -1}}" == queue.sqlite3-wal ]]; then
    rm -- queue.sqlite3-wal
fi
exec {self.real_git} "$@"
''')
        text = self.run_until("Sem alterações staged após reconciliação, skipping")
        self.assertNotIn("ERRO no commit", text)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_dr_rollback_preserved_while_normal_file_commits(self):
        self.assert_rollback_preserved_while_normal_file_commits(
            "reports/automation-recovery-b072e2d339b0565639ed5d4a/rollback/mgs_private_control_store.py")

    def test_eggbev_rollback_preserved_while_normal_file_commits(self):
        self.assert_rollback_preserved_while_normal_file_commits(EGGBEV_ROLLBACK)

    def assert_rollback_preserved_while_normal_file_commits(self, target):
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        p = self.repo / target
        p.parent.mkdir(parents=True)
        p.write_text("rollback fixture")
        (self.repo / "normal.txt").write_text("normal")
        self.run_until("Commit OK:")
        self.assertEqual(p.read_text(), "rollback fixture")
        self.assertEqual(self.git("ls-files", "--", target), "")
        self.assertIn("normal.txt", self.git("ls-files"))

    def test_eggbev_sibling_backup_is_still_blocked(self):
        (self.repo / '.gitignore').write_text((ROOT / '.gitignore').read_text())
        p = self.repo / (EGGBEV_ROLLBACK + '.copy')
        p.parent.mkdir(parents=True)
        p.write_text('sibling fixture')
        text = self.run_until('sensitive: ' + EGGBEV_ROLLBACK + '.copy')
        self.assertIn('BLOQUEADO:', text)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.initial)
        self.assertEqual(self.git('diff', '--cached', '--name-only'), '')

    def test_bound_sms_pilot_stays_local_and_normal_source_commits(self):
        self.env['MGS_AUTOCOMMIT_MAX_FILE_BYTES'] = '99000000'
        (self.repo / '.gitignore').write_text((ROOT / '.gitignore').read_text())
        for name in LOCAL_SMS_PILOT:
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('bound pilot fixture')
        (self.repo / 'normal.txt').write_text('normal fixture')
        self.run_until('Commit OK:')
        self.assertIn('normal.txt', self.git('ls-files'))
        for name in LOCAL_SMS_PILOT:
            self.assertEqual((self.repo / name).read_text(), 'bound pilot fixture')
            self.assertEqual(self.git('ls-files', '--', name), '')

    def test_bound_sms_pilot_sibling_and_auth_dump_still_block(self):
        (self.repo / '.gitignore').write_text((ROOT / '.gitignore').read_text())
        sibling = LOCAL_SMS_PILOT[0] + '.copy'
        dump = 'scripts/eggbev-sms-token.json'
        for name in (sibling, dump):
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('synthetic fixture')
        text = self.run_until('sensitive: ' + dump)
        self.assertIn('sensitive: ' + sibling, text)
        self.assertEqual(self.git('rev-parse', 'HEAD'), self.initial)
        self.assertEqual(self.git('diff', '--cached', '--name-only'), '')

    def test_existing_file_staging_failure_stays_error(self):
        (self.repo / "normal.txt").write_text("pending")
        (self.repo / ".git/index.lock").write_text("")
        text = self.run_until("ERRO no commit: staging falhou")
        self.assertNotIn("Sem alterações staged", text)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertTrue((self.repo / "normal.txt").exists())

    def test_real_commit_failure_stays_error_with_staged_content(self):
        (self.repo / "normal.txt").write_text("pending")
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o700)
        text = self.run_until("ERRO no commit (talvez nada novo)")
        self.assertNotIn("Sem alterações staged", text)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "normal.txt")

    def test_large_only_stays_local_and_guarded(self):
        path = self.repo / "large.json"
        path.write_text("x" * 1000)
        text = self.run_until("Nenhum path elegível após guardrails, skipping")
        self.assertIn("SKIP-LARGE", text)
        self.assertNotIn("ERRO no commit", text)
        self.assertTrue(path.exists())
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)

    def test_normal_file_commits_while_large_file_stays_local(self):
        (self.repo / "normal file.txt").write_text("valid")
        (self.repo / "large.json").write_text("x" * 1000)
        text = self.run_until("Commit OK:")
        self.assertNotIn("ERRO no commit", text)
        self.assertNotEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), "normal file.txt")
        self.assertTrue((self.repo / "large.json").exists())

    def test_reviewed_route_source_commits_and_rollback_stays_local(self):
        source = "scripts/ares_campaign_v3/credential_routing.py"
        rollback = "data/ares/meta-ads/audit/maintenance/eggbev03-route-cutover-1571996433999990885/credential-routing-before-parent-name-fix.py"
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        for relative in (source, rollback):
            path = self.repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# synthetic source fixture only\n")
        self.run_until("Commit OK:")
        tracked = self.git("ls-files").splitlines()
        self.assertIn(source, tracked)
        self.assertNotIn(rollback, tracked)
        self.assertEqual((self.repo / rollback).read_text(), "# synthetic source fixture only\n")

    def test_route_sibling_remains_blocked_and_unstaged(self):
        path = self.repo / "scripts/ares_campaign_v3/credential_routing_other.py"
        path.parent.mkdir(parents=True)
        path.write_text("# synthetic sibling fixture only\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.assertTrue(path.exists())

    def test_sensitive_file_still_blocks(self):
        (self.repo / "token.json").write_text("synthetic fixture only")
        text = self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertNotIn("Sem alterações staged", text)
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)

    def active_intake_journals(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = (
            self.repo / "data/ares/creative-ops/executions/intake-1571355399272145028"
            / "recovery-1571372290707562638"
        )
        base.mkdir(parents=True)
        for name in (
            "last-private-result.json", "private-journal.json", "private-progress.json",
            "private-journal-before-negative-intent-reconciliation.json",
        ):
            (base / name).write_text('{"synthetic_fixture":true}\n')
        return base

    def test_active_intake_journals_preserved_while_normal_file_commits(self):
        base = self.active_intake_journals()
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        before = {p.name: p.read_bytes() for p in base.iterdir()}
        (self.repo / "normal.txt").write_text("valid")
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual({p.name: p.read_bytes() for p in base.iterdir()}, before)
        self.assertEqual(self.git("ls-files", "--", str(base)), "")

    def test_active_intake_exclusion_keeps_sibling_credentials_blocked(self):
        base = self.active_intake_journals()
        (base / "private-credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def meta_holder_receipts(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = self.repo / "reports/meta-b0015-token-1568291734985646181"
        base.mkdir(parents=True)
        for name in ("cross-token-check.json", "report-readback.json",
                     "scheduled-recovery.json", "validation.json"):
            (base / name).write_text('{"synthetic_fixture":true}\n')
        return base

    def test_local_meta_receipts_stay_unchanged_while_normal_file_commits(self):
        base = self.meta_holder_receipts()
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        before = {p.name: p.read_bytes() for p in base.iterdir()}
        (self.repo / "normal.txt").write_text("valid")
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual({p.name: p.read_bytes() for p in base.iterdir()}, before)
        self.assertEqual(self.git("ls-files", "--", str(base)), "")

    def test_local_meta_receipt_exclusions_do_not_allow_sibling_secrets(self):
        base = self.meta_holder_receipts()
        (base / "credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def b013_subscription_receipt(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = self.repo / "reports/b013-delivery-audit-1569737162293911624"
        base.mkdir(parents=True)
        receipt = base / "app-webhook-readback.json"
        receipt.write_text('{"synthetic_fixture":true}\n')
        return receipt

    def test_b013_receipt_preserved_while_normal_file_commits(self):
        receipt = self.b013_subscription_receipt()
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        before = receipt.read_bytes()
        (self.repo / "normal.txt").write_text("valid")
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual(receipt.read_bytes(), before)
        self.assertEqual(self.git("ls-files", "--", str(receipt)), "")

    def test_b013_receipt_exclusion_keeps_sibling_credentials_blocked(self):
        receipt = self.b013_subscription_receipt()
        (receipt.parent / "credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def fleet_audit_receipts(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = self.repo / "reports/fleet-token-1568297168245362822"
        base.mkdir(parents=True)
        for name in ("results.jsonl", "summary.json"):
            (base / name).write_text('{"synthetic_fixture":true}\n')
        return base

    def test_fleet_audit_receipts_preserved_while_normal_file_commits(self):
        base = self.fleet_audit_receipts()
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        before = {p.name: p.read_bytes() for p in base.iterdir()}
        (self.repo / "normal.txt").write_text("valid")
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual({p.name: p.read_bytes() for p in base.iterdir()}, before)
        self.assertEqual(self.git("ls-files", "--", str(base)), "")

    def test_fleet_audit_receipt_exclusions_still_block_sibling_secrets(self):
        base = self.fleet_audit_receipts()
        (base / "credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_reviewed_private_runbook_commits(self):
        name = "profiles/zeus-skills/ops/google-drive-agent-automation/references/private-vps-owner-connector.md"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("Synthetic documentation fixture; no credentials.\n")
        receipt = "data/ares/creative-ops/30tb-archive/owner-connector/private-https-recovery-1562905531394301997.json"
        evidence = self.repo / receipt
        evidence.parent.mkdir(parents=True)
        evidence.write_text('{"synthetic_fixture":true}\n')
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()), {name, receipt})

    def maintenance_staging(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = self.repo / "data/ares/meta-ads/audit/maintenance/t_ee2d9949"
        for name in ("scripts/mgs_private_backup_upload.py",
                     "tests/test_ares_credential_metadata.py"):
            path = base / "staging" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Synthetic offline source; no credentials.\n")
        return base

    def test_maintenance_staging_preserved_while_normal_file_commits(self):
        base = self.maintenance_staging()
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        before = {str(p): p.read_bytes() for p in base.rglob("*.py")}
        (base / "HANDOFF.md").write_text("Synthetic handoff evidence.\n")
        (self.repo / "normal.txt").write_text("valid")
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt", str((base / "HANDOFF.md").relative_to(self.repo))})
        self.assertEqual({str(p): p.read_bytes() for p in base.rglob("*.py")}, before)
        self.assertEqual(self.git("ls-files", "--", str(base / "staging")), "")

    def test_maintenance_staging_exclusion_keeps_sibling_guard(self):
        base = self.maintenance_staging()
        (base / "private_credentials.txt").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_reviewed_direct_backup_sources_commit(self):
        names = {"scripts/mgs_private_backup_upload.py", "tests/test_private_backup_upload.py"}
        for name in names:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# Synthetic source fixture; no credentials.\n")
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()), names)

    def test_reviewed_private_control_scope_test_commits(self):
        name = "tests/test_private_control_scope.py"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("# Synthetic offline test fixture; no credentials.\n")
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), name)

    def test_reviewed_stock_transport_source_commits(self):
        name = "scripts/mgs_private_stock_transport.py"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("# Synthetic offline source fixture; no credentials.\n")
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), name)

    def test_reviewed_intake_transport_receipt_commits(self):
        name = "data/ares/creative-ops/executions/intake-1565379383017873569/mgs_private_stock_transport.py.last.json"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text('{"status":"ok","transferred":[],"remaining":0}\n')
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), name)

    def test_intake_receipt_exception_does_not_allow_sibling_secrets(self):
        base = self.repo / "data/ares/creative-ops/executions/intake-1565379383017873569"
        base.mkdir(parents=True)
        (base / "mgs_private_stock_transport.py.last.json").write_text('{"status":"ok"}\n')
        (base / "private_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_reviewed_finance_binding_documentation_commits(self):
        name = "docs/finance-meta-read-credential.md"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("Synthetic binding documentation; reference IDs only.\n")
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), name)

    def test_finance_documentation_exception_blocks_sibling_credentials(self):
        base = self.repo / "docs"
        base.mkdir()
        (base / "finance-meta-read-credential.md").write_text("Synthetic documentation.\n")
        (base / "finance-meta-read-credential.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_reviewed_cloudflare_policy_metadata_commits(self):
        base = "reports/vagaaqui-cloudflare-1567024655431245884/"
        names = {base + "token-policy-" + suffix + ".json" for suffix in (
            "before", "after", "request", "validation", "validation-corrected", "write-response"
        )}
        for name in names:
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('{"synthetic_metadata":true}\n')
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()), names)

    def test_reviewed_ares_identity_metadata_test_commits(self):
        name = "tests/test_ares_credential_metadata.py"
        path = self.repo / name
        path.parent.mkdir()
        path.write_text("# Synthetic offline authorization test; no credentials.\n")
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), name)

    def test_ares_metadata_exception_blocks_sibling_credentials(self):
        base = self.repo / "tests"
        base.mkdir()
        (base / "test_ares_credential_metadata.py").write_text("# Synthetic fixture.\n")
        (base / "ares_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_reviewed_sb_monitor_readiness_test_commits(self):
        name = "tests/test_sb_token_monitor_auth_readiness.py"
        path = self.repo / name
        path.parent.mkdir()
        path.write_text("# Synthetic offline browser/API readiness test.\n")
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD"), name)

    def test_reviewed_sb_continuity_sources_commit(self):
        names = ["scripts/mgs_sb_token_monitor_continuity.py",
                 "tests/test_sb_token_monitor_continuity.py"]
        for name in names:
            path = self.repo / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("# Reviewed offline verifier fixture; no credentials.\n")
        self.run_until("Commit OK:")
        self.assertEqual(self.git("show", "--format=", "--name-only", "HEAD").splitlines(), names)

    def test_sb_continuity_exception_blocks_sibling_credentials(self):
        base = self.repo / "scripts"
        base.mkdir()
        (base / "mgs_sb_token_monitor_continuity.py").write_text("# Synthetic fixture.\n")
        (base / "sb_token_monitor_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_sb_monitor_readiness_exception_blocks_sibling_credentials(self):
        base = self.repo / "tests"
        base.mkdir()
        (base / "test_sb_token_monitor_auth_readiness.py").write_text("# Synthetic fixture.\n")
        (base / "sb_token_monitor_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_cloudflare_metadata_exception_blocks_sibling_credentials(self):
        base = self.repo / "reports/vagaaqui-cloudflare-1567024655431245884"
        base.mkdir(parents=True)
        (base / "token-policy-before.json").write_text('{"synthetic_metadata":true}\n')
        (base / "token.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_stock_transport_exception_does_not_allow_sibling_secrets(self):
        base = self.repo / "scripts"
        base.mkdir()
        (base / "mgs_private_stock_transport.py").write_text("# Synthetic fixture.\n")
        (base / "private_stock_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_control_scope_exception_does_not_allow_sibling_secrets(self):
        base = self.repo / "tests"
        base.mkdir()
        (base / "test_private_control_scope.py").write_text("# Synthetic fixture.\n")
        (base / "private_control_scope_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_direct_backup_exception_does_not_allow_runtime_secrets(self):
        base = self.repo / "scripts"
        base.mkdir()
        (base / "mgs_private_backup_upload.py").write_text("# Synthetic source fixture.\n")
        (base / "private_backup_upload_credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_eggbev_isolated_copy_preserved_while_normal_file_commits(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        name = "data/ares/meta-ads/audit/maintenance/t_247b861d/isolated/scripts/mgs_private_backup_transport.py"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("# Offline source copy fixture only.\n")
        before = path.read_bytes()
        (self.repo / "normal.txt").write_text("valid")
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.git("ls-files", "--", name), "")

    def test_eggbev_isolated_exclusion_keeps_sibling_credentials_blocked(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = self.repo / "data/ares/meta-ads/audit/maintenance/t_247b861d"
        base.mkdir(parents=True)
        (base / "credentials.txt").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_cross_account_staged_copy_preserved_while_normal_file_commits(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        name = "data/ares/meta-ads/audit/maintenance/t_e524bad0/staged/scripts/mgs_private_backup_transport.py"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("# Offline source copy fixture only.\n")
        before = path.read_bytes()
        (self.repo / "normal.txt").write_text("valid")
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.git("ls-files", "--", name), "")

    def test_cross_account_staged_exclusion_keeps_sibling_credentials_blocked(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        base = self.repo / "data/ares/meta-ads/audit/maintenance/t_e524bad0"
        base.mkdir(parents=True)
        (base / "credentials.txt").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_foreground_backup_preserved_while_normal_file_commits(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        name = "data/ares/meta-ads/audit/maintenance/t_e524bad0/foreground-before-install/tests/test_ares_credential_metadata.py"
        path = self.repo / name
        path.parent.mkdir(parents=True)
        path.write_text("# Offline rollback fixture only.\n")
        before = path.read_bytes()
        (self.repo / "normal.txt").write_text("valid")
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.git("ls-files", "--", name), "")

    def test_foreground_backup_exclusion_keeps_other_tasks_blocked(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        path = self.repo / "data/ares/meta-ads/audit/maintenance/other/foreground-before-install/tests/test_ares_credential_metadata.py"
        path.parent.mkdir(parents=True)
        path.write_text("# Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def duplicate_reader_receipt(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        path = self.repo / "data/storage-work-duplicates-1571695234532778046/private-reader-recovery.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"synthetic_fixture":true}\n')
        return path

    def test_duplicate_reader_receipt_preserved_while_normal_file_commits(self):
        path = self.duplicate_reader_receipt()
        before = path.read_bytes()
        (self.repo / "normal.txt").write_text("valid")
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.git("ls-files", "--", str(path)), "")

    def test_duplicate_reader_exclusion_keeps_sibling_credentials_blocked(self):
        path = self.duplicate_reader_receipt()
        (path.parent / "credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def own_metadata_baseline(self):
        (self.repo / ".gitignore").write_text((ROOT / ".gitignore").read_text())
        path = self.repo / "data/ares/meta-ads/audit/maintenance/bot-self-metadata-1571975883286257726/baseline/tests/test_ares_credential_metadata.py"
        path.parent.mkdir(parents=True)
        path.write_text("# Synthetic offline baseline fixture only.\n")
        return path

    def test_own_metadata_baseline_preserved_while_normal_file_commits(self):
        path = self.own_metadata_baseline()
        before = path.read_bytes()
        (self.repo / "normal.txt").write_text("valid")
        self.env["MGS_AUTOCOMMIT_MAX_FILE_BYTES"] = "99000000"
        self.run_until("Commit OK:")
        self.assertEqual(set(self.git("show", "--format=", "--name-only", "HEAD").splitlines()),
                         {".gitignore", "normal.txt"})
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(self.git("ls-files", "--", str(path)), "")

    def test_own_metadata_baseline_keeps_sibling_credentials_blocked(self):
        path = self.own_metadata_baseline()
        (path.parent / "credentials.txt").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_private_runbook_exception_does_not_allow_sibling_credentials(self):
        base = self.repo / "profiles/zeus-skills/ops/google-drive-agent-automation/references"
        base.mkdir(parents=True)
        (base / "private-vps-owner-connector.md").write_text("Synthetic documentation fixture.\n")
        (base / "credentials.json").write_text("Synthetic fixture only.\n")
        self.run_until("BLOQUEADO: arquivo sensível detectado")
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")


if __name__ == "__main__":
    unittest.main()
