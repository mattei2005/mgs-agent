#!/usr/bin/env python3
"""Fail-closed MGS domain scope gate for shared Ares/Atena operations."""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = Path("/root/mgs-agent")
DEFAULT_REGISTRY = BASE / "data/mgs-domain-scope.json"
VALID_AGENTS = {"ares", "atena"}
HOST_RE = re.compile(
    r"^(?=.{1,253}\.?$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$"
)


SHEIN_LP_GRANT = {
    "agent": "ares", "host": "lp-yolo.com", "operation": "public-shein-lp-read",
    "authority": "discord:1576793090860126259#1578420733250375757",
    "source": "context/ares-asset-scope.md",
}
SHEIN_LP_PATH = re.compile(r"/quiz/us/sh[123]-g00[1-6]/")
MAX_LP_BYTES = 524_288


class ScopeError(ValueError):
    pass


def registry_path(cli_value: str | None = None) -> Path:
    return Path(
        cli_value
        or os.environ.get("MGS_DOMAIN_SCOPE_REGISTRY")
        or DEFAULT_REGISTRY
    )


def normalize_target(value: str) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 2048 or any(ord(ch) < 32 for ch in raw):
        raise ScopeError("invalid target")
    parsed = urlsplit(raw if "://" in raw else f"//{raw}")
    if parsed.username is not None or parsed.password is not None:
        raise ScopeError("credentials in target are not accepted")
    try:
        host = (parsed.hostname or "").rstrip(".").lower().encode("idna").decode("ascii")
        _ = parsed.port
    except (UnicodeError, ValueError) as exc:
        raise ScopeError("invalid host") from exc
    if not host or not HOST_RE.fullmatch(host):
        raise ScopeError("invalid host")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ScopeError("IP targets are outside the domain registry")
    return host


def load_registry(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScopeError("domain registry unavailable") from exc
    validate_registry(data, path)
    return data


def validate_registry(data: dict, path: Path) -> None:
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ScopeError("unsupported registry schema")
    if data.get("classification") != "shareable_mgs_domains_only":
        raise ScopeError("invalid registry classification")
    consumers = data.get("consumers")
    if not isinstance(consumers, list) or set(consumers) != VALID_AGENTS:
        raise ScopeError("registry consumers must be exactly Ares and Atena")
    policy = data.get("policy")
    required_policy = {
        "default": "deny",
        "exact_host_match": True,
        "allow_www_alias": True,
        "allow_implicit_subdomains": False,
        "store_non_mgs_domains": False,
    }
    if not isinstance(policy, dict) or any(policy.get(k) != v for k, v in required_policy.items()):
        raise ScopeError("registry is not fail-closed")
    deny_response = policy.get("deny_response")
    if not isinstance(deny_response, str) or not deny_response.strip():
        raise ScopeError("deny response missing")
    domains = data.get("domains")
    if not isinstance(domains, list) or not domains:
        raise ScopeError("domain allowlist is empty")
    if domains != sorted(domains) or len(domains) != len(set(domains)):
        raise ScopeError("domains must be unique and sorted")
    for domain in domains:
        if not isinstance(domain, str) or normalize_target(domain) != domain or domain.startswith("www."):
            raise ScopeError("registry contains a non-canonical domain")
    sources = data.get("canonical_sources")
    if not isinstance(sources, list) or not sources:
        raise ScopeError("canonical sources missing")
    ownership_source = data.get("ownership_source")
    if not isinstance(ownership_source, str) or ownership_source not in sources:
        raise ScopeError("ownership source missing")
    if path.resolve() == DEFAULT_REGISTRY.resolve():
        missing = [source for source in sources if not (BASE / source).is_file()]
        if missing:
            raise ScopeError("canonical source missing")
        try:
            ownership_text = (BASE / ownership_source).read_text(encoding="utf-8").lower()
        except OSError as exc:
            raise ScopeError("ownership source unavailable") from exc
        uncovered = [
            domain
            for domain in domains
            if not re.search(
                rf"(?<![a-z0-9.-]){re.escape(domain)}(?![a-z0-9.-])",
                ownership_text,
            )
        ]
        if uncovered:
            raise ScopeError("domain lacks affirmative ownership source")

    overrides = data.get("agent_scopes", {})
    if not isinstance(overrides, dict) or not set(overrides).issubset(VALID_AGENTS):
        raise ScopeError("invalid agent scope")
    for agent, scoped in overrides.items():
        values = scoped.get("domains") if isinstance(scoped, dict) else None
        if not isinstance(values, list) or not values or values != sorted(set(values)):
            raise ScopeError("invalid agent domain allowlist")
        if any(not isinstance(v, str) or normalize_target(v) != v or v.startswith("www.") for v in values):
            raise ScopeError("invalid agent domain")
        source = scoped.get("ownership_source")
        if not isinstance(source, str) or source not in sources:
            raise ScopeError("agent ownership source missing")
        if path.resolve() == DEFAULT_REGISTRY.resolve():
            source_text = (BASE / source).read_text(encoding="utf-8").lower()
            if any(not re.search(rf"(?<![a-z0-9.-]){re.escape(v)}(?![a-z0-9.-])", source_text) for v in values):
                raise ScopeError("agent domain lacks affirmative scope source")
    if "public_shein_lp_read" in data:
        grant = data["public_shein_lp_read"]
        if grant != SHEIN_LP_GRANT or grant["source"] not in sources:
            raise ScopeError("invalid public SHEIN LP grant")
        if path.resolve() == DEFAULT_REGISTRY.resolve():
            try:
                text = (BASE / grant["source"]).read_text(encoding="utf-8")
            except OSError as exc:
                raise ScopeError("public SHEIN LP scope source unavailable") from exc
            if not all(grant[k] in text for k in ("host", "authority", "operation")):
                raise ScopeError("public SHEIN LP grant lacks provenance")


def domains_for_agent(data: dict, agent: str | None = None) -> list[str]:
    return data.get("agent_scopes", {}).get(agent, {}).get("domains", data["domains"])


def allowed_domain(target: str, data: dict, agent: str | None = None) -> str | None:
    try:
        host = normalize_target(target)
    except ScopeError:
        return None
    allowed = set(domains_for_agent(data, agent))
    if host in allowed:
        return host
    if data["policy"].get("allow_www_alias") and host.startswith("www.") and host[4:] in allowed:
        return host[4:]
    return None


def public_shein_lp_host(target: str, data: dict, agent: str) -> str | None:
    grant = data.get("public_shein_lp_read")
    if grant is None or grant != SHEIN_LP_GRANT or agent != grant["agent"]:
        return None
    host = grant["host"]
    prefix = f"https://{host}"
    return host if target.startswith(prefix) and SHEIN_LP_PATH.fullmatch(target[len(prefix):]) else None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_public_shein_lp(target: str, data: dict, agent: str) -> dict | None:
    host = public_shein_lp_host(target, data, agent)
    if not host:
        return None
    result = {"agent": agent, "allowed": True, "domain": host, "url": target}
    request = Request(target, method="GET", headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            result["http_status"] = response.status
            if response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "text/html":
                return {**result, "error": "unexpected_content_type"}
            raw = response.read(MAX_LP_BYTES + 1)
    except HTTPError as exc:
        exc.close()
        return {**result, "http_status": exc.code, "error": "http_status_not_ok"}
    except (URLError, OSError):
        return {**result, "error": "transport_failure"}
    if len(raw) > MAX_LP_BYTES:
        return {**result, "error": "body_over_limit"}
    html = re.sub(r"<!--.*?-->|<script\b[^>]*>.*?</script>", "", raw.decode("utf-8", errors="replace"), flags=re.S | re.I)
    footer = re.search(r'<footer\b[^>]*class=["\']mgs-dq-footer["\'][^>]*>(.*?)</footer>', html, re.S | re.I)
    notice = re.search(r'<p\b[^>]*class=["\']mgs-dq-footer-disclaimer["\'][^>]*>(.*?)</p>', footer[1] if footer else "", re.S | re.I)
    return {
        **result,
        "footer_markup_present": bool(footer),
        "footer_disclaimer_text_present": bool(notice and re.sub(r"<[^>]+>", "", notice[1]).strip()),
        "disclaimer_link_present": bool(re.search(r'href=["\'][^"\']*/disclaimer/["\']', html, re.I)),
        "collapsible_disclaimer_present": bool(re.search(r'<div\b[^>]*\bdata-mgs-dq-disclaimer-box\b', html, re.I)),
    }


def shein_publication_route(target: str, agent: str) -> str | None:
    """Local routing hint only; never authorizes a general check or makes an HTTP request."""
    if agent != 'ares':
        return None
    try:
        parsed = urlsplit(target)
        route = re.fullmatch(r'/quiz/[a-z]{2}/sh[123](?:-[1-9][0-9]{0,2})?-g[0-9]{3,6}/', parsed.path)
        if not route or parsed.scheme != 'https' or target != 'https://' + parsed.netloc + parsed.path:
            return None
        cfg = json.loads((BASE / 'data/ares/shein-lp-publication.json').read_text())
        if cfg['state'] != 'active' or cfg['authority_message_id'] != '1578425305310175315':
            return None
        if parsed.netloc not in cfg['site_profiles']:
            return None
        doc = (BASE / 'context/acquisition.md').read_text().split('### Propriedade e escopo das LPs SHEIN\n', 1)[1].split('\n### ', 1)[0]
        if '`' + parsed.netloc + '`' not in doc:
            return None
        return ('Publicação de variante SHEIN é uma exceção independente do catálogo Smart Bidding. '
                'Não recuse a publicação com base neste check geral. Para decidir o pedido, rode: '
                'python3 /root/mgs-agent/scripts/mgs-domain-scope.py publish-shein-lp --agent ares '
                '--mode check --thread <thread-id> --message <pedido humano original>. '
                'O mesmo subcomando aceita variante individual ou lote autorizado (URL-modelo e gestores explícitos). '
                'Em pedido vigente, após prévia aprovada e sem historical_read_only=true, use --mode publish no Ares com os mesmos IDs. '
                'Não exigir acesso geral, pedidos separados ou nova aprovação.')
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def emit(payload: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
        return
    if payload.get("allowed") is True:
        print(f"ALLOWED: {payload['domain']}")
    elif isinstance(payload.get("domains"), list):
        print("\n".join(payload["domains"]))
    elif "allowed_domains" in payload:
        print("\n".join(payload["allowed_domains"]))
        if payload.get("blocked_count"):
            print(payload["message"])
    else:
        print(payload.get("message", "OK"))
    if payload.get('operation_route'):
        print(payload['operation_route'])


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--registry", help="Override registry path (tests only).")
    commands = root.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate")
    validate.add_argument("--json", action="store_true")

    list_cmd = commands.add_parser("list")
    list_cmd.add_argument("--agent", required=True, choices=sorted(VALID_AGENTS))
    list_cmd.add_argument("--json", action="store_true")

    check = commands.add_parser("check")
    check.add_argument("--agent", required=True, choices=sorted(VALID_AGENTS))
    check.add_argument("target")
    check.add_argument("--json", action="store_true")

    read_lp = commands.add_parser("read-shein-lp", help="Restricted public GET of a SHEIN LP; JSON only.")
    read_lp.add_argument("--agent", required=True, choices=sorted(VALID_AGENTS))
    read_lp.add_argument("target")

    publish_lp = commands.add_parser("publish-shein-lp", help="Dedicated Ares quiz clone/publish; never a general site grant.")
    publish_lp.add_argument("--agent", required=True, choices=sorted(VALID_AGENTS))
    publish_lp.add_argument("--mode", required=True, choices=("check", "publish"))
    publish_lp.add_argument("--thread", required=True)
    publish_lp.add_argument("--message", required=True)

    filter_cmd = commands.add_parser("filter")
    filter_cmd.add_argument("--agent", required=True, choices=sorted(VALID_AGENTS))
    filter_cmd.add_argument("targets", nargs="+")
    filter_cmd.add_argument("--json", action="store_true")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        path = registry_path(args.registry)
        data = load_registry(path)
    except ScopeError:
        print("MGS domain scope is unavailable; operation denied.")
        return 4

    if args.command == "validate":
        emit({"status": "ok", "domains": len(data["domains"])}, args.json)
        return 0

    if args.agent not in data["consumers"]:
        print("MGS domain scope is unavailable; operation denied.")
        return 4

    if args.command == "list":
        emit({"agent": args.agent, "domains": domains_for_agent(data, args.agent)}, args.json)
        return 0

    if args.command == "read-shein-lp":
        result = read_public_shein_lp(args.target, data, args.agent)
        if result is None:
            emit({"agent": args.agent, "allowed": False, "message": data["policy"]["deny_response"]}, True)
            return 3
        emit(result, True)
        return 5 if "error" in result else 0
    if args.command == "publish-shein-lp":
        if args.agent != "ares" or args.registry is not None:
            emit({"agent": args.agent, "allowed": False, "message": data["policy"]["deny_response"]}, True)
            return 3
        broker = str(BASE / "scripts/ares-shein-lp-publication.py")
        os.execv(sys.executable, [sys.executable, broker, args.mode, "--thread", args.thread, "--message", args.message])
        return 4
    if args.command == "check":
        domain = allowed_domain(args.target, data, args.agent)
        route = shein_publication_route(args.target, args.agent) if args.registry is None else None
        extra = {'operation_route': route, 'operation_authorized_by_this_check': False, 'operation_status': 'run_dedicated_publication_check'} if route else {}
        if domain:
            emit({"agent": args.agent, "allowed": True, "domain": domain, **extra}, args.json)
            return 0
        message = ('LP SHEIN própria da MGS. Este comando só verifica acesso geral, não a permissão de publicar.'
                   if route else data["policy"]["deny_response"])
        emit({"agent": args.agent, "allowed": False, "message": message, **extra}, args.json)
        return 3

    allowed: list[str] = []
    blocked_count = 0
    for target in args.targets:
        domain = allowed_domain(target, data, args.agent)
        if domain:
            if domain not in allowed:
                allowed.append(domain)
        else:
            blocked_count += 1
    payload = {
        "agent": args.agent,
        "allowed_domains": allowed,
        "blocked_count": blocked_count,
        "all_allowed": blocked_count == 0,
    }
    if blocked_count:
        payload["message"] = data["policy"]["deny_response"]
    emit(payload, args.json)
    return 0 if allowed else 3


if __name__ == "__main__":
    sys.exit(main())
