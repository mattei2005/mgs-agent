import json
import importlib.util
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

BASE = Path("/root/mgs-agent")
SCRIPT = BASE / "scripts/mgs-domain-scope.py"
PRODUCTION = BASE / "data/mgs-domain-scope.json"


class DomainScopeTests(unittest.TestCase):
    def run_cli(self, *args, expected=0):
        result = subprocess.run(
            ["python3", str(SCRIPT), *map(str, args)],
            text=True,
            capture_output=True,
            timeout=20,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def fixture(self):
        data = {
            "schema_version": 1,
            "updated_at": "2026-09-27T00:00:00-04:00",
            "owner": "Rodolfo Mattei",
            "classification": "shareable_mgs_domains_only",
            "consumers": ["ares", "atena"],
            "policy": {
                "default": "deny",
                "exact_host_match": True,
                "allow_www_alias": True,
                "allow_implicit_subdomains": False,
                "store_non_mgs_domains": False,
                "deny_response": "Só posso tratar de domínios oficialmente registrados como pertencentes à MGS.",
            },
            "canonical_sources": ["context/sites.md"],
            "ownership_source": "context/sites.md",
            "domains": ["allowed-mgs.test", "sub.allowed-mgs.test"],
        }
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(data, handle)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return handle.name

    def test_production_registry_is_valid_and_sorted(self):
        result = self.run_cli("validate", "--json")
        payload = json.loads(result.stdout)
        data = json.loads(PRODUCTION.read_text())
        self.assertEqual(payload, {"domains": len(data["domains"]), "status": "ok"})
        self.assertEqual(data["domains"], sorted(set(data["domains"])))
        self.assertNotIn("*", "".join(data["domains"]))

    def test_exact_url_and_www_alias_are_allowed(self):
        registry = self.fixture()
        for target in (
            "allowed-mgs.test",
            "https://allowed-mgs.test/path?x=1",
            "www.allowed-mgs.test",
            "https://sub.allowed-mgs.test:443/path",
        ):
            result = self.run_cli(
                "--registry", registry, "check", "--agent", "atena", target, "--json"
            )
            self.assertTrue(json.loads(result.stdout)["allowed"])

    def test_unknown_and_implicit_subdomain_are_denied_without_echo(self):
        registry = self.fixture()
        for target in ("personal-project.invalid", "other.allowed-mgs.test"):
            result = self.run_cli(
                "--registry", registry, "check", "--agent", "ares", target, "--json", expected=3
            )
            payload = json.loads(result.stdout)
            self.assertFalse(payload["allowed"])
            self.assertNotIn(target, result.stdout)
            self.assertIn("Só posso tratar", payload["message"])

    def test_mixed_filter_returns_only_mgs_targets(self):
        registry = self.fixture()
        blocked = "personal-project.invalid"
        result = self.run_cli(
            "--registry",
            registry,
            "filter",
            "--agent",
            "ares",
            "allowed-mgs.test",
            blocked,
            "https://sub.allowed-mgs.test/page",
            "--json",
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["allowed_domains"], ["allowed-mgs.test", "sub.allowed-mgs.test"])
        self.assertEqual(payload["blocked_count"], 1)
        self.assertFalse(payload["all_allowed"])
        self.assertNotIn(blocked, result.stdout)

    def test_malformed_or_credential_bearing_target_fails_closed(self):
        registry = self.fixture()
        target = "https://user:password@allowed-mgs.test/"
        result = self.run_cli(
            "--registry", registry, "check", "--agent", "atena", target, "--json", expected=3
        )
        self.assertNotIn("user", result.stdout)
        self.assertNotIn("password", result.stdout)

    def test_production_ownership_source_covers_every_allowed_domain(self):
        data = json.loads(PRODUCTION.read_text())
        self.assertEqual(data["canonical_sources"], ["context/ares-asset-scope.md", "context/sites.md"])
        self.assertEqual(data["agent_scopes"]["ares"]["ownership_source"], "context/ares-asset-scope.md")
        scoped_source = (BASE / data["agent_scopes"]["ares"]["ownership_source"]).read_text().lower()
        for domain in data["agent_scopes"]["ares"]["domains"]:
            self.assertRegex(scoped_source, rf"(?<![a-z0-9.-]){re.escape(domain)}(?![a-z0-9.-])")
        self.assertEqual(data["ownership_source"], "context/sites.md")
        source = (BASE / data["ownership_source"]).read_text().lower()
        for domain in data["domains"]:
            self.assertRegex(source, rf"(?<![a-z0-9.-]){re.escape(domain)}(?![a-z0-9.-])")

    def test_registry_without_ownership_source_fails_closed(self):
        registry = self.fixture()
        data = json.loads(Path(registry).read_text())
        data.pop("ownership_source")
        Path(registry).write_text(json.dumps(data))
        result = self.run_cli("--registry", registry, "list", "--agent", "ares", expected=4)
        self.assertEqual(result.stdout.strip(), "MGS domain scope is unavailable; operation denied.")

    def test_default_registry_rejects_domain_absent_from_ownership_source(self):
        spec = importlib.util.spec_from_file_location("mgs_domain_scope_probe", SCRIPT)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "context").mkdir()
            (root / "context/sites.md").write_text("allowed-mgs.test\n")
            registry = root / "registry.json"
            data = json.loads(Path(self.fixture()).read_text())
            data["domains"] = ["allowed-mgs.test", "unbacked-mgs.test"]
            registry.write_text(json.dumps(data))
            setattr(module, "BASE", root)
            setattr(module, "DEFAULT_REGISTRY", registry)
            with self.assertRaises(module.ScopeError):
                module.load_registry(registry)

    def test_invalid_registry_fails_closed(self):
        registry = self.fixture()
        data = json.loads(Path(registry).read_text())
        data["policy"]["default"] = "allow"
        Path(registry).write_text(json.dumps(data))
        result = self.run_cli("--registry", registry, "list", "--agent", "ares", expected=4)
        self.assertEqual(result.stdout.strip(), "MGS domain scope is unavailable; operation denied.")


class PublicSheinLpExceptionTests(unittest.TestCase):
    def test_general_check_routes_owned_shein_without_granting_site_access(self):
        import subprocess
        target = 'https://lp-yolo.com/quiz/us/sh2-2-g001/'
        for agent, url, route_expected in [('ares',target,True), ('atena',target,False),
                                             ('ares',target.replace('lp-yolo.com','other.invalid'),False),
                                             ('ares','https://lp-yolo.com/wp-admin/',False)]:
            p = subprocess.run(['python3',str(SCRIPT),'check','--agent',agent,url,'--json'],capture_output=True,text=True,check=False)
            result = json.loads(p.stdout)
            self.assertEqual(p.returncode,3)
            self.assertFalse(result['allowed'])
            self.assertEqual('operation_route' in result,route_expected)
            if route_expected:
                self.assertFalse(result['operation_authorized_by_this_check'])
                self.assertEqual(result['operation_status'],'run_dedicated_publication_check')
                self.assertIn('publish-shein-lp',result['operation_route'])
                self.assertIn('não a permissão de publicar',result['message'])

    def test_exception_denies_other_routes_agents_and_authorities_before_http(self):
        from unittest.mock import patch
        s = importlib.util.spec_from_file_location("domain_scope_lp_test", SCRIPT)
        assert s is not None and s.loader is not None
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        d = m.load_registry(PRODUCTION)
        url = "https://lp-yolo.com/quiz/us/sh2-g001/"
        with patch.object(m, "build_opener") as opener:
            for agent, target in [("atena", url), ("ares", url + "?action=update"),
                                  ("ares", "https://lp-yolo.com/wp-admin/"),
                                  ("ares", url.replace("lp-yolo.com", "www.lp-yolo.com")),
                                  ("ares", url.replace("lp-yolo.com", "user@lp-yolo.com")),
                                  ("ares", url.replace("lp-yolo.com", "lp-yolo.com:443")),
                                  ("ares", url.replace("g001", "g007")),
                                  ("ares", url.replace("https://", "http://"))]:
                with self.subTest(agent=agent, target=target):
                    self.assertIsNone(m.read_public_shein_lp(target, d, agent))
            opener.assert_not_called()
        for agent in ("ares", "atena"):
            self.assertIsNone(m.allowed_domain(url, d, agent))
        self.assertNotIn("lp-yolo.com", m.domains_for_agent(d, "ares"))
        self.assertEqual(m.public_shein_lp_host(url, d, "ares"), "lp-yolo.com")

    def test_exception_uses_get_and_reports_disclaimer_location_without_raw_html(self):
        from io import BytesIO
        from unittest.mock import patch
        from urllib.request import Request
        s = importlib.util.spec_from_file_location("domain_scope_lp_fetch_test", SCRIPT)
        assert s is not None and s.loader is not None
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        url = "https://lp-yolo.com/quiz/us/sh2-g001/"
        with patch.object(m, "build_opener") as opener:
            client = opener.return_value
            response = client.open.return_value.__enter__.return_value
            response.status = 200
            response.headers = {"Content-Type": "text/html; charset=UTF-8"}
            response.read.return_value = b'<footer class="mgs-dq-footer"><a>Disclaimer</a><p class="mgs-dq-footer-disclaimer">Example notice</p></footer>'
            result = m.read_public_shein_lp(url, m.load_registry(PRODUCTION), "ares")
            request = client.open.call_args.args[0]
            self.assertEqual((request.full_url, request.get_method()), (url, "GET"))
            redirect = opener.call_args.args[0]
            self.assertIsNone(redirect.redirect_request(Request(url), BytesIO(), 302, "Found", {}, "https://outside.invalid/"))
        self.assertEqual(result['http_status'], 200)
        self.assertTrue(result['footer_disclaimer_text_present'])
        self.assertNotIn('Example notice', json.dumps(result))


if __name__ == "__main__":
    unittest.main()
