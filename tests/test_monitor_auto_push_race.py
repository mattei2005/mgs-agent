"""Real local Git/HTTP fixtures for asynchronous push reconciliation."""
import json
import os
import subprocess
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MONITOR = ROOT / "scripts/monitor-auto-push.sh"


class AutoPushRaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name) / "repo"
        self.remote = Path(self.temp.name) / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(self.remote)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.base)], check=True)
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("remote", "add", "origin", str(self.remote))
        self.git("commit", "-q", "--allow-empty", "-m", "baseline")
        self.git("push", "-q", "origin", "HEAD:main")
        self.baseline = self.git("rev-parse", "HEAD")
        self.git("commit", "-q", "--allow-empty", "-m", "pending")
        self.head = self.git("rev-parse", "--short", "HEAD")
        (self.base / "logs").mkdir()
        (self.base / "data").mkdir()
        self.state = self.base / "data/auto-push-monitor.json"
        self.state.write_text(json.dumps({"consecutive_failures": 0, "last_alert_sent": None}))
        self.requests = []
        self.status = 200
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                owner.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(owner.status)
                self.end_headers()
                self.wfile.write(b'{"id":"fixture"}')

            def log_message(self, format, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.env = dict(os.environ, MGS_AUTOPUSH_BASE_DIR=str(self.base),
                        MGS_AUTOPUSH_DISCORD_POSTER=str(ROOT / "scripts/discord-bot-post.py"),
                        MGS_DISCORD_BOT_ENV=str(self.base / "absent.env"),
                        MGS_DISCORD_BOT_TOKEN_OVERRIDE="fixture-only",
                        MGS_DISCORD_API_URL_OVERRIDE=f"http://127.0.0.1:{self.server.server_port}/messages")
        self.env.pop("MGS_DRY_RUN", None)
        self.start(age=0)

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.temp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.base), *args], check=True,
                              text=True, capture_output=True).stdout.strip()

    def start(self, age, extra=""):
        ts = (datetime.now(timezone.utc) - timedelta(seconds=age)).isoformat()
        (self.base / "logs/auto-push.log").write_text(
            f'[{ts}] auto-push START commit={self.head} branch=main msg="fixture"\n' + extra)

    def run_monitor(self, dry=True, code=0):
        args = ["bash", str(MONITOR)] + (["--dry-run"] if dry else [])
        result = subprocess.run(args, env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def test_recent_pending_head_is_not_failure_and_dry_run_preserves_state(self):
        before = self.state.read_bytes()
        self.assertIn("total_failures=0", self.run_monitor())
        self.assertEqual(before, self.state.read_bytes())
        self.assertEqual(self.requests, [])

    def test_dirty_status_suppresses_optional_index_locks(self):
        trace = self.base / 'git-trace.jsonl'
        self.env['GIT_TRACE2_EVENT'] = str(trace)
        (self.base / 'untracked.txt').write_text('fixture')
        self.assertIn('working tree tem', self.run_monitor())
        commands = [json.loads(line) for line in trace.read_text().splitlines()]
        status = [c['argv'] for c in commands if c.get('event') == 'start'
                  and 'status' in c.get('argv', []) and '--porcelain=v1' in c['argv']]
        self.assertEqual(len(status), 1)
        self.assertIn('--no-optional-locks', status[0][:status[0].index('status')])

    def test_expired_pending_push_remains_failure(self):
        self.start(age=300)
        output = self.run_monitor()
        self.assertIn("starts_sem_ok=1", output)
        self.assertIn("repo_failures=1", output)

    def test_fetch_precedes_start_reconciliation(self):
        self.start(age=300)
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("update-ref", "refs/remotes/origin/main", self.baseline)
        self.assertIn("total_failures=0", self.run_monitor())

    def test_recent_explicit_failure_is_not_hidden_by_grace(self):
        ts = datetime.now(timezone.utc).isoformat()
        self.start(age=0, extra=f"[{ts}] auto-push FAIL commit={self.head} branch=main\n")
        self.assertIn("explicit_errors=1", self.run_monitor())

    def test_recovered_explicit_failure_is_reconciled_against_fresh_remote(self):
        ts = datetime.now(timezone.utc).isoformat()
        self.start(age=300, extra=f"[{ts}] auto-push FAIL commit={self.head} branch=main\n")
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("update-ref", "refs/remotes/origin/main", self.baseline)
        before = self.state.read_bytes()
        self.assertIn("total_failures=0", self.run_monitor())
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(self.requests, [])

    def test_fetch_failure_preserves_explicit_failure_despite_cached_ancestry(self):
        ts = datetime.now(timezone.utc).isoformat()
        self.start(age=300, extra=f"[{ts}] auto-push FAIL commit={self.head} branch=main\n")
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("remote", "set-url", "origin", str(self.base / "absent.git"))
        output = self.run_monitor()
        self.assertIn("explicit_errors=1", output)
        self.assertIn("repo_failures=1", output)

    def test_unknown_failure_commit_is_not_suppressed(self):
        ts = datetime.now(timezone.utc).isoformat()
        self.start(age=300, extra=f"[{ts}] auto-push FAIL commit=0000000 branch=main\n")
        self.git("push", "-q", "origin", "HEAD:main")
        self.assertIn("explicit_errors=1", self.run_monitor())

    def test_generic_error_remains_after_recovered_explicit_failure(self):
        ts = datetime.now(timezone.utc).isoformat()
        self.start(age=300, extra=(f"[{ts}] auto-push FAIL commit={self.head} branch=main\n"
                                  f"[{ts}] error: unrelated current failure\n"))
        self.git("push", "-q", "origin", "HEAD:main")
        output = self.run_monitor()
        self.assertIn("explicit_errors=1", output)
        self.assertIn("unrelated current failure", output)

    def test_recovered_failure_delivery_retry_clears_open_state(self):
        ts = datetime.now(timezone.utc).isoformat()
        self.start(age=300, extra=f"[{ts}] auto-push FAIL commit={self.head} branch=main\n")
        self.git("push", "-q", "origin", "HEAD:main")
        self.state.write_text(json.dumps({"consecutive_failures": 3, "last_alert_sent": ts}))
        before = self.state.read_bytes()
        self.status = 503
        self.run_monitor(dry=False, code=2)
        self.assertEqual(self.state.read_bytes(), before)
        self.status = 200
        self.run_monitor(dry=False)
        state = json.loads(self.state.read_text())
        self.assertEqual(state["consecutive_failures"], 0)
        self.assertEqual(state["last_failure_details"], [])
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(self.requests[-1]["embeds"][0]["title"], "Auto-push restabelecido")

    def test_recent_start_does_not_hide_remote_ahead(self):
        self.git("commit", "-q", "--allow-empty", "-m", "remote ahead")
        self.git("push", "-q", "origin", "HEAD:main")
        self.git("checkout", "-q", "-B", "main", self.head)
        self.assertIn("repo_failures=1", self.run_monitor())

    def test_fetch_failure_is_not_hidden(self):
        self.git("remote", "set-url", "origin", str(self.base / "absent.git"))
        self.assertIn("repo_failures=1", self.run_monitor())

    def test_first_failure_alerts_once_without_mention_and_recovery_clears(self):
        self.start(age=300)
        for count in (1, 2, 3, 4):
            self.run_monitor(dry=False)
            self.assertEqual(json.loads(self.state.read_text())["consecutive_failures"], count)
            self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.requests[0]['content'], '')
        self.assertEqual(self.requests[0]['allowed_mentions']['users'], [])
        self.git("push", "-q", "origin", "HEAD:main")
        self.run_monitor(dry=False)
        self.assertEqual(json.loads(self.state.read_text())["consecutive_failures"], 0)
        self.assertEqual(len(self.requests), 2)
        self.assertEqual(self.requests[-1]["content"], "")
        self.assertEqual(self.requests[-1]["embeds"][0]["title"], "Auto-push restabelecido")

    def test_http_failure_preserves_open_state_and_retry(self):
        self.start(age=300)
        self.state.write_text(json.dumps({"consecutive_failures": 2, "last_alert_sent": None}))
        before = self.state.read_bytes()
        self.status = 503
        self.run_monitor(dry=False, code=2)
        self.assertEqual(self.state.read_bytes(), before)
        self.status = 200
        self.run_monitor(dry=False)
        self.assertEqual(json.loads(self.state.read_text())["consecutive_failures"], 3)
        self.assertEqual(len(self.requests), 2)

    def test_commit_error_never_clears_guardrail_or_reports_green(self):
        self.git("push", "-q", "origin", "HEAD:main")
        now = datetime.now().astimezone()
        block = (now - timedelta(seconds=20)).strftime("%Y-%m-%d %H:%M:%S")
        error = (now - timedelta(seconds=10)).strftime("%Y-%m-%d %H:%M:%S")
        (self.base / "logs/auto-commit-watcher.log").write_text(
            f"[{block}] BLOQUEADO: arquivo sensível detectado; commit automático abortado\n"
            f"[{error}] ERRO no commit (talvez nada novo)\n")
        before = self.state.read_bytes()
        output = self.run_monitor()
        self.assertIn("repo_failures=2", output)
        self.assertIn("auto-commit falhou", output)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(self.requests, [])

    def test_validated_empty_index_clears_commit_error_not_sensitive_guard(self):
        self.git("push", "-q", "origin", "HEAD:main")
        now = datetime.now().astimezone()
        error = (now - timedelta(seconds=20)).strftime("%Y-%m-%d %H:%M:%S")
        empty = (now - timedelta(seconds=10)).strftime("%Y-%m-%d %H:%M:%S")
        log = self.base / "logs/auto-commit-watcher.log"
        log.write_text(f"[{error}] ERRO no commit (talvez nada novo)\n"
                       f"[{empty}] Sem alterações staged após reconciliação, skipping\n")
        self.assertIn("total_failures=0", self.run_monitor())
        log.write_text(f"[{error}] BLOQUEADO: arquivo sensível detectado\n" + log.read_text())
        self.assertIn("repo_failures=1", self.run_monitor())
        self.assertIn("auto-commit bloqueado por guardrail sensível", self.run_monitor())
        self.assertEqual(self.requests, [])

    def test_new_staging_error_after_empty_index_remains_failure(self):
        self.git("push", "-q", "origin", "HEAD:main")
        now = datetime.now().astimezone()
        empty = (now - timedelta(seconds=20)).strftime("%Y-%m-%d %H:%M:%S")
        error = (now - timedelta(seconds=10)).strftime("%Y-%m-%d %H:%M:%S")
        (self.base / "logs/auto-commit-watcher.log").write_text(
            f"[{empty}] Sem alterações staged após reconciliação, skipping\n"
            f"[{error}] ERRO no commit: staging falhou; lote preservado para retry\n")
        self.assertIn("auto-commit falhou", self.run_monitor())
        self.assertEqual(self.requests, [])

    def test_successful_commit_clears_previous_commit_error(self):
        self.git("push", "-q", "origin", "HEAD:main")
        now = datetime.now().astimezone()
        error = (now - timedelta(seconds=20)).strftime("%Y-%m-%d %H:%M:%S")
        success = (now - timedelta(seconds=10)).strftime("%Y-%m-%d %H:%M:%S")
        (self.base / "logs/auto-commit-watcher.log").write_text(
            f"[{error}] ERRO no commit (talvez nada novo)\n"
            f"[{success}] Commit OK: fixture\n")
        self.assertIn("total_failures=0", self.run_monitor())
        self.assertEqual(self.requests, [])


if __name__ == "__main__":
    unittest.main()
