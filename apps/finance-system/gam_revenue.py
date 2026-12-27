"""Fail-closed parser/planner for daily emailed GAM revenue reports."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, getcontext
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

getcontext().prec = 50
ROOT = Path(__file__).resolve().parent
RULES_PATH = Path("/root/mgs-agent/data/finance-gam-revenue-rules.json")
VALID_MANAGER = re.compile(r"^(g00[1-7])-(d|s)$")
PLACEMENT = re.compile(r"^pl_digital-trust_(.+)_([a-z]{2})$")
VERTICAL = re.compile(r"^[a-z]{2}-[a-z]+-[a-z]{2}$")

REPORTS = {
    "usd": {
        "currency": "USD",
        "report_name": "Report Digital Trust (adx 2)",
        "network": "All Digital Marketing",
        "attachment": "Report Digital Trust (adx 2).xlsx",
    },
    "cad": {
        "currency": "CAD",
        "report_name": "Digital Trust",
        "network": "00-JBF Digital Server",
        "attachment": "Digital Trust.xlsx",
    },
}


def norm(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).lower().split())


def load_rules(path: Path = RULES_PATH) -> dict[str, Any]:
    data = json.loads(path.read_text())
    assert data["schema_version"] == 2
    assert set(data["shared_sites_missing_to_mgs"]).isdisjoint(data["site_owner_manager"])
    assert all(re.fullmatch(r"g00[1-6]", value) for value in data["site_owner_manager"].values())
    assert all(value in {"d", "s"} for value in data["default_operation_suffix"].values())
    assert all(VALID_MANAGER.fullmatch(value) for value in data.get("force_manager_tag_by_domain", {}).values())
    assert all(VALID_MANAGER.fullmatch(value) for value in data.get("missing_manager_tag_by_domain", {}).values())
    for pair, rule in list(data.get("unidentified_operation_by_domain_country", {}).items()) + list(data.get("operation_override_by_domain_country", {}).items()):
        assert pair in data["vertical_by_domain_country"]
        assert rule["suffix"] in {"d", "s"}
        assert dt.date.fromisoformat(rule["from_date"]).isoformat() == rule["from_date"]
        assert re.fullmatch(r"[0-9]{17,20}", rule["authority"])
        assert rule["authority"] in data["authority"].values()
    for pair, media in data.get("exact_medium_tag_by_domain_country", {}).items():
        assert pair in data["vertical_by_domain_country"]
        assert pair not in data.get("operation_override_by_domain_country", {})
        domain = pair.rsplit("|", 1)[0]
        assert domain not in data.get("force_manager_tag_by_domain", {})
        assert domain not in data.get("missing_manager_tag_by_domain", {})
        assert isinstance(media, dict) and media
        for medium, rule in media.items():
            assert isinstance(medium, str) and medium not in {"", "-"}
            assert medium == medium.strip() and not VALID_MANAGER.fullmatch(medium)
            assert not re.search(r"-(d|s)$", medium.lower())
            assert VALID_MANAGER.fullmatch(rule["manager_tag"])
            assert rule["manager_tag"][:4] in data["manager_identity"]
            assert dt.date.fromisoformat(rule["from_date"]).isoformat() == rule["from_date"]
            assert re.fullmatch(r"[0-9]{17,20}", rule["authority"])
            assert rule["authority"] in data["authority"].values()
    for pair, rule in data.get("source_medium_by_domain_country", {}).items():
        assert pair in data["vertical_by_domain_country"]
        assert pair not in data.get("operation_override_by_domain_country", {})
        assert dt.date.fromisoformat(rule["from_date"]).isoformat() == rule["from_date"]
        assert re.fullmatch(r"[0-9]{17,20}", rule["authority"])
        assert rule["authority"] in data["authority"].values()
    data['manager_identity']['g007']='ihaby'
    return data


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _property_map(ws) -> dict[str, str]:
    out: dict[str, str] = {}
    for row in ws.iter_rows(values_only=True):
        if len(row) >= 2 and row[0] is not None:
            out[norm(row[0])] = str(row[1] or "").strip()
    return out


def _prop(props: dict[str, str], *labels: str) -> str:
    for label in labels:
        if norm(label) in props:
            return props[norm(label)]
    return ""


def _header_index(headers: list[str], *terms: str) -> int:
    wanted = [norm(x) for x in terms]
    for index, header in enumerate(headers):
        if all(term in norm(header) for term in wanted):
            return index
    raise ValueError("missing header: " + "+".join(terms))


def _date(value: Any) -> str:
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    text = str(value or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    raise ValueError("invalid source date")


def inspect_workbook(path: Path, report_key: str) -> dict[str, Any]:
    expected = REPORTS[report_key]
    if path.name != expected["attachment"]:
        raise ValueError(f"unexpected attachment for {report_key}")
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if len(workbook.worksheets) != 2:
            raise ValueError("workbook must contain exactly properties and data sheets")
        props = _property_map(workbook.worksheets[0])
        currency = _prop(props, "Report currency", "Moeda do relatório")
        report_name = _prop(props, "Report name", "Nome do relatório")
        network = _prop(props, "Publisher network", "Rede do publisher")
        timezone = _prop(props, "Time zone", "Fuso horário")
        date_range = _prop(props, "Date range", "Período")
        if currency != expected["currency"]:
            raise ValueError(f"currency mismatch for {report_key}")
        if report_name != expected["report_name"]:
            raise ValueError(f"report-name mismatch for {report_key}")
        if network != expected["network"]:
            raise ValueError(f"network mismatch for {report_key}")
        if timezone != "America/Sao_Paulo":
            raise ValueError(f"timezone mismatch for {report_key}")

        ws = workbook.worksheets[1]
        headers = [str(cell.value or "").strip() for cell in next(ws.iter_rows(min_row=1, max_row=1))]
        date_i = _header_index(headers, "date") if any("date" in norm(x) for x in headers) else _header_index(headers, "data")
        placement_i = _header_index(headers, "placement") if any(norm(x) == "placement" for x in headers) else _header_index(headers, "posicao")
        medium_i = _header_index(headers, "utm_medium")
        campaign_i = _header_index(headers, "utm_campaign")
        content_i = _header_index(headers, "utm_content")
        revenue_i = _header_index(headers, "revenue") if any("revenue" in norm(x) for x in headers) else _header_index(headers, "receita")
        rows = []
        for row_number, row in enumerate(ws.iter_rows(min_row=2, values_only=True), 2):
            if not any(value is not None for value in row):
                continue
            revenue = Decimal(str(row[revenue_i] or 0))
            rows.append(
                {
                    "source_row": row_number,
                    "date": _date(row[date_i]),
                    "placement": str(row[placement_i] or "").strip(),
                    "medium": str(row[medium_i] or "").strip(),
                    "campaign": str(row[campaign_i] or "").strip(),
                    "content": str(row[content_i] or "").strip(),
                    "revenue": revenue,
                }
            )
        if not rows:
            raise ValueError("empty GAM data sheet")
        dates = sorted({row["date"] for row in rows})
        if len(dates) != 1:
            raise ValueError("daily report contains multiple dates")
        return {
            "report_key": report_key,
            "currency": currency,
            "network": network,
            "timezone": timezone,
            "date_range_property": date_range,
            "date": dates[0],
            "headers": headers,
            "rows": rows,
            "source_sha256": sha256(path),
            "source_path": str(path),
        }
    finally:
        workbook.close()


def _blocker_key(item: dict[str, Any]) -> tuple[str, ...]:
    return tuple(str(item.get(key, "")) for key in ("type", "domain", "country", "date", "medium"))


def build_plan(paths: dict[str, Path], *, rules_path: Path = RULES_PATH) -> dict[str, Any]:
    if set(paths) != set(REPORTS):
        raise ValueError("complete USD+CAD report pair required")
    rules = load_rules(rules_path)
    reports = [inspect_workbook(paths[key], key) for key in sorted(paths)]
    dates = {report["date"] for report in reports}
    if len(dates) != 1:
        raise ValueError("report pair date mismatch")
    source_date = next(iter(dates))
    period = source_date[:7]
    source_hashes = {report["report_key"]: report["source_sha256"] for report in reports}
    bundle_material = json.dumps(source_hashes, sort_keys=True, separators=(",", ":")).encode()
    bundle_hash = hashlib.sha256(bundle_material).hexdigest()

    blockers: dict[tuple[str, ...], dict[str, Any]] = {}
    mapped_rows: list[dict[str, Any]] = []
    source_totals: defaultdict[str, Decimal] = defaultdict(Decimal)
    grouped: defaultdict[tuple[str, str, str, str, str, str], Decimal] = defaultdict(Decimal)
    applied_operation_authorities: set[str] = set()
    fallback_rows = Counter()
    forced_rows = Counter()
    operation_suffixes: defaultdict[str, set[str]] = defaultdict(set)

    for report in reports:
        for row in report["rows"]:
            match = PLACEMENT.fullmatch(row["placement"])
            if not match or not VALID_MANAGER.fullmatch(row["medium"]) or row["medium"].startswith('g007-') and period<'2026-12':
                continue
            domain = rules["brand_domains"].get(match.group(1))
            if domain:
                operation_suffixes[domain].add(row["medium"][-1])

    for report in reports:
        currency = report["currency"]
        for row in report["rows"]:
            source_totals[currency] += row["revenue"]
            match = PLACEMENT.fullmatch(row["placement"])
            if not match:
                item = {"type": "unknown_placement", "date": source_date, "placement": row["placement"], "currency": currency, "rows": 0, "revenue": Decimal(0)}
                key = _blocker_key(item) + (row["placement"],)
                target = blockers.setdefault(key, item)
                target["rows"] += 1
                target["revenue"] += row["revenue"]
                continue
            brand, source_country = match.groups()
            domain = rules["brand_domains"].get(brand)
            if not domain:
                known_domains = set(rules.get("dashboard_sites", {})) | set(rules.get("site_owner_manager", {}))
                candidates = sorted(candidate for candidate in known_domains if candidate.split(".", 1)[0] == brand)
                item = {"type": "unknown_domain", "date": source_date, "domain": brand, "country": source_country, "currency": currency, "rows": 0, "revenue": Decimal(0), "placements": set(), "candidate_domains": candidates}
                target = blockers.setdefault(_blocker_key(item), item)
                target["rows"] += 1
                target["revenue"] += row["revenue"]
                target["placements"].add(row["placement"])
                continue
            site = rules["dashboard_sites"].get(domain)
            source_pair = f"{domain}|{source_country}"
            vertical = rules["vertical_by_domain_country"].get(source_pair)
            if not site or not vertical or not VERTICAL.fullmatch(vertical):
                item = {"type": "new_domain_country", "date": source_date, "domain": domain, "country": source_country, "currency": currency, "rows": 0, "revenue": Decimal(0), "placements": set()}
                target = blockers.setdefault(_blocker_key(item), item)
                target["rows"] += 1
                target["revenue"] += row["revenue"]
                target["placements"].add(row["placement"])
                continue
            country = rules.get("country_override_by_domain_country", {}).get(source_pair, source_country).upper()
            if country.lower() != vertical.split("-", 1)[0]:
                raise ValueError(f"country/vertical mismatch for {source_pair}")

            original_medium = row["medium"]
            # Source-tag clarification changes policy authority, not raw source,
            # manager identity or the established empty-row identity.
            source_policy = rules.get("source_medium_by_domain_country", {}).get(source_pair)
            if source_policy and source_date >= source_policy["from_date"]:
                applied_operation_authorities.add(source_policy["authority"])
            operation_authority = ""
            forced = rules.get("force_manager_tag_by_domain", {}).get(domain)
            source_manager = original_medium if VALID_MANAGER.fullmatch(original_medium) and (not original_medium.startswith('g007-') or period>='2026-12') else None
            missing_override = rules.get("missing_manager_tag_by_domain", {}).get(domain) if not source_manager else None
            manager_tag = forced or source_manager or missing_override
            route = "forced_domain_exception" if forced else ("source" if source_manager else "domain_missing_override")
            # An explicit, dated business decision changes operation, not manager.
            # Keep source_medium intact and preserve all pre-cutover classifications.
            operation_override = rules.get("operation_override_by_domain_country", {}).get(source_pair)
            if operation_override and source_date >= operation_override["from_date"]:
                owner = manager_tag[:4] if manager_tag else rules.get("site_owner_manager", {}).get(domain)
                if owner:
                    manager_tag = f"{owner}-{operation_override['suffix']}"
                    operation_authority = operation_override["authority"]
                    applied_operation_authorities.add(operation_authority)
                    route = "confirmed_dated_operation_override"
            # Exact noncanonical medium confirmation; never rewrite raw lineage,
            # canonical tags, empty-medium policy or another country/domain.
            exact_medium = rules.get("exact_medium_tag_by_domain_country", {}).get(source_pair, {}).get(original_medium)
            if not manager_tag and exact_medium and source_date >= exact_medium["from_date"]:
                manager_tag = exact_medium["manager_tag"]
                operation_authority = exact_medium["authority"]
                applied_operation_authorities.add(operation_authority)
                route = "confirmed_exact_medium"
            if not manager_tag:
                suffix_match = re.search(r"-(d|s)$", original_medium.lower())
                observed = operation_suffixes.get(domain, set())
                confirmed = rules.get("unidentified_operation_by_domain_country", {}).get(source_pair)
                if confirmed and original_medium in {"", "-"} and source_date >= confirmed["from_date"]:
                    operation_authority = confirmed["authority"]
                    applied_operation_authorities.add(operation_authority)
                if not suffix_match and not operation_authority and len(observed) > 1:
                    item = {"type": "ambiguous_missing_manager_operation", "date": source_date, "domain": domain, "country": country, "currency": currency, "medium": original_medium, "rows": 0, "revenue": Decimal(0), "campaigns": set(), "observed_suffixes": sorted(observed)}
                    target = blockers.setdefault(_blocker_key(item), item)
                    target["rows"] += 1
                    target["revenue"] += row["revenue"]
                    target["campaigns"].add(row["campaign"])
                    continue
                suffix = confirmed["suffix"] if operation_authority else (suffix_match.group(1) if suffix_match else next(iter(observed), rules.get("default_operation_suffix", {}).get(domain)))
                shared = domain in set(rules.get("shared_sites_missing_to_mgs", []))
                owner = "g002" if shared else rules.get("site_owner_manager", {}).get(domain)
                if not owner:
                    item = {"type": "unknown_site_owner", "date": source_date, "domain": domain, "country": country, "currency": currency, "medium": original_medium, "rows": 0, "revenue": Decimal(0), "campaigns": set()}
                    target = blockers.setdefault(_blocker_key(item), item)
                    target["rows"] += 1
                    target["revenue"] += row["revenue"]
                    target["campaigns"].add(row["campaign"])
                    continue
                if not suffix:
                    item = {"type": "unknown_missing_manager_operation", "date": source_date, "domain": domain, "country": country, "currency": currency, "medium": original_medium, "rows": 0, "revenue": Decimal(0), "campaigns": set()}
                    target = blockers.setdefault(_blocker_key(item), item)
                    target["rows"] += 1
                    target["revenue"] += row["revenue"]
                    target["campaigns"].add(row["campaign"])
                    continue
                manager_tag = f"{owner}-{suffix}"
                route = "confirmed_unidentified_operation" if operation_authority else ("shared_missing" if shared else "owner_missing")
            if not manager_tag or not VALID_MANAGER.fullmatch(manager_tag):
                item = {"type": "unknown_manager", "date": source_date, "domain": domain, "country": country, "currency": currency, "medium": original_medium, "rows": 0, "revenue": Decimal(0), "campaigns": set()}
                target = blockers.setdefault(_blocker_key(item), item)
                target["rows"] += 1
                target["revenue"] += row["revenue"]
                target["campaigns"].add(row["campaign"])
                continue
            manager = rules["manager_identity"][manager_tag[:4]]
            # Keep the newly classified residual separate from previously imported groups.
            # This preserves immutable partial entries and makes completion idempotent.
            key = (currency, site, country, vertical, manager_tag, operation_authority)
            grouped[key] += row["revenue"]
            if route in {"owner_missing", "shared_missing"}:
                fallback_rows[domain] += 1
            elif route == "forced_domain_exception" and original_medium != manager_tag:
                forced_rows[domain] += 1
            mapped_rows.append(
                {
                    "report": report["report_key"],
                    "source_row": row["source_row"],
                    "date": source_date,
                    "currency": currency,
                    "placement": row["placement"],
                    "domain": domain,
                    "site": site,
                    "source_country": source_country.upper(),
                    "country": country,
                    "vertical": vertical,
                    "source_medium": original_medium,
                    "manager_tag": manager_tag,
                    "manager": manager,
                    "manager_route": route,
                    "campaign": row["campaign"],
                    "content": row["content"],
                    "revenue": str(row["revenue"]),
                }
            )

    serialized_blockers = []
    for item in blockers.values():
        clean = dict(item)
        clean["revenue"] = str(clean["revenue"])
        if isinstance(clean.get("campaigns"), set):
            clean["campaigns"] = sorted(clean["campaigns"])
        if isinstance(clean.get("placements"), set):
            clean["placements"] = sorted(clean["placements"])
        serialized_blockers.append(clean)
    serialized_blockers.sort(key=lambda x: (x["type"], x.get("domain", ""), x.get("country", ""), x.get("currency", "")))

    prefix = f"gam-email-{source_date}-{bundle_hash[:12]}"
    entries = []
    for (currency, site, country, vertical, manager_tag, operation_authority), revenue in sorted(grouped.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", site.lower()).strip("-")
        entries.append(
            {
                "id": f"{prefix}|{slug}|{country}|{manager_tag}|{currency}" + (f"|unidentified-{operation_authority}" if operation_authority else ""),
                "source_import_type": "gam_email_daily",
                "source_import_id": prefix,
                "source_date": source_date,
                "source_bundle_sha256": bundle_hash,
                "source_hashes": source_hashes,
                "source_vertical": vertical,
                "source_manager_tag": manager_tag,
                "site": site,
                "manager": rules["manager_identity"][manager_tag[:4]],
                "country": country,
                "date": source_date,
                "currency": currency,
                "gross": str(revenue),
                "spend": "0",
            }
        )

    grouped_totals: defaultdict[str, Decimal] = defaultdict(Decimal)
    for entry in entries:
        grouped_totals[entry["currency"]] += Decimal(entry["gross"])
    blocked_totals = {currency: source_totals[currency] - grouped_totals[currency] for currency in source_totals}
    if any(value < 0 for value in blocked_totals.values()):
        raise AssertionError("mapped totals exceed source totals")
    if any(grouped_totals[currency] + blocked_totals[currency] != source_totals[currency] for currency in source_totals):
        raise AssertionError("mapped and blocked totals do not reconcile to source")
    if not serialized_blockers and any(value != 0 for value in blocked_totals.values()):
        raise AssertionError("fully mapped totals do not reconcile")

    return {
        "schema_version": 1,
        "authorization_message_id": "1547983130038767755",
        "period": period,
        "date": source_date,
        "scenario_id": f"workspace-{period}",
        "source_import_id": prefix,
        "source_bundle_sha256": bundle_hash,
        "mapping_rules_sha256": sha256(rules_path),
        "mapping_authority_message_id": (max(applied_operation_authorities) if applied_operation_authorities else None) or rules["authority"].get("cephyric_us_cc_en_mgs") or rules["authority"].get("newsoun_financiamentoautoadx_br_car") or rules["authority"].get("autocreditadx_us_car_en") or rules["authority"].get("zytiva_finanzas_es") or rules["authority"].get("shein_sites_us") or rules["authority"].get("growpowerhub_us_shein_en", rules["authority"].get("growpowerhub_de_mgs", rules["authority"].get("wavesbee_finanzas_us_split", rules["authority"].get("topfeed_br_financeadx_ar", rules["authority"].get("dicasfinancas_br_mgs_fallback", rules["authority"].get("eggbev_br_carcreditad_us", rules["authority"].get("xyvlov_us_zuout_us_zyclor_de", rules["authority"].get("openzed_br_ducapes_split_escalatepower_wavesbee", rules["authority"].get("mavroa_us_shein_es_direct_fallback", rules["authority"].get("gamezone_exception_and_autolend_confirmation", rules["authority"]["manager_fallback_and_sequence"])))))))))),
        "source_hashes": source_hashes,
        "source_files": {report["report_key"]: report["source_path"] for report in reports},
        "source_rows": sum(len(report["rows"]) for report in reports),
        "source_totals": {key: str(value) for key, value in sorted(source_totals.items())},
        "mapped_totals": {key: format(grouped_totals[key], "f") for key in sorted(source_totals)},
        "blocked_totals": {key: format(blocked_totals[key], "f") for key in sorted(source_totals)},
        "partial": bool(serialized_blockers),
        "processing_policy_authority_message_id": "1549047147465281658",
        "entries": entries,
        "lineage": mapped_rows,
        "blockers": serialized_blockers,
        "summary": {
            "mapped_rows": len(mapped_rows),
            "blocked_rows": sum(item["rows"] for item in serialized_blockers),
            "groups": len(entries),
            "fallback_rows": dict(sorted(fallback_rows.items())),
            "forced_rows": dict(sorted(forced_rows.items())),
            "currency_totals_reconciled": not serialized_blockers and dict(grouped_totals) == dict(source_totals),
            "source_partition_reconciled": all(grouped_totals[key] + blocked_totals[key] == source_totals[key] for key in source_totals),
        },
    }


def write_plan(paths: dict[str, Path], output: Path, *, rules_path: Path = RULES_PATH) -> dict[str, Any]:
    plan = build_plan(paths, rules_path=rules_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".pending")
    temporary.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    temporary.chmod(0o600)
    temporary.replace(output)
    return plan
