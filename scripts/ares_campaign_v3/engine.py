from __future__ import annotations
from .creative_media import creative_body, matches as media_creative_matches
from . import progress
from .prestaged_reconciliation import copy_parameters

from request_serialization import serialized_engine

import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any, Callable
from urllib.parse import urlencode

from .coordination import AccountWriterLeaseStore
from .planning import BundlePlan, Planner
from .prevalidation import validate_account_policy, verify_prevalidation
from .quota import LaneQuotaStore, QuotaBlocked
from .schema import Manifest
from .transport import BatchOperation, BatchResult, BatchTransportError


ENGINE_RELEASE_VERSION = "3.6.8"


class EngineDisabled(RuntimeError):
    pass


class ExecutionFailed(RuntimeError):
    pass


class ReadbackCooldownDeferred(RuntimeError):
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = int(retry_after_seconds)
        super().__init__("bundle writes completed; consolidated readback deferred to the next quota window")


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _same_iso_instant(left: Any, right: Any) -> bool:
    try:
        a = datetime.fromisoformat(str(left).replace("Z", "+00:00"))
        b = datetime.fromisoformat(str(right).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False
    return a.astimezone(timezone.utc) == b.astimezone(timezone.utc)


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", value).strip("-")[:120] or "request"


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        handle.flush(); os.fsync(handle.fileno())
    os.replace(tmp, path)
    parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(parent_fd)
    finally: os.close(parent_fd)


def _copied_id(result: BatchResult, *keys: str) -> str:
    for key in keys:
        value = result.body.get(key)
        if isinstance(value, (str, int)) and str(value):
            return str(value)
        if isinstance(value, list) and value:
            item = value[0]
            if isinstance(item, dict) and item.get("id"):
                return str(item["id"])
            if isinstance(item, (str, int)):
                return str(item)
    if result.body.get("id"):
        return str(result.body["id"])
    raise ExecutionFailed(f"copy response missing ID for {result.name}")


class CampaignEngine:
    def __init__(self, config: dict[str, Any], *, transport_factory: Callable[[str], Any], read_only: bool = False):
        self.config = config
        self.read_only = read_only
        self.transport_factory = transport_factory
        self.planner = Planner(bundle_size=int(config.get("bundle_size", 2)), max_ads_per_batch=int(config.get("max_ads_per_batch", 10)))
        self.quota = None if read_only else LaneQuotaStore(
            config["state_root"],
            soft_score=int(config.get("soft_score", 100)),
            hard_score=int(config.get("hard_score", 120)),
            window_seconds=int(config.get("score_window_seconds", 300)),
            development_score_max=int(config.get("development_access_score_max", 60)),
            standard_score_max=int(config.get("standard_access_score_max", 9000)),
        )
        self.writer_leases = None if read_only else AccountWriterLeaseStore(config["state_root"])
        self.audit_root = Path(config["audit_root"])
        self._audit_lock = threading.Lock()

    def dry_run(self, manifest: Manifest) -> dict[str, Any]:
        validate_account_policy(manifest, self.config)
        plan = self.planner.build(manifest)
        from .credential_routing import plan_routes
        plan = plan_routes(plan,manifest,self.config)
        summary = plan.summary()
        from .image_sourcing import RECIPE, legacy_count
        legacy_images = sum(legacy_count(c) for c in manifest.campaigns) if manifest.operation == 'SHEIN-US-DIRECT' else 0
        from .operation_binding import EGGBEV_DIRECT, HOLD
        result = {
            "status": "DRY_RUN_OK",
            "request_id": manifest.request_id,
            "manifest_digest": manifest.digest,
            "campaign_count": len(manifest.campaigns),
            "plan": summary,
            "network_calls": 0,
            "writes": 0,
            "effective_payload_recovery": {"recipe": RECIPE, "legacy_image_slots": legacy_images,
                "fresh_zero_ads_readback_required": bool(legacy_images), "meta_acceptance_verified": False},
        }
        if manifest.operation == EGGBEV_DIRECT:
            # Two Discord resources verified; the existing transport may retry GETs.
            result.update(admission="PLAN_ONLY", writes_enabled=False, hold=HOLD,
                          discord_resources_verified=2, meta_calls=0)
            result.pop("network_calls")  # legacy zero is not true for authenticated Discord origin
        return result

    def _points(self, bundle: BundlePlan) -> int:
        points_by_mode = self.config.get("points_per_mode") or {}
        points = 0
        account = (self.config.get('accounts') or {}).get(bundle.account_id) or {}
        cap = account.get('target_page_replacement') or {}
        for campaign in bundle.campaigns:
            unit = int(points_by_mode.get(campaign.mode, 45))
            if campaign.mode=='clone_target_prestaged' and cap.get('quota_basis')=='planned_writes_x2_with_readback_margin':
                from .target_page_clone import stages
                operations=[op for stage in stages((campaign,)) for op in stage.operations]
                declared=int(cap.get('quota_points_per_campaign') or 0)
                if cap.get('enabled') is not True or cap.get('account_id')!=campaign.account_id or any(op.method!='POST' for op in operations) or declared<max(2*len(operations),len(operations)+3):
                    raise ExecutionFailed('replacement quota estimate understates planned writes')
                unit=declared
            points += unit
        from .image_sourcing import legacy_count
        if (self.config.get('accounts', {}).get(bundle.account_id) or {}).get('operation') == 'SHEIN-US-DIRECT':
            points += 3 * sum(bool(legacy_count(c)) for c in bundle.campaigns)
        return points

    @staticmethod
    def _readback_only_record(bundle: BundlePlan, record: dict[str, Any]) -> bool:
        if bundle.campaigns[0].mode == "pure_clone" and not bundle.campaigns[0].ads:
            return (
                str(record.get("stage") or "") == "copies_updated_readback_pending"
                and len(record.get("campaign_ids") or []) == len(bundle.campaigns)
            )
        expected_ads = sum(len(campaign.ads) for campaign in bundle.campaigns)
        return (
            str(record.get("stage") or "") == "children_created_readback_pending"
            and len(record.get("campaign_ids") or []) == len(bundle.campaigns)
            and len(record.get("adset_ids") or []) == len(bundle.campaigns)
            and len(record.get("ad_ids") or []) == expected_ads
            and int(record.get("created_children") or 0) == expected_ads
        )

    def _recovery_points(self, bundle: BundlePlan, record: dict[str, Any]) -> int:
        if self._readback_only_record(bundle, record):
            per_campaign = int(self.config.get("readback_recovery_points_per_campaign", 3))
            return max(1, per_campaign * len(bundle.campaigns))
        return self._points(bundle)

    def _readback_retry_seconds(self, bundle: BundlePlan) -> int:
        safety = max(0, int(self.config.get("quota_retry_safety_seconds", 5)))
        default = max(
            int(self.config.get("score_window_seconds", 300)) + safety,
            int(self.config.get("development_access_readback_cooldown_seconds", 0)),
        )
        snapshot = self.quota.snapshot((bundle.app_key, bundle.account_id))
        live = snapshot.get("live_usage") or {}
        candidates = [default]
        try:
            reset_seconds = int(float(live.get("reset_time_duration") or 0))
        except (TypeError, ValueError):
            reset_seconds = 0
        if reset_seconds > 0:
            candidates.append(reset_seconds + safety)

        def collect_estimates(value: Any) -> None:
            if isinstance(value, dict):
                for key, child in value.items():
                    if str(key) == "estimated_time_to_regain_access":
                        try:
                            minutes = float(child)
                        except (TypeError, ValueError):
                            minutes = 0.0
                        if minutes > 0:
                            candidates.append(int(minutes * 60) + safety)
                    else:
                        collect_estimates(child)
            elif isinstance(value, list):
                for child in value:
                    collect_estimates(child)

        collect_estimates(live.get("business_usage"))
        return max(candidates)

    def _requires_development_cooldown(self, bundle: BundlePlan) -> bool:
        if int(self.config.get("development_access_readback_cooldown_seconds", 0)) <= 0:
            return False
        snapshot = self.quota.snapshot((bundle.app_key, bundle.account_id))
        tier = str(((snapshot.get("live_usage") or {}).get("ads_api_access_tier") or "")).lower()
        return tier != "standard_access"

    def _recommended_transient_retry_seconds(
        self,
        bundle: BundlePlan,
        quota: dict[str, Any],
        exc: BatchTransportError,
    ) -> int | None:
        children = [row for row in (exc.detail.get("children") or []) if isinstance(row, dict)]
        if not children:
            return None
        transient_code2 = all(
            int(((row.get("error") or {}).get("code") or 0)) == 2
            and (row.get("error") or {}).get("is_transient") is True
            for row in children
        )
        if not transient_code2:
            return None
        hard_score = int(quota.get("hard_score") or self.config.get("hard_score", 120))
        current = int(quota.get("points") or 0)
        remaining = max(0, hard_score - current)
        if remaining >= self._points(bundle):
            return max(1, int(self.config.get("quota_retry_safety_seconds", 5)))
        return self._readback_retry_seconds(bundle)

    def _batch(self, bundle: BundlePlan, transport: Any, operations: list[BatchOperation], stage: str) -> list[BatchResult]:
        from . import reviewed_ad_schedule
        operations = reviewed_ad_schedule.prepare(bundle, operations, stage)
        journal = progress.begin(operations, stage)
        try:
            results = transport.execute(operations, stage)
            progress.finish(journal, results)
            reviewed_ad_schedule.verify_results(bundle, results)
            return results
        except BatchTransportError as exc:
            progress.finish(journal, [], exc.detail)
            raise
        finally:
            headers = getattr(transport, "last_outer_headers", None)
            if isinstance(headers, dict) and headers:
                self.quota.observe_headers((bundle.app_key, bundle.account_id), headers)

    @staticmethod
    def _timed_start() -> tuple[dict[str, Any], float]:
        return {"started_at": _utc()}, perf_counter()

    @staticmethod
    def _timed_finish(row: dict[str, Any], started: float) -> None:
        row["finished_at"] = _utc()
        row["duration_ms"] = round((perf_counter() - started) * 1000, 3)

    @staticmethod
    def _readback_ops(campaign_ids: list[str]) -> list[BatchOperation]:
        operations: list[BatchOperation] = []
        for index, campaign_id in enumerate(campaign_ids, 1):
            operations.extend([
                BatchOperation(f"readback_campaign_{index}", "GET", f"{campaign_id}?fields=id,account_id,name,status,effective_status,configured_status,daily_budget,bid_strategy,start_time", kind="readback"),
                BatchOperation(f"readback_adsets_{index}", "GET", f"{campaign_id}/adsets?fields=id,name,status,effective_status,configured_status,start_time,bid_amount,bid_constraints,bid_strategy,promoted_object,targeting,attribution_spec,billing_event,optimization_goal,is_dynamic_creative&limit=50", kind="readback"),
                BatchOperation(f"readback_ads_{index}", "GET", f"{campaign_id}/ads?fields=id,name,status,effective_status,configured_status,adset_id,source_ad_id,ad_schedule_start_time,ad_schedule_end_time,issues_info,failed_delivery_checks,creative{{id,name,status,object_story_id,effective_object_story_id,object_story_spec,asset_feed_spec,instagram_user_id,contextual_multi_ads,media_sourcing_spec,url_tags,degrees_of_freedom_spec}}&limit=50", kind="readback"),
            ])
        return operations

    def _run_pure_bundle(self, bundle: BundlePlan, transport: Any, record: dict[str, Any]) -> list[str]:
        timing, started = self._timed_start()
        record["timings"]["copy_submit"] = timing
        copy_results = self._batch(bundle, transport, list(bundle.stages[0].operations), "pure_clone_copy")
        self._timed_finish(timing, started)
        campaign_ids = [_copied_id(row, "copied_campaign_id", "copied_campaigns") for row in copy_results]
        record["campaign_ids"] = campaign_ids
        record["stage"] = "copies_created_update_pending"
        update_ops = [
            BatchOperation(
                f"pure_clone_update_{index}", "POST", campaign_id,
                body={"name": campaign.name, **campaign.campaign_updates, "start_time": campaign.start_time, "status": campaign.status},
                kind="campaign_update",
            )
            for index, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, campaign_ids), 1)
        ]
        timing, started = self._timed_start()
        record["timings"]["pure_clone_update"] = timing
        self._batch(bundle, transport, update_ops, "pure_clone_update")
        self._timed_finish(timing, started)
        record["stage"] = "copies_updated_readback_pending"
        timing, started = self._timed_start()
        record["timings"]["readback"] = timing
        readbacks = self._batch(bundle, transport, self._readback_ops(campaign_ids), "consolidated_readback")
        self._timed_finish(timing, started)
        record["readback_children"] = len(readbacks)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
        return campaign_ids

    def _recover_pure_bundle(self, bundle: BundlePlan, transport: Any, record: dict[str, Any]) -> list[str]:
        campaign_ids = [str(value) for value in record.get("campaign_ids") or []]
        if len(campaign_ids) != len(bundle.campaigns):
            inventory = self._batch(bundle, transport, [BatchOperation(
                "recovery_campaign_inventory", "GET",
                f"act_{bundle.account_id}/campaigns?fields=id,name,status,effective_status,configured_status&limit=500",
                kind="readback",
            )], "recovery_campaign_inventory")[0].body.get("data") or []
            campaign_ids = []
            for campaign in bundle.campaigns:
                matches = [row for row in inventory if str(row.get("name") or "") == campaign.name]
                if len(matches) != 1:
                    raise ExecutionFailed("pure clone recovery cannot safely identify every partial copy by exact target name")
                campaign_ids.append(str(matches[0]["id"]))
            record["campaign_ids"] = campaign_ids

        if self._readback_only_record(bundle, record):
            record["recovery"] = {
                "mode": "consolidated_readback_only",
                "blind_replay_blocked": True,
                "write_replay_blocked": True,
                "started_at": _utc(),
                "mutation_calls": 0,
            }
        else:
            direct_reads = self._batch(bundle, transport, [
                BatchOperation(
                    f"recovery_campaign_{index}", "GET",
                    f"{campaign_id}?fields=id,name,status,configured_status,daily_budget,start_time",
                    kind="readback",
                )
                for index, campaign_id in enumerate(campaign_ids, 1)
            ], "recovery_campaign_readback")
            updates = []
            for index, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, campaign_ids), 1):
                live = next(row for row in direct_reads if row.name == f"recovery_campaign_{index}").body
                desired = {"name": campaign.name, **campaign.campaign_updates, "start_time": campaign.start_time, "status": campaign.status}
                budget_matches = "daily_budget" not in desired or str(live.get("daily_budget") or "") == str(desired["daily_budget"])
                status_matches = str(live.get("configured_status") or live.get("status") or "").upper() == campaign.status
                start_matches = _same_iso_instant(live.get("start_time"), campaign.start_time)
                if str(live.get("name") or "") != campaign.name or not budget_matches or not status_matches or not start_matches:
                    updates.append(BatchOperation(
                        f"recovery_pure_clone_update_{index}", "POST", campaign_id,
                        body=desired, kind="campaign_update",
                    ))
            if updates:
                self._batch(bundle, transport, updates, "recovery_pure_clone_update")
            record["stage"] = "copies_updated_readback_pending"
            record["recovery"] = {
                "mode": "readback_then_missing_only_pure_clone",
                "blind_replay_blocked": True,
                "write_replay_blocked": True,
                "started_at": _utc(),
                "mutation_calls": len(updates),
            }

        timing, started = self._timed_start()
        record["timings"]["recovery_consolidated_readback"] = timing
        readbacks = self._batch(bundle, transport, self._readback_ops(campaign_ids), "recovery_consolidated_readback")
        self._timed_finish(timing, started)
        record["readback_children"] = len(readbacks)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
        record["recovery"]["finished_at"] = _utc()
        record["stage"] = "readback_complete_recovered"
        return campaign_ids

    def _run_prestaged_bundle(self, bundle: BundlePlan, transport: Any, record: dict[str, Any]) -> list[str]:
        timing, started = self._timed_start()
        record["timings"]["copy_submit"] = timing
        copy_results = self._batch(bundle, transport, list(bundle.stages[0].operations), "campaign_copy")
        self._timed_finish(timing, started)
        campaign_ids = [_copied_id(row, "copied_campaign_id", "copied_campaigns") for row in copy_results]
        record["campaign_ids"] = campaign_ids
        record["stage"] = "campaign_copies_created"

        adset_copy_ops: list[BatchOperation] = []
        for index, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, campaign_ids), 1):
            adset_copy_ops.append(BatchOperation(
                f"adset_copy_{index}", "POST", f"{campaign.source_adset_id}/copies",
                body={
                    "campaign_id": campaign_id,
                    "deep_copy": "false",
                    "status_option": campaign.status,
                    "start_time": campaign.start_time,
                    "rename_options": {"rename_strategy": "NO_RENAME"},
                },
                kind="adset_copy",
            ))
        timing, started = self._timed_start()
        record["timings"]["adset_copy"] = timing
        adset_results = self._batch(bundle, transport, adset_copy_ops, "adset_copy")
        self._timed_finish(timing, started)
        adset_ids: list[str] = []
        for index in range(len(bundle.campaigns)):
            result = next(row for row in adset_results if row.name == f"adset_copy_{index + 1}")
            adset_ids.append(_copied_id(result, "copied_adset_id", "copied_adsets"))
        record["adset_ids"] = adset_ids
        record["stage"] = "adsets_created"

        from .cbo_bid import shell_payloads
        shell_update_ops: list[BatchOperation] = []
        for index, (campaign, campaign_id, adset_id) in enumerate(zip(bundle.campaigns, campaign_ids, adset_ids), 1):
            campaign_body, adset_body = shell_payloads(campaign, adset_id, source_strategy=(self.config.get('source_bid_strategies') or {}).get(campaign.source_campaign_id))
            shell_update_ops.extend([
                BatchOperation(f"campaign_update_{index}", "POST", campaign_id,
                               body=campaign_body, kind="campaign_update"),
                BatchOperation(f"adset_update_{index}", "POST", adset_id,
                               body=adset_body, kind="adset_update"),
            ])
        timing, started = self._timed_start()
        record["timings"]["shell_normalize"] = timing
        self._batch(bundle, transport, shell_update_ops, "campaign_adset_update")
        self._timed_finish(timing, started)
        record["stage"] = "shells_normalized"

        routes = {campaign.creative_materialization_route for campaign in bundle.campaigns}
        if len(routes) != 1:
            raise ExecutionFailed("a bundle cannot mix creative materialization routes")
        two_phase = routes.issubset({"existing_post_two_phase", "full_media_two_phase", "source_definition_two_phase"})
        if two_phase:
            materialize_ops: list[BatchOperation] = []
            for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, adset_ids), 1):
                for ai, ad in enumerate(campaign.ads, 1):
                    override: dict[str, Any] = {}
                    degrees = ad.creative_payload.get("degrees_of_freedom_spec")
                    if degrees:
                        override["degrees_of_freedom_spec"] = degrees
                    copy_body: dict[str, Any] = {
                        "adset_id": adset_id,
                        "status_option": "PAUSED",
                        "rename_options": {"rename_strategy": "NO_RENAME"},
                    }
                    if override:
                        copy_body["creative_parameters"] = override
                    materialize_ops.extend(
                        [
                            BatchOperation(
                                f"existing_post_ad_copy_{ci}_{ai}",
                                "POST",
                                f"{ad.source_ad_id}/copies",
                                body=copy_body,
                                kind="existing_post_ad_copy",
                            ),
                            BatchOperation(
                                f"existing_post_creative_{ci}_{ai}",
                                "POST",
                                f"act_{bundle.account_id}/adcreatives",
                                body=creative_body(ad.creative_payload),
                                kind="creative_create",
                            ),
                        ]
                    )
            timing, started = self._timed_start()
            record["timings"]["existing_post_copy_and_creative"] = timing
            materialized = self._batch(
                bundle,
                transport,
                materialize_ops,
                "existing_post_copy_and_creative",
            )
            self._timed_finish(timing, started)
            copied_ad_ids: list[str] = []
            creative_ids: list[str] = []
            for ci, campaign in enumerate(bundle.campaigns, 1):
                for ai in range(1, len(campaign.ads) + 1):
                    copied = next(
                        row
                        for row in materialized
                        if row.name == f"existing_post_ad_copy_{ci}_{ai}"
                    )
                    creative = next(
                        row
                        for row in materialized
                        if row.name == f"existing_post_creative_{ci}_{ai}"
                    )
                    copied_ad_ids.append(_copied_id(copied, "copied_ad_id"))
                    creative_ids.append(_copied_id(creative, "id"))
            record["ad_ids"] = copied_ad_ids
            record["creative_ids"] = creative_ids
            record["created_children"] = len(copied_ad_ids)
            record["stage"] = "existing_post_children_materialized_attach_pending"
            attach_ops: list[BatchOperation] = []
            offset = 0
            for campaign in bundle.campaigns:
                for ad in campaign.ads:
                    attach_ops.append(
                        BatchOperation(
                            f"existing_post_attach_{offset + 1}",
                            "POST",
                            copied_ad_ids[offset],
                            body={
                                "name": ad.name,
                                "creative": {"creative_id": creative_ids[offset]},
                                "status": campaign.status,
                            },
                            kind="existing_post_ad_attach",
                        )
                    )
                    offset += 1
            timing, started = self._timed_start()
            record["timings"]["existing_post_attach"] = timing
            self._batch(bundle, transport, attach_ops, "existing_post_ad_attach")
            self._timed_finish(timing, started)
            record["stage"] = "children_created_readback_pending"
        else:
            ad_copy_ops: list[BatchOperation] = []
            from .shein_native_inheritance import parameters
            for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, adset_ids), 1):
                for ai, ad in enumerate(campaign.ads, 1):
                    ad_copy_ops.append(BatchOperation(
                        f"ad_copy_{ci}_{ai}", "POST", f"{ad.source_ad_id}/copies",
                        body={
                            "adset_id": adset_id,
                            "creative_parameters": copy_parameters(parameters(campaign, ad), (self.config.get('accounts', {}).get(bundle.account_id) or {}).get('operation')),
                            "status_option": campaign.status,
                            "rename_options": {"rename_strategy": "NO_RENAME"},
                        },
                        kind="ad_copy_with_creative",
                    ))
            timing, started = self._timed_start()
            record["timings"]["ad_copies"] = timing
            from .image_sourcing import resolve_operations
            ad_copy_ops = resolve_operations(self, bundle, transport, record, ad_copy_ops)
            ad_copy_results = self._batch(bundle, transport, ad_copy_ops, "ad_copy_with_creative")
            self._timed_finish(timing, started)
            copied_ad_ids = []
            for ci, campaign in enumerate(bundle.campaigns, 1):
                for ai in range(1, len(campaign.ads) + 1):
                    result = next(row for row in ad_copy_results if row.name == f"ad_copy_{ci}_{ai}")
                    copied_ad_ids.append(_copied_id(result, "copied_ad_id"))
            record["ad_ids"] = copied_ad_ids
            record["created_children"] = len(copied_ad_ids)
            record["stage"] = "ads_copied_with_lineage"

            ad_name_ops: list[BatchOperation] = []
            offset = 0
            for campaign in bundle.campaigns:
                for ad in campaign.ads:
                    from .shein_reference_destination import update_body
                    ad_name_ops.append(BatchOperation(
                        f"ad_name_update_{offset + 1}", "POST", copied_ad_ids[offset],
                        body=update_body(campaign, ad),
                        kind="ad_name_update",
                    ))
                    offset += 1
            timing, started = self._timed_start()
            record["timings"]["ad_name_normalize"] = timing
            self._batch(bundle, transport, ad_name_ops, "ad_name_update")
            self._timed_finish(timing, started)
            record["stage"] = "children_created_readback_pending"

        if len(bundle.campaigns) >= 2 and self._requires_development_cooldown(bundle):
            retry_after = self._readback_retry_seconds(bundle)
            record["readback_cooldown"] = {
                "reason": "development_access_score_decay",
                "retry_after_seconds": retry_after,
                "write_replay_blocked": True,
                "deferred_at": _utc(),
            }
            raise ReadbackCooldownDeferred(retry_after)

        timing, started = self._timed_start()
        record["timings"]["readback"] = timing
        readbacks = self._batch(bundle, transport, self._readback_ops(campaign_ids), "consolidated_readback")
        self._timed_finish(timing, started)
        record["readback_children"] = len(readbacks)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
        return campaign_ids

    def _run_from_zero_bundle(self, bundle: BundlePlan, transport: Any, record: dict[str, Any]) -> list[str]:
        timing, started = self._timed_start()
        record["timings"]["campaign_create"] = timing
        campaign_ops = [
            BatchOperation(
                f"campaign_create_{index}", "POST", f"act_{bundle.account_id}/campaigns",
                body={**campaign.campaign_create, "name": campaign.name, "status": "PAUSED"},
                kind="campaign_create",
            )
            for index, campaign in enumerate(bundle.campaigns, 1)
        ]
        campaign_results = self._batch(bundle, transport, campaign_ops, "campaign_create")
        self._timed_finish(timing, started)
        campaign_ids = [_copied_id(row, "id") for row in campaign_results]
        record["campaign_ids"] = campaign_ids
        record["stage"] = "campaigns_created_from_zero"

        adset_ops = [
            BatchOperation(
                f"adset_create_{index}", "POST", f"act_{bundle.account_id}/adsets",
                body={
                    **campaign.adset_create,
                    "name": campaign.adset_name,
                    "campaign_id": campaign_id,
                    "status": "ACTIVE",
                    "start_time": campaign.start_time,
                },
                kind="adset_create",
            )
            for index, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, campaign_ids), 1)
        ]
        timing, started = self._timed_start()
        record["timings"]["adset_create"] = timing
        adset_results = self._batch(bundle, transport, adset_ops, "adset_create")
        self._timed_finish(timing, started)
        adset_ids = [_copied_id(row, "id") for row in adset_results]
        record["adset_ids"] = adset_ids
        record["stage"] = "adsets_created_from_zero"

        creative_ops = []
        for ci, campaign in enumerate(bundle.campaigns, 1):
            for ai, ad in enumerate(campaign.ads, 1):
                creative_ops.append(BatchOperation(
                    f"creative_create_{ci}_{ai}", "POST", f"act_{bundle.account_id}/adcreatives",
                    body=ad.creative_payload, kind="creative_create",
                ))
        timing, started = self._timed_start()
        record["timings"]["creative_create"] = timing
        creative_results = self._batch(bundle, transport, creative_ops, "creative_create")
        self._timed_finish(timing, started)
        creative_ids = [_copied_id(row, "id") for row in creative_results]
        record["creative_ids"] = creative_ids
        record["stage"] = "creatives_created_from_zero"

        ad_ops = []
        offset = 0
        for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, adset_ids), 1):
            for ai, ad in enumerate(campaign.ads, 1):
                ad_ops.append(BatchOperation(
                    f"ad_create_{ci}_{ai}", "POST", f"act_{bundle.account_id}/ads",
                    body={
                        "name": ad.name,
                        "adset_id": adset_id,
                        "creative": {"creative_id": creative_ids[offset]},
                        "status": "ACTIVE",
                        **({"source_ad_id": ad.source_ad_id} if ad.source_ad_id else {}),
                    },
                    kind="ad_create",
                ))
                offset += 1
        timing, started = self._timed_start()
        record["timings"]["ad_create"] = timing
        ad_results = self._batch(bundle, transport, ad_ops, "ad_create")
        self._timed_finish(timing, started)
        ad_ids = [_copied_id(row, "id") for row in ad_results]
        record["ad_ids"] = ad_ids
        record["created_children"] = len(ad_ids)
        record["stage"] = "ads_created_from_zero"

        finalize_ops = [
            BatchOperation(
                f"campaign_finalize_{index}", "POST", campaign_id,
                body={"status": campaign.status}, kind="campaign_finalize",
            )
            for index, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, campaign_ids), 1)
        ]
        timing, started = self._timed_start()
        record["timings"]["campaign_finalize"] = timing
        self._batch(bundle, transport, finalize_ops, "campaign_finalize")
        self._timed_finish(timing, started)
        record["stage"] = "children_created_readback_pending"

        if len(bundle.campaigns) >= 2 and self._requires_development_cooldown(bundle):
            retry_after = self._readback_retry_seconds(bundle)
            record["readback_cooldown"] = {
                "reason": "development_access_score_decay",
                "retry_after_seconds": retry_after,
                "write_replay_blocked": True,
                "deferred_at": _utc(),
            }
            raise ReadbackCooldownDeferred(retry_after)

        timing, started = self._timed_start()
        record["timings"]["readback"] = timing
        readbacks = self._batch(bundle, transport, self._readback_ops(campaign_ids), "consolidated_readback")
        self._timed_finish(timing, started)
        record["readback_children"] = len(readbacks)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
        return campaign_ids

    @staticmethod
    def _remember_existing_post_creatives(record: dict[str, Any], detail: dict[str, Any]) -> None:
        """Keep successful standalone IDs even when a later recovery overwrites the error."""
        for child in detail.get("successful_children") or []:
            match = re.fullmatch(
                r"existing_post_(?:recovery_)?creative_(\d+)_(\d+)",
                str(child.get("name") or ""),
            )
            creative_id = str((child.get("ids") or {}).get("id") or "")
            if not match or not creative_id:
                continue
            slot = f"{int(match.group(1))}.{int(match.group(2))}"
            known = record.setdefault("existing_post_creative_ids", {})
            if slot in known and str(known[slot]) != creative_id:
                record.setdefault("existing_post_creative_conflicts", {})[slot] = [
                    str(known[slot]), creative_id,
                ]
            else:
                known[slot] = creative_id

    def _recover_existing_post_bundle(
        self,
        bundle: BundlePlan,
        transport: Any,
        record: dict[str, Any],
    ) -> list[str]:
        """Recover two-phase existing-post ads without replaying campaign shells."""
        if record.get("stage") in {None, "campaign_copies_created", "adsets_created"} or not record.get("adset_ids"):
            from .shell_recovery import reconcile
            reconcile(self, bundle, transport, record)
        campaign_ids = [str(value) for value in record.get("campaign_ids") or []]
        adset_ids = [str(value) for value in record.get("adset_ids") or []]
        if len(campaign_ids) != len(bundle.campaigns) or len(adset_ids) != len(bundle.campaigns):
            raise ExecutionFailed(
                "existing-post recovery is missing campaign/adset identities"
            )
        if self._readback_only_record(bundle, record):
            record["recovery"] = {
                "mode": "consolidated_readback_only_existing_post",
                "blind_replay_blocked": True,
                "write_replay_blocked": True,
                "started_at": _utc(),
                "mutation_calls": 0,
            }
            timing, started = self._timed_start()
            record["timings"]["recovery_consolidated_readback"] = timing
            reads = self._batch(
                bundle,
                transport,
                self._readback_ops(campaign_ids),
                "recovery_consolidated_readback",
            )
            self._timed_finish(timing, started)
            record["readback_children"] = len(reads)
            record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in reads]
            record["recovery"]["finished_at"] = _utc()
            record["stage"] = "readback_complete_recovered"
            return campaign_ids

        record["recovery"] = {
            "mode": "readback_then_missing_only_existing_post",
            "blind_replay_blocked": True,
            "started_at": _utc(),
        }
        inventory_ops = [
            BatchOperation(
                f"existing_post_recovery_ads_{ci}",
                "GET",
                f"{campaign_id}/ads?fields=id,name,status,configured_status,adset_id,source_ad_id,creative{{id,name,object_story_id,effective_object_story_id,object_story_spec,asset_feed_spec,instagram_user_id,contextual_multi_ads,url_tags}}&limit=100",
                kind="readback",
            )
            for ci, campaign_id in enumerate(campaign_ids, 1)
        ]
        self._remember_existing_post_creatives(
            record, (record.get("error") or {}).get("detail") or {},
        )
        if record.get("existing_post_creative_conflicts"):
            raise ExecutionFailed("existing-post recovery has conflicting persisted creative IDs")
        ordered_slots = [
            (ci, ai)
            for ci, campaign in enumerate(bundle.campaigns, 1)
            for ai in range(1, len(campaign.ads) + 1)
        ]
        known_creatives = dict(record.get("existing_post_creative_ids") or {})
        ordered_ids = record.get("creative_ids") or []
        if len(ordered_ids) == len(ordered_slots):
            for (ci, ai), creative_id in zip(ordered_slots, ordered_ids):
                if creative_id:
                    slot = f"{ci}.{ai}"
                    if slot in known_creatives and str(known_creatives[slot]) != str(creative_id):
                        raise ExecutionFailed("existing-post recovery has conflicting persisted creative IDs")
                    known_creatives[slot] = str(creative_id)
        creative_fields = "id,name,account_id,object_story_id,effective_object_story_id,object_story_spec,asset_feed_spec,instagram_user_id,contextual_multi_ads,media_sourcing_spec,url_tags,degrees_of_freedom_spec"
        for ci, ai in ordered_slots:
            creative_id = str(known_creatives.get(f"{ci}.{ai}") or "")
            if creative_id:
                inventory_ops.append(BatchOperation(
                    f"existing_post_recovery_creative_id_{ci}_{ai}", "GET",
                    f"{creative_id}?fields={creative_fields}", kind="readback",
                ))
        permit_target_only = getattr(self, '_all_existing_post_children_rejected', lambda *_: False)(bundle, record)
        needs_inventory = not permit_target_only and any(
            not known_creatives.get(f"{ci}.{ai}") for ci, ai in ordered_slots
        )
        # Reconcile the complete account edge using compact identity pages.
        # Full definitions for old unrelated creatives make pagination slow and
        # hit the 100-page guard before recent request objects are reached.
        from .shein_reviewed_background_batch import creative_inventory_limit
        creative_inventory_path = (
            f"act_{bundle.account_id}/adcreatives?fields=id,name&limit={creative_inventory_limit()}"
        )
        if needs_inventory:
            inventory_ops.append(BatchOperation(
                "existing_post_recovery_creatives", "GET", creative_inventory_path,
                kind="readback",
            ))
        timing, started = self._timed_start()
        record["timings"]["existing_post_recovery_inventory"] = timing
        inventory = self._batch(
            bundle, transport, inventory_ops, "existing_post_recovery_inventory",
        )
        if permit_target_only:
            if len(inventory) != len(campaign_ids) or any(r.code != 200 or r.body.get('data') != []
                    or (r.body.get('paging') or {}).get('next') for r in inventory):
                raise ExecutionFailed('Direct rejected-child recovery requires complete empty target ad edges')
            record['recovery']['creative_inventory_mode'] = 'explicit_rejections_and_empty_target_ad_edges'
        creative_inventory: list[dict[str, Any]] = []
        if needs_inventory:
            page = next(row for row in inventory if row.name == "existing_post_recovery_creatives").body
            seen_cursors: set[str] = set()
            page_count = 0
            while True:
                page_count += 1
                creative_inventory.extend(page.get("data") or [])
                paging = page.get("paging") or {}
                if not paging.get("next"):
                    break
                cursor = str((paging.get("cursors") or {}).get("after") or "")
                if not cursor or cursor in seen_cursors or page_count >= 100:
                    raise ExecutionFailed("invalid creative inventory pagination")
                seen_cursors.add(cursor)
                page = self._batch(bundle, transport, [BatchOperation(
                    f"existing_post_recovery_creatives_page_{page_count + 1}", "GET",
                    creative_inventory_path + "&" + urlencode({"after": cursor}),
                    kind="readback",
                )], "existing_post_recovery_inventory_page")[0].body
            record["recovery"]["creative_inventory_pages"] = page_count
            unique: dict[str, dict[str, Any]] = {}
            for creative in creative_inventory:
                creative_id = str(creative.get("id") or "")
                if not creative_id:
                    raise ExecutionFailed("creative inventory contains a row without id")
                if creative_id in unique:
                    for field in ("object_story_id", "effective_object_story_id", "url_tags"):
                        if unique[creative_id].get(field) != creative.get(field):
                            raise ExecutionFailed("creative inventory changed during pagination")
                unique[creative_id] = creative
            creative_inventory = list(unique.values())
            expected_names = [
                str(bundle.campaigns[ci - 1].ads[ai - 1].creative_payload.get("name") or "")
                for ci, ai in ordered_slots
                if not known_creatives.get(f"{ci}.{ai}")
            ]
            candidates = [row for row in creative_inventory if any(
                name and (str(row.get("name") or "") == name
                          or str(row.get("name") or "").startswith(name + " "))
                for name in expected_names
            )]
            # A name only selects a candidate. Account/media/copy/tracking must
            # still be proven by a full GET before reusing any creative ID.
            creative_inventory = []
            for offset in range(0, len(candidates), 50):
                ops = [BatchOperation(
                    f"existing_post_recovery_candidate_{offset + i}", "GET",
                    f"{row['id']}?fields={creative_fields}", kind="readback",
                ) for i, row in enumerate(candidates[offset:offset + 50])]
                results = self._batch(bundle, transport, ops,
                                      "existing_post_recovery_inventory_candidates")
                for original, result in zip(candidates[offset:offset + 50], results):
                    if (str(result.body.get("id") or "") != str(original["id"])
                            or str(result.body.get("account_id") or "") != bundle.account_id):
                        raise ExecutionFailed("candidate creative identity mismatch")
                    creative_inventory.append(result.body)
        self._timed_finish(timing, started)
        live_by_campaign = {
            ci: list(
                next(
                    row
                    for row in inventory
                    if row.name == f"existing_post_recovery_ads_{ci}"
                ).body.get("data")
                or []
            )
            for ci in range(1, len(bundle.campaigns) + 1)
        }

        def creative_matches(value: dict[str, Any], expected: dict[str, Any]) -> bool:
            return media_creative_matches(value, expected)
        verified_known: dict[tuple[int, int], str] = {}
        for ci, ai in ordered_slots:
            persisted_id = str(known_creatives.get(f"{ci}.{ai}") or "")
            if not persisted_id:
                continue
            live_creative = next(
                row.body for row in inventory
                if row.name == f"existing_post_recovery_creative_id_{ci}_{ai}"
            )
            expected = bundle.campaigns[ci - 1].ads[ai - 1].creative_payload
            if (
                str(live_creative.get("id") or "") != persisted_id
                or str(live_creative.get("account_id") or "") != bundle.account_id
                or not creative_matches(live_creative, expected)
            ):
                raise ExecutionFailed(f"persisted creative identity mismatch at {ci}.{ai}")
            verified_known[(ci, ai)] = persisted_id

        resolved_ads: dict[tuple[int, int], str] = {}
        resolved_creatives: dict[tuple[int, int], str] = {}
        existing_rows: dict[tuple[int, int], dict[str, Any]] = {}
        missing_ops: list[BatchOperation] = []
        for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, adset_ids), 1):
            live_rows = live_by_campaign[ci]
            for ai, ad in enumerate(campaign.ads, 1):
                key = (ci, ai)
                ad_matches = [
                    row
                    for row in live_rows
                    if str(row.get("adset_id") or "") == adset_id
                    and str(row.get("source_ad_id") or "") == str(ad.source_ad_id)
                ]
                if len(ad_matches) > 1:
                    raise ExecutionFailed(
                        f"existing-post recovery found duplicate ad lineage at {ci}.{ai}"
                    )
                if ad_matches:
                    live = ad_matches[0]
                    ad_id = str(live.get("id") or "")
                    if not ad_id:
                        raise ExecutionFailed("existing-post recovery found ad without id")
                    resolved_ads[key] = ad_id
                    existing_rows[key] = live
                    live_creative = live.get("creative") or {}
                    if key not in verified_known and creative_matches(live_creative, ad.creative_payload):
                        resolved_creatives[key] = str(live_creative.get("id") or "")
                else:
                    override: dict[str, Any] = {}
                    degrees = ad.creative_payload.get("degrees_of_freedom_spec")
                    if degrees:
                        override["degrees_of_freedom_spec"] = degrees
                    body: dict[str, Any] = {
                        "adset_id": adset_id,
                        "status_option": "PAUSED",
                        "rename_options": {"rename_strategy": "NO_RENAME"},
                    }
                    if override:
                        body["creative_parameters"] = override
                    missing_ops.append(
                        BatchOperation(
                            f"existing_post_recovery_ad_copy_{ci}_{ai}",
                            "POST",
                            f"{ad.source_ad_id}/copies",
                            body=body,
                            kind="existing_post_ad_copy",
                        )
                    )
                if key not in resolved_creatives:
                    if key in verified_known:
                        resolved_creatives[key] = verified_known[key]
                        continue
                    name = str(ad.creative_payload.get("name") or "")
                    matches = [
                        row
                        for row in creative_inventory
                        if (
                            str(row.get("name") or "") == name
                            or (name and str(row.get("name") or "").startswith(name + " "))
                        )
                        and str(row.get("account_id") or bundle.account_id) == bundle.account_id
                        and creative_matches(row, ad.creative_payload)
                    ]
                    if len(matches) > 1:
                        raise ExecutionFailed(
                            f"existing-post recovery found duplicate creatives at {ci}.{ai}"
                        )
                    if matches:
                        resolved_creatives[key] = str(matches[0].get("id") or "")
                    else:
                        missing_ops.append(
                            BatchOperation(
                                f"existing_post_recovery_creative_{ci}_{ai}",
                                "POST",
                                f"act_{bundle.account_id}/adcreatives",
                                body=creative_body(ad.creative_payload),
                                kind="creative_create",
                            )
                        )
        if missing_ops:
            timing, started = self._timed_start()
            record["timings"]["existing_post_recovery_materialize"] = timing
            results = self._batch(
                bundle,
                transport,
                missing_ops,
                "existing_post_recovery_materialize",
            )
            self._timed_finish(timing, started)
            for result in results:
                match = re.fullmatch(
                    r"existing_post_recovery_(ad_copy|creative)_(\d+)_(\d+)",
                    result.name,
                )
                if not match:
                    raise ExecutionFailed("unexpected existing-post recovery result")
                key = (int(match.group(2)), int(match.group(3)))
                if match.group(1) == "ad_copy":
                    resolved_ads[key] = _copied_id(result, "copied_ad_id")
                else:
                    resolved_creatives[key] = _copied_id(result, "id")
        expected_count = sum(len(campaign.ads) for campaign in bundle.campaigns)
        if len(resolved_ads) != expected_count or len(resolved_creatives) != expected_count:
            raise ExecutionFailed("existing-post recovery did not resolve every child")
        ordered_keys = [
            (ci, ai)
            for ci, campaign in enumerate(bundle.campaigns, 1)
            for ai in range(1, len(campaign.ads) + 1)
        ]
        record["ad_ids"] = [resolved_ads[key] for key in ordered_keys]
        record["creative_ids"] = [resolved_creatives[key] for key in ordered_keys]
        record["existing_post_creative_ids"] = {
            f"{ci}.{ai}": resolved_creatives[(ci, ai)] for ci, ai in ordered_keys
        }
        record["created_children"] = expected_count
        attach_ops: list[BatchOperation] = []
        for ci, campaign in enumerate(bundle.campaigns, 1):
            for ai, ad in enumerate(campaign.ads, 1):
                key = (ci, ai)
                live = existing_rows.get(key) or {}
                live_creative = live.get("creative") or {}
                configured = str(
                    live.get("configured_status") or live.get("status") or ""
                ).upper()
                already_correct = (
                    creative_matches(live_creative, ad.creative_payload)
                    and str(live_creative.get("id") or "") == resolved_creatives[key]
                    and str(live.get("name") or "") == ad.name
                    and configured == campaign.status
                )
                if already_correct:
                    continue
                attach_ops.append(
                    BatchOperation(
                        f"existing_post_recovery_attach_{ci}_{ai}",
                        "POST",
                        resolved_ads[key],
                        body={
                            "name": ad.name,
                            "creative": {"creative_id": resolved_creatives[key]},
                            "status": campaign.status,
                        },
                        kind="existing_post_ad_attach",
                    )
                )
        if attach_ops:
            timing, started = self._timed_start()
            record["timings"]["existing_post_recovery_attach"] = timing
            self._batch(
                bundle,
                transport,
                attach_ops,
                "existing_post_recovery_attach",
            )
            self._timed_finish(timing, started)
        record["recovery"].update(
            existing_ads=expected_count
            - sum(op.kind == "existing_post_ad_copy" for op in missing_ops),
            missing_ads_created=sum(
                op.kind == "existing_post_ad_copy" for op in missing_ops
            ),
            missing_creatives_created=sum(
                op.kind == "creative_create" for op in missing_ops
            ),
            ads_attached=len(attach_ops),
            mutation_calls=len(missing_ops) + len(attach_ops),
        )
        record["stage"] = "children_created_readback_pending"
        if (
            (missing_ops or attach_ops)
            and self._requires_development_cooldown(bundle)
        ):
            retry_after = self._readback_retry_seconds(bundle)
            record["readback_cooldown"] = {
                "reason": "existing_post_recovery_write_requires_score_decay",
                "retry_after_seconds": retry_after,
                "write_replay_blocked": True,
                "deferred_at": _utc(),
            }
            raise ReadbackCooldownDeferred(retry_after)
        timing, started = self._timed_start()
        record["timings"]["recovery_consolidated_readback"] = timing
        reads = self._batch(
            bundle,
            transport,
            self._readback_ops(campaign_ids),
            "recovery_consolidated_readback",
        )
        self._timed_finish(timing, started)
        record["readback_children"] = len(reads)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in reads]
        record["recovery"]["finished_at"] = _utc()
        record["stage"] = "readback_complete_recovered"
        return campaign_ids

    def _recover_prestaged_bundle(self, bundle: BundlePlan, transport: Any, record: dict[str, Any]) -> list[str]:
        """Reconcile a partial prestaged bundle and create only missing ads."""
        routes = {campaign.creative_materialization_route for campaign in bundle.campaigns}
        if routes.issubset({"existing_post_two_phase", "full_media_two_phase", "source_definition_two_phase"}):
            return self._recover_existing_post_bundle(bundle, transport, record)
        if len(routes) != 1:
            raise ExecutionFailed("a bundle cannot mix creative materialization routes")
        campaign_ids = [str(value) for value in record.get("campaign_ids") or []]
        adset_ids = [str(value) for value in record.get("adset_ids") or []]
        if (len(campaign_ids) == len(bundle.campaigns)
                and (len(adset_ids) != len(bundle.campaigns)
                     or record.get('stage') in {None, 'campaign_copies_created', 'adsets_created'})
                and (self.config.get('accounts', {}).get(bundle.account_id) or {}).get('operation') == 'SHEIN-US-DIRECT'):
            # Reuse the readback-first shell recovery already used by two-phase
            # clones. It adopts existing adsets and copies only proven missing
            # children; campaign copies and their IDs are never replayed.
            from .shell_recovery import reconcile
            reconcile(self, bundle, transport, record)
            adset_ids = [str(value) for value in record.get('adset_ids') or []]
        if len(campaign_ids) != len(bundle.campaigns) or len(adset_ids) != len(bundle.campaigns):
            raise ExecutionFailed("partial prestaged bundle is missing campaign/adset identities")

        if self._readback_only_record(bundle, record):
            previous_recovery = record.get("recovery")
            if isinstance(previous_recovery, dict) and previous_recovery:
                record.setdefault("recovery_history", []).append(previous_recovery)
            record["recovery"] = {
                "mode": "consolidated_readback_only",
                "blind_replay_blocked": True,
                "write_replay_blocked": True,
                "started_at": _utc(),
                "existing_ads": len(record.get("ad_ids") or []),
                "missing_ads_created": 0,
                "mutation_calls": 0,
            }
            timing, started = self._timed_start()
            record["timings"]["recovery_consolidated_readback"] = timing
            readbacks = self._batch(bundle, transport, self._readback_ops(campaign_ids), "recovery_consolidated_readback")
            self._timed_finish(timing, started)
            record["readback_children"] = len(readbacks)
            record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
            record["recovery"]["finished_at"] = _utc()
            record["stage"] = "readback_complete_recovered"
            return campaign_ids

        record["recovery"] = {
            "mode": "readback_then_missing_only",
            "blind_replay_blocked": True,
            "started_at": _utc(),
        }
        from .cbo_bid import reconcile_shells
        reconcile_shells(self, bundle, transport, record, campaign_ids, adset_ids)
        recovery_reads = [
            BatchOperation(
                f"recovery_ads_{index}",
                "GET",
                f"{campaign_id}/ads?fields=id,name,status,effective_status,configured_status,adset_id,source_ad_id,issues_info,creative{{id,name,status,effective_object_story_id}}&limit=50",
                kind="readback",
            )
            for index, campaign_id in enumerate(campaign_ids, 1)
        ]
        timing, started = self._timed_start()
        record["timings"]["recovery_readback"] = timing
        read_results = self._batch(bundle, transport, recovery_reads, "recovery_existing_ads_readback")
        self._timed_finish(timing, started)

        live_by_campaign: dict[int, list[dict[str, Any]]] = {}
        for index in range(1, len(bundle.campaigns) + 1):
            result = next(row for row in read_results if row.name == f"recovery_ads_{index}")
            live_by_campaign[index] = list(result.body.get("data") or [])

        resolved: dict[tuple[int, int], str] = {}
        resolved_rows: dict[tuple[int, int], dict[str, Any]] = {}
        missing_ops: list[BatchOperation] = []
        redundant_ops: list[BatchOperation] = []
        from .prestaged_reconciliation import resolve_slot, copy_parameters
        from .prestaged_two_phase import rejected_slots, materialize as two_phase_materialize
        fallback_slots = rejected_slots(record) if (self.config.get('accounts', {}).get(bundle.account_id) or {}).get('operation') == 'SHEIN-US-DIRECT' and not routes.intersection({'source_definition_native_inherit','source_reference_destination_canary'}) else set()
        fallback_entries = []
        for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, adset_ids), 1):
            live_rows = live_by_campaign[ci]
            result_page = next(row for row in read_results if row.name == f"recovery_ads_{ci}")
            if result_page.body.get('paging', {}).get('next'):
                raise ExecutionFailed('prestaged recovery inventory incomplete; no writes')
            for ai, ad in enumerate(campaign.ads, 1):
                chosen, extras = resolve_slot(live_rows, ad, adset_id, record, ci, ai,
                    sum(str(s.source_ad_id) == str(ad.source_ad_id) for s in campaign.ads))
                for extra in extras:
                    if extra.get('status') != 'PAUSED':
                        raise ExecutionFailed('redundant copy is not PAUSED; preserve for review')
                    extra_id = str(extra['id'])
                    if extra_id not in record.setdefault('redundant_ad_ids', []):
                        record['redundant_ad_ids'].append(extra_id)
                    redundant_ops.append(BatchOperation('recovery_archive_redundant_'+extra_id,
                        'POST', extra_id, body={'status':'ARCHIVED'}, kind='ad_update'))
                if f'{ci}.{ai}' in fallback_slots and (not chosen or chosen.get('name') != ad.name):
                    fallback_entries.append((ci, ai, ad, adset_id, chosen))
                    continue
                if chosen:
                    resolved[(ci, ai)] = str(chosen.get("id") or "")
                    if not resolved[(ci, ai)]:
                        raise ExecutionFailed("recovery readback returned an ad without id")
                    resolved_rows[(ci, ai)] = chosen
                    continue
                from .shein_native_inheritance import parameters
                missing_ops.append(BatchOperation(
                    f"recovery_ad_copy_{ci}_{ai}",
                    "POST",
                    f"{ad.source_ad_id}/copies",
                    body={
                        "adset_id": adset_id,
                        "creative_parameters": copy_parameters(parameters(campaign, ad), (self.config.get('accounts', {}).get(bundle.account_id) or {}).get('operation')),
                        "status_option": campaign.status,
                        "rename_options": {"rename_strategy": "NO_RENAME"},
                    },
                    kind="ad_copy_with_creative",
                ))

        from .image_sourcing import resolve_operations
        missing_ops = resolve_operations(self, bundle, transport, record, missing_ops)

        if redundant_ops:
            self._batch(bundle, transport, redundant_ops, 'recovery_archive_journal_proven_duplicates')
            checks = [BatchOperation('verify_'+op.relative_url, 'GET',
                op.relative_url+'?fields=id,status', kind='readback') for op in redundant_ops]
            verified = self._batch(bundle, transport, checks, 'recovery_verify_archived_duplicates')
            if any(row.body.get('status') != 'ARCHIVED' for row in verified):
                raise ExecutionFailed('redundant copy archive not confirmed; no missing writes')

        if fallback_entries:
            resolved.update(two_phase_materialize(self, bundle, transport, record, fallback_entries))
            for ci, ai, _, _, _ in fallback_entries:
                resolved_rows[(ci,ai)] = record['prestaged_fallback_ad_readbacks'][f'{ci}.{ai}']

        if missing_ops:
            timing, started = self._timed_start()
            record["timings"]["recovery_missing_ad_copies"] = timing
            missing_results = self._batch(bundle, transport, missing_ops, "recovery_missing_ad_copies")
            self._timed_finish(timing, started)
            for result in missing_results:
                match = re.fullmatch(r"recovery_ad_copy_(\d+)_(\d+)", result.name)
                if not match:
                    raise ExecutionFailed("unexpected recovery ad-copy result name")
                resolved[(int(match.group(1)), int(match.group(2)))] = _copied_id(result, "copied_ad_id")

        expected_count = sum(len(campaign.ads) for campaign in bundle.campaigns)
        if len(resolved) != expected_count:
            raise ExecutionFailed("recovery did not resolve every expected ad")
        copied_ad_ids = [
            resolved[(ci, ai)]
            for ci, campaign in enumerate(bundle.campaigns, 1)
            for ai in range(1, len(campaign.ads) + 1)
        ]
        record["ad_ids"] = copied_ad_ids
        record["created_children"] = len(copied_ad_ids)
        record["recovery"]["existing_ads"] = expected_count - len(missing_ops)
        record["recovery"]["missing_ads_created"] = len(missing_ops)

        ad_name_ops: list[BatchOperation] = []
        offset = 0
        for ci, campaign in enumerate(bundle.campaigns, 1):
            for ai, ad in enumerate(campaign.ads, 1):
                live = resolved_rows.get((ci, ai))
                configured_status = str((live or {}).get("configured_status") or (live or {}).get("status") or "")
                if campaign.creative_materialization_route != 'source_reference_destination_canary' and live is not None and str(live.get("name") or "") == ad.name and configured_status == campaign.status:
                    offset += 1
                    continue
                from .shein_reference_destination import update_body
                ad_name_ops.append(BatchOperation(
                    f"recovery_ad_name_update_{offset + 1}",
                    "POST",
                    copied_ad_ids[offset],
                    body=update_body(campaign, ad),
                    kind="ad_name_update",
                ))
                offset += 1
        if ad_name_ops:
            timing, started = self._timed_start()
            record["timings"]["recovery_ad_name_normalize"] = timing
            self._batch(bundle, transport, ad_name_ops, "recovery_ad_name_update")
            self._timed_finish(timing, started)
        record["recovery"]["ads_normalized"] = len(ad_name_ops)
        record["recovery"]["unchanged_ads_skipped"] = expected_count - len(ad_name_ops)

        recovery_mutations = len(missing_ops) + len(ad_name_ops)
        record["recovery"]["mutation_calls"] = recovery_mutations
        estimated_recovery_points = (
            len(bundle.campaigns)
            + 3 * len(missing_ops)
            + 3 * len(ad_name_ops)
            + 3 * len(bundle.campaigns)
        )
        quota_recovery = record.get("quota_recovery") or {}
        reservation_covered_readback = (
            quota_recovery.get("idempotent") is False
            and int(quota_recovery.get("reserved_points") or 0) >= estimated_recovery_points
        )
        record["recovery"]["estimated_recovery_points"] = estimated_recovery_points
        record["recovery"]["reservation_covered_readback"] = reservation_covered_readback
        record["recovery"]["readback_deferred_after_mutation"] = False
        if recovery_mutations and self._requires_development_cooldown(bundle) and not reservation_covered_readback:
            retry_after = self._readback_retry_seconds(bundle)
            record["stage"] = "children_created_readback_pending"
            record["readback_cooldown"] = {
                "reason": "recovery_write_requires_fresh_score_decay",
                "retry_after_seconds": retry_after,
                "write_replay_blocked": True,
                "deferred_at": _utc(),
            }
            record["recovery"]["readback_deferred_after_mutation"] = True
            raise ReadbackCooldownDeferred(retry_after)

        timing, started = self._timed_start()
        record["timings"]["recovery_consolidated_readback"] = timing
        readbacks = self._batch(bundle, transport, self._readback_ops(campaign_ids), "recovery_consolidated_readback")
        self._timed_finish(timing, started)
        record["readback_children"] = len(readbacks)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
        record["recovery"]["finished_at"] = _utc()
        record["stage"] = "readback_complete_recovered"
        return campaign_ids

    def _recover_from_zero_bundle(self, bundle: BundlePlan, transport: Any, record: dict[str, Any]) -> list[str]:
        """Read back every layer and create only missing from-zero objects."""
        if self._readback_only_record(bundle, record):
            readback_campaign_ids = [str(value) for value in record.get("campaign_ids") or []]
            previous_recovery = record.get("recovery")
            if isinstance(previous_recovery, dict) and previous_recovery:
                record.setdefault("recovery_history", []).append(previous_recovery)
            record["recovery"] = {
                "mode": "consolidated_readback_only",
                "blind_replay_blocked": True,
                "write_replay_blocked": True,
                "started_at": _utc(),
                "mutation_calls": 0,
            }
            timing, started = self._timed_start()
            record["timings"]["recovery_consolidated_readback"] = timing
            readbacks = self._batch(bundle, transport, self._readback_ops(readback_campaign_ids), "recovery_consolidated_readback")
            self._timed_finish(timing, started)
            record["readback_children"] = len(readbacks)
            record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
            record["recovery"]["finished_at"] = _utc()
            record["stage"] = "readback_complete_recovered"
            return readback_campaign_ids

        record["recovery"] = {
            "mode": "readback_then_missing_only_from_zero",
            "blind_replay_blocked": True,
            "write_replay_blocked": True,
            "started_at": _utc(),
        }

        campaign_list = self._batch(bundle, transport, [BatchOperation(
            "recovery_campaign_inventory", "GET",
            f"act_{bundle.account_id}/campaigns?fields=id,name,status,effective_status,configured_status&limit=500",
            kind="readback",
        )], "recovery_campaign_inventory")[0].body.get("data") or []
        campaign_ids: list[str | None] = [None] * len(bundle.campaigns)
        recorded_campaigns = [str(value) for value in record.get("campaign_ids") or []]
        if len(recorded_campaigns) == len(bundle.campaigns):
            campaign_ids = list(recorded_campaigns)
        missing_campaign_ops = []
        for ci, campaign in enumerate(bundle.campaigns, 1):
            if campaign_ids[ci - 1]:
                continue
            matches = [
                row for row in campaign_list
                if str(row.get("name") or "") == campaign.name
                and str(row.get("configured_status") or row.get("status") or "").upper() not in {"DELETED", "ARCHIVED"}
            ]
            if len(matches) > 1:
                raise ExecutionFailed(f"from-zero recovery found duplicate campaign name at index {ci}")
            if matches:
                campaign_ids[ci - 1] = str(matches[0]["id"])
            else:
                missing_campaign_ops.append(BatchOperation(
                    f"recovery_campaign_create_{ci}", "POST", f"act_{bundle.account_id}/campaigns",
                    body={**campaign.campaign_create, "name": campaign.name, "status": "PAUSED"},
                    kind="campaign_create",
                ))
        if missing_campaign_ops:
            results = self._batch(bundle, transport, missing_campaign_ops, "recovery_missing_campaign_create")
            for result in results:
                ci = int(result.name.rsplit("_", 1)[1])
                campaign_ids[ci - 1] = _copied_id(result, "id")
        if any(not value for value in campaign_ids):
            raise ExecutionFailed("from-zero recovery could not resolve every campaign")
        resolved_campaign_ids = [str(value) for value in campaign_ids]
        record["campaign_ids"] = resolved_campaign_ids

        adset_reads = self._batch(bundle, transport, [
            BatchOperation(
                f"recovery_adsets_{ci}", "GET",
                f"{campaign_id}/adsets?fields=id,name,bid_amount,bid_constraints,bid_strategy,status,effective_status,configured_status,start_time&limit=50",
                kind="readback",
            )
            for ci, campaign_id in enumerate(resolved_campaign_ids, 1)
        ], "recovery_adset_inventory")
        recorded_adsets = [str(value) for value in record.get("adset_ids") or []]
        adset_ids: list[str | None] = list(recorded_adsets) if len(recorded_adsets) == len(bundle.campaigns) else [None] * len(bundle.campaigns)
        missing_adset_ops = []
        for ci, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, resolved_campaign_ids), 1):
            if adset_ids[ci - 1]:
                continue
            rows = next(row for row in adset_reads if row.name == f"recovery_adsets_{ci}").body.get("data") or []
            matches = [row for row in rows if str(row.get("name") or "") == str(campaign.adset_name)]
            if len(matches) > 1:
                raise ExecutionFailed(f"from-zero recovery found duplicate adset name at index {ci}")
            if matches:
                adset_ids[ci - 1] = str(matches[0]["id"])
            else:
                missing_adset_ops.append(BatchOperation(
                    f"recovery_adset_create_{ci}", "POST", f"act_{bundle.account_id}/adsets",
                    body={
                        **campaign.adset_create,
                        "name": campaign.adset_name,
                        "campaign_id": campaign_id,
                        "status": "ACTIVE",
                        "start_time": campaign.start_time,
                    },
                    kind="adset_create",
                ))
        if missing_adset_ops:
            results = self._batch(bundle, transport, missing_adset_ops, "recovery_missing_adset_create")
            for result in results:
                ci = int(result.name.rsplit("_", 1)[1])
                adset_ids[ci - 1] = _copied_id(result, "id")
        if any(not value for value in adset_ids):
            raise ExecutionFailed("from-zero recovery could not resolve every adset")
        resolved_adset_ids = [str(value) for value in adset_ids]
        record["adset_ids"] = resolved_adset_ids

        ad_reads = self._batch(bundle, transport, [
            BatchOperation(
                f"recovery_ads_{ci}", "GET",
                f"{campaign_id}/ads?fields=id,name,adset_id,status,configured_status,source_ad_id,creative{{id,name}}&limit=100",
                kind="readback",
            )
            for ci, campaign_id in enumerate(resolved_campaign_ids, 1)
        ], "recovery_ad_inventory")
        creative_inventory = self._batch(bundle, transport, [BatchOperation(
            "recovery_creative_inventory", "GET",
            f"act_{bundle.account_id}/adcreatives?fields=id,name,status&limit=500",
            kind="readback",
        )], "recovery_creative_inventory")[0].body.get("data") or []

        resolved_ads: dict[tuple[int, int], str] = {}
        resolved_creatives: dict[tuple[int, int], str] = {}
        missing_creative_ops = []
        for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, resolved_adset_ids), 1):
            rows = next(row for row in ad_reads if row.name == f"recovery_ads_{ci}").body.get("data") or []
            for ai, ad in enumerate(campaign.ads, 1):
                matches = [row for row in rows if str(row.get("name") or "") == ad.name and str(row.get("adset_id") or "") == adset_id]
                if len(matches) > 1:
                    raise ExecutionFailed(f"from-zero recovery found duplicate ad name at {ci}.{ai}")
                if matches:
                    if ad.source_ad_id and str(matches[0].get("source_ad_id") or "") != str(ad.source_ad_id):
                        raise ExecutionFailed(f"from-zero recovery found source_ad_id drift at {ci}.{ai}")
                    resolved_ads[(ci, ai)] = str(matches[0]["id"])
                    creative = matches[0].get("creative") or {}
                    if creative.get("id"):
                        resolved_creatives[(ci, ai)] = str(creative["id"])
                    continue
                creative_name = str(ad.creative_payload.get("name") or "")
                creative_matches = [row for row in creative_inventory if str(row.get("name") or "") == creative_name]
                if len(creative_matches) > 1:
                    raise ExecutionFailed(f"from-zero recovery found duplicate creative name at {ci}.{ai}")
                if creative_matches:
                    resolved_creatives[(ci, ai)] = str(creative_matches[0]["id"])
                else:
                    missing_creative_ops.append(BatchOperation(
                        f"recovery_creative_create_{ci}_{ai}", "POST", f"act_{bundle.account_id}/adcreatives",
                        body=ad.creative_payload, kind="creative_create",
                    ))
        if missing_creative_ops:
            results = self._batch(bundle, transport, missing_creative_ops, "recovery_missing_creative_create")
            for result in results:
                match = re.fullmatch(r"recovery_creative_create_(\d+)_(\d+)", result.name)
                if not match:
                    raise ExecutionFailed("unexpected from-zero recovery creative result")
                resolved_creatives[(int(match.group(1)), int(match.group(2)))] = _copied_id(result, "id")

        missing_ad_ops = []
        for ci, (campaign, adset_id) in enumerate(zip(bundle.campaigns, resolved_adset_ids), 1):
            for ai, ad in enumerate(campaign.ads, 1):
                if (ci, ai) in resolved_ads:
                    continue
                creative_id = resolved_creatives.get((ci, ai))
                if not creative_id:
                    raise ExecutionFailed(f"from-zero recovery missing creative identity at {ci}.{ai}")
                missing_ad_ops.append(BatchOperation(
                    f"recovery_ad_create_{ci}_{ai}", "POST", f"act_{bundle.account_id}/ads",
                    body={
                        "name": ad.name,
                        "adset_id": adset_id,
                        "creative": {"creative_id": creative_id},
                        "status": "ACTIVE",
                        **({"source_ad_id": ad.source_ad_id} if ad.source_ad_id else {}),
                    },
                    kind="ad_create",
                ))
        if missing_ad_ops:
            results = self._batch(bundle, transport, missing_ad_ops, "recovery_missing_ad_create")
            for result in results:
                match = re.fullmatch(r"recovery_ad_create_(\d+)_(\d+)", result.name)
                if not match:
                    raise ExecutionFailed("unexpected from-zero recovery ad result")
                resolved_ads[(int(match.group(1)), int(match.group(2)))] = _copied_id(result, "id")

        expected_count = sum(len(campaign.ads) for campaign in bundle.campaigns)
        if len(resolved_ads) != expected_count:
            raise ExecutionFailed("from-zero recovery did not resolve every expected ad")
        record["creative_ids"] = [
            resolved_creatives[(ci, ai)]
            for ci, campaign in enumerate(bundle.campaigns, 1)
            for ai in range(1, len(campaign.ads) + 1)
        ]
        record["ad_ids"] = [
            resolved_ads[(ci, ai)]
            for ci, campaign in enumerate(bundle.campaigns, 1)
            for ai in range(1, len(campaign.ads) + 1)
        ]
        record["created_children"] = expected_count

        direct_campaign_reads = self._batch(bundle, transport, [
            BatchOperation(f"recovery_campaign_status_{ci}", "GET", f"{campaign_id}?fields=id,status,configured_status", kind="readback")
            for ci, campaign_id in enumerate(resolved_campaign_ids, 1)
        ], "recovery_campaign_status_readback")
        finalize_ops = []
        for ci, (campaign, campaign_id) in enumerate(zip(bundle.campaigns, resolved_campaign_ids), 1):
            live = next(row for row in direct_campaign_reads if row.name == f"recovery_campaign_status_{ci}").body
            if str(live.get("configured_status") or live.get("status") or "") != campaign.status:
                finalize_ops.append(BatchOperation(
                    f"recovery_campaign_finalize_{ci}", "POST", campaign_id,
                    body={"status": campaign.status}, kind="campaign_finalize",
                ))
        if finalize_ops:
            self._batch(bundle, transport, finalize_ops, "recovery_campaign_finalize")

        record["recovery"].update({
            "missing_campaigns_created": len(missing_campaign_ops),
            "missing_adsets_created": len(missing_adset_ops),
            "missing_creatives_created": len(missing_creative_ops),
            "missing_ads_created": len(missing_ad_ops),
            "campaigns_finalized": len(finalize_ops),
        })
        recovery_mutations = sum(map(len, (
            missing_campaign_ops,
            missing_adset_ops,
            missing_creative_ops,
            missing_ad_ops,
            finalize_ops,
        )))
        record["recovery"]["mutation_calls"] = recovery_mutations
        if recovery_mutations and self._requires_development_cooldown(bundle):
            retry_after = self._readback_retry_seconds(bundle)
            record["stage"] = "children_created_readback_pending"
            record["readback_cooldown"] = {
                "reason": "recovery_write_requires_fresh_score_decay",
                "retry_after_seconds": retry_after,
                "write_replay_blocked": True,
                "deferred_at": _utc(),
            }
            record["recovery"]["readback_deferred_after_mutation"] = True
            raise ReadbackCooldownDeferred(retry_after)
        timing, started = self._timed_start()
        record["timings"]["recovery_consolidated_readback"] = timing
        readbacks = self._batch(bundle, transport, self._readback_ops(resolved_campaign_ids), "recovery_consolidated_readback")
        self._timed_finish(timing, started)
        record["readback_children"] = len(readbacks)
        record["readback_results"] = [{"name": r.name, "code": r.code, "body": r.body} for r in readbacks]
        record["recovery"]["finished_at"] = _utc()
        record["stage"] = "readback_complete_recovered"
        return resolved_campaign_ids

    def _run_lane(self, account: str, bundles: tuple[BundlePlan, ...], request_id: str, manifest_digest: str | None = None) -> dict[str, Any]:
        from .reviewed_ad_schedule import lane_context
        with lane_context(request_id, account, manifest_digest):
            return self._run_lane_inner(account, bundles, request_id, manifest_digest)

    def _run_lane_inner(self, account: str, bundles: tuple[BundlePlan, ...], request_id: str, manifest_digest: str | None = None) -> dict[str, Any]:
        account_config = (self.config.get("accounts") or {}).get(account) or {}
        if bundles:
            self.quota.seed_access_tier(
                (bundles[0].app_key, account),
                account_config.get("marketing_api_access_tier"),
                source="engine_account_config",
            )
        self.writer_leases.claim(account, request_id, status="IN_PROGRESS")
        transport = self.transport_factory(account)
        checkpoint_path = Path(self.config["state_root"]) / "checkpoints" / f"{_safe_name(request_id)}-{_safe_name(account)}.json"
        if checkpoint_path.exists():
            lane_result = json.loads(checkpoint_path.read_text())
            if str(lane_result.get("account_id")) != account:
                raise ExecutionFailed("lane checkpoint account mismatch")
        else:
            lane_result = {"account_id": account, "status": "IN_PROGRESS", "bundles": [], "campaign_ids": [], "checkpoint_path": str(checkpoint_path)}
        lane_result["status"] = "IN_PROGRESS"
        lane_result.pop("deferred", None)
        completed_indices = {int(row["index"]) for row in (lane_result.get("bundles") or []) if row.get("status") == "COMPLETE"}
        failed_by_index = {
            int(row["index"]): row
            for row in (lane_result.get("bundles") or [])
            if row.get("status") in {"FAILED", "READBACK_DEFERRED", "IN_PROGRESS", "RECOVERING"}
        }
        _atomic_json(checkpoint_path, lane_result)
        for bundle in bundles:
            if bundle.index in completed_indices:
                continue
            previous_failed = failed_by_index.get(bundle.index)
            if previous_failed is None:
                quota_stage = "write"
            elif self._readback_only_record(bundle, previous_failed):
                quota_stage = "readback"
            else:
                quota_stage = "recovery"
            bundle_request_id = f"{request_id}:{account}:{bundle.index}:{quota_stage}"
            points = self._recovery_points(bundle, previous_failed) if previous_failed is not None else self._points(bundle)
            from .shein_reviewed_background import extra_points
            points += extra_points(previous_failed)
            try:
                quota = self.quota.reserve((bundle.app_key, account), points, request_id=bundle_request_id)
            except QuotaBlocked as exc:
                lane_result["status"] = "DEFERRED_QUOTA"
                lane_result["deferred"] = {"next_bundle_index": bundle.index, **exc.detail}
                self.writer_leases.mark(account, request_id, "DEFERRED_QUOTA")
                _atomic_json(checkpoint_path, lane_result)
                return lane_result
            if previous_failed is not None:
                record = previous_failed
                record["status"] = "RECOVERING"
                record["quota_recovery"] = quota
                record.setdefault("timings", {})
            else:
                record = {
                    "index": bundle.index,
                    "status": "IN_PROGRESS",
                    "idempotency_keys": [campaign.idempotency_key for campaign in bundle.campaigns],
                    "projected_points": points,
                    "quota": quota,
                    "timings": {},
                    "intermediate_get_calls": 0,
                    "outer_readback_calls": 1,
                }
                lane_result.setdefault("bundles", []).append(record)
            if manifest_digest is not None:
                if record.get('sealed_manifest_digest', manifest_digest) != manifest_digest:
                    raise ExecutionFailed('bundle sealed manifest digest mismatch')
                record['sealed_manifest_digest'] = manifest_digest
            _atomic_json(checkpoint_path, lane_result)
            progress_token = progress.CURRENT.set((record, lambda: _atomic_json(checkpoint_path, lane_result)))
            try:
                from .creative_copy_policy import record_resolution
                record_resolution(bundle, record)
                _atomic_json(checkpoint_path, lane_result)
                from .shein_reviewed_background import resolve_bundle
                bundle = resolve_bundle(self, bundle, transport, record)
                mode = bundle.campaigns[0].mode
                if mode in {"clone_target_prestaged", "clone_cross_account_prestaged"}:
                    from .target_page_clone import run as run_target_clone
                    ids = run_target_clone(self, bundle, transport, record)
                elif previous_failed is not None:
                    if mode in {"clone_prestaged", "clone_page_switch"}:
                        ids = self._recover_prestaged_bundle(bundle, transport, record)
                    elif mode == "from_zero_prestaged":
                        ids = self._recover_from_zero_bundle(bundle, transport, record)
                    elif mode == "pure_clone" and not bundle.campaigns[0].ads:
                        ids = self._recover_pure_bundle(bundle, transport, record)
                    elif mode == "pure_clone":
                        ids = self._recover_prestaged_bundle(bundle, transport, record)
                    else:
                        raise ExecutionFailed("automatic recovery requires a supported execution mode")
                elif mode == "pure_clone" and not bundle.campaigns[0].ads:
                    ids = self._run_pure_bundle(bundle, transport, record)
                elif mode in {"clone_prestaged", "clone_page_switch", "pure_clone"}:
                    ids = self._run_prestaged_bundle(bundle, transport, record)
                else:
                    ids = self._run_from_zero_bundle(bundle, transport, record)
                record["campaign_ids"] = ids
                from .creative_copy_policy import verify_record
                verify_record(bundle, record)
                record["quota_completion"] = self.quota.complete((bundle.app_key, account), bundle_request_id)
                record["status"] = "COMPLETE"
                record.pop("error", None)
                record["stage"] = "readback_complete_recovered" if previous_failed is not None else "readback_complete"
                lane_result["campaign_ids"].extend(ids)
                lane_result["manual_reconciliation_required"] = False
                _atomic_json(checkpoint_path, lane_result)
            except ReadbackCooldownDeferred as exc:
                record["status"] = "READBACK_DEFERRED"
                lane_result["status"] = "DEFERRED_QUOTA"
                lane_result["manual_reconciliation_required"] = False
                lane_result["automatic_recovery_required"] = True
                lane_result["deferred"] = {
                    "next_bundle_index": bundle.index,
                    "reason": "development_access_score_decay",
                    "retry_after_seconds": exc.retry_after_seconds,
                    "readback_only": True,
                    "write_replay_blocked": True,
                }
                self.writer_leases.mark(account, request_id, "READBACK_DEFERRED")
                _atomic_json(checkpoint_path, lane_result)
                return lane_result
            except Exception as exc:
                record["status"] = "FAILED"
                error_row: dict[str, Any] = {"type": type(exc).__name__, "message": str(exc)[:500]}
                if isinstance(exc, BatchTransportError):
                    self._remember_existing_post_creatives(
                        record, (record.get("error") or {}).get("detail") or {},
                    )
                    self._remember_existing_post_creatives(record, exc.detail)
                    recommended_retry = self._recommended_transient_retry_seconds(bundle, quota, exc)
                    if recommended_retry is not None:
                        exc.detail["recommended_retry_after_seconds"] = recommended_retry
                    error_row["stage"] = exc.stage
                    error_row["detail"] = exc.detail
                record["error"] = error_row
                lane_result["status"] = "FAILED"
                lane_result["manual_reconciliation_required"] = False
                lane_result["automatic_recovery_required"] = True
                self.writer_leases.mark(account, request_id, "RECOVERY_PENDING")
                _atomic_json(checkpoint_path, lane_result)
                raise
            finally:
                progress.CURRENT.reset(progress_token)
        lane_result["status"] = "COMPLETE"
        self.writer_leases.release(account, request_id)
        _atomic_json(checkpoint_path, lane_result)
        return lane_result

    @serialized_engine
    def probe_native_creative_reference(self, manifest: Manifest, *, confirm_execute=False) -> dict[str, Any]:
        """Attach source references only inside the existing authorized PAUSED canary."""
        from .shein_native_reference import run
        return run(self, manifest, confirm_execute=confirm_execute)

    @serialized_engine
    def probe_native_inheritance(self, manifest: Manifest, *, confirm_execute=False) -> dict[str, Any]:
        """Explicit no-override control only inside the authorized PAUSED canary."""
        from .shein_native_inheritance import probe_unmodified
        return probe_unmodified(self, manifest, confirm_execute=confirm_execute)

    @serialized_engine
    def activate_verified(self, manifest: Manifest, creation_manifest: Manifest, qa_proof: dict[str, Any]) -> dict[str, Any]:
        """Status-only terminal phase, after complete PAUSED SHEIN batch QA."""
        from .activation import activate
        return activate(self, manifest, creation_manifest, qa_proof)

    @serialized_engine
    def execute(self, manifest: Manifest) -> dict[str, Any]:
        if self.read_only:raise EngineDisabled('read-only planner cannot execute')
        from .operation_binding import require_live_writer
        require_live_writer(manifest, self.config)
        from .eggbev_same_account_replacement import require_execution as require_same_execution
        self._same_account_execution_authority = require_same_execution(manifest,self.config)
        from .eggbev_cross_account import require_execution as require_cross_execution
        self._cross_account_execution_authority = require_cross_execution(manifest,self.config)
        from .operator_suspension import deny_replay
        for campaign in manifest.campaigns:
            deny_replay(self.config['state_root'], campaign.account_id, manifest.request_id)
        from .target_continuation import require_execution
        require_execution(manifest)
        from .shein_manual_takeover import deny_engine_replay
        from .shein_prewrite_amendment import require_manifest
        deny_engine_replay(self.config['state_root'], manifest.request_id)
        require_manifest(self.config['state_root'], manifest)
        validate_account_policy(manifest, self.config)
        if self.config.get("enabled") is not True or self.config.get("write_enabled") is not True:
            raise EngineDisabled("v3 execute is disabled; use dry_run until the canary gate is approved")
        if self.config.get("require_prevalidated_manifest") is True and not verify_prevalidation(manifest.raw):
            raise ExecutionFailed("manifest prevalidation is missing or digest does not match")
        if manifest.operation == "SHEIN-US-DIRECT" and (self.config.get("shein_media_qa") or {}).get("enabled") is True and any(c.status != "PAUSED" for c in manifest.campaigns):
            raise ExecutionFailed("SHEIN creation must remain PAUSED until verified media QA activation")
        plan = self.planner.build(manifest)
        from .credential_routing import plan_routes
        plan = plan_routes(plan,manifest,self.config)
        audit_path = self.audit_root / f"{_safe_name(manifest.request_id)}.json"
        if audit_path.exists():
            previous = json.loads(audit_path.read_text())
            if previous.get("manifest_digest") != manifest.digest:
                raise ExecutionFailed("request_id already exists with a different manifest")
            if previous.get("status") in {"COMPLETE_PAUSED", "COMPLETE_FUTURE_ACTIVE"}:
                result = dict(previous["result"])
                result["idempotent_replay"] = True
                return result
            if previous.get("status") == "FAILED":
                checkpoint_dir = Path(self.config["state_root"]) / "checkpoints"
                checkpoints = list(checkpoint_dir.glob(f"{_safe_name(manifest.request_id)}-*.json")) if checkpoint_dir.exists() else []
                if not checkpoints:
                    raise ExecutionFailed("failed request has no checkpoint for recovery")
        audit: dict[str, Any] = {
            "engine_version": 3,
            "engine_release_version": ENGINE_RELEASE_VERSION,
            "request_id": manifest.request_id,
            "manifest_digest": manifest.digest,
            "operation": manifest.operation,
            "started_at": _utc(),
            "status": "IN_PROGRESS",
            "plan": plan.summary(),
            "lanes": {},
        }
        route=(self._same_account_execution_authority or {}).get('route_receipt')
        if route:audit['runtime_app_route_migration']=route
        _atomic_json(audit_path, audit)
        lane_results: dict[str, Any] = {}
        try:
            workers = max(1, min(len(plan.lanes), int(self.config.get("max_account_workers", 8))))
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="ares-v3-lane") as pool:
                from .shein_reviewed_background import submit_lane
                futures = {submit_lane(pool, self._run_lane, account, bundles, manifest.request_id, manifest.digest): account for account, bundles in plan.lanes.items()}
                for future in as_completed(futures):
                    account = futures[future]
                    lane_results[account] = future.result()
            campaign_ids = [campaign_id for account in sorted(lane_results) for campaign_id in lane_results[account]["campaign_ids"]]
            deferred_accounts = sorted(account for account, value in lane_results.items() if value.get("status") == "DEFERRED_QUOTA")
            if deferred_accounts:
                status = "PARTIAL_DEFERRED_QUOTA"
            else:
                status = "COMPLETE_PAUSED" if all(campaign.status == "PAUSED" for campaign in manifest.campaigns) else "COMPLETE_FUTURE_ACTIVE"
            metrics = {
                "lane_count": len(lane_results),
                "campaign_count": len(campaign_ids),
                "global_wave_count": plan.global_wave_count,
                "intermediate_get_calls": 0,
                "outer_readback_calls": sum(sum(row.get("status") == "COMPLETE" for row in result["bundles"]) for result in lane_results.values()),
            }
            retry_after = max((int((lane_results[account].get("deferred") or {}).get("retry_after_seconds") or 0) for account in deferred_accounts), default=0)
            result = {
                "status": status,
                "request_id": manifest.request_id,
                "campaign_ids": campaign_ids,
                "metrics": metrics,
                "audit_path": str(audit_path),
                "idempotent_replay": False,
                "deferred_accounts": deferred_accounts,
                "retry_after_seconds": retry_after,
            }
            audit.update({"status": status, "finished_at": _utc(), "lanes": lane_results, "result": result})
            _atomic_json(audit_path, audit)
            return result
        except Exception as exc:
            checkpoint_dir = Path(self.config["state_root"]) / "checkpoints"
            checkpoint_paths = sorted(str(path) for path in checkpoint_dir.glob(f"{_safe_name(manifest.request_id)}-*.json")) if checkpoint_dir.exists() else []
            audit.update({
                "status": "FAILED",
                "finished_at": _utc(),
                "lanes": lane_results,
                "error": {"type": type(exc).__name__, "message": str(exc)[:500]},
                "manual_reconciliation_required": False,
                "automatic_recovery_required": True,
                "blind_replay_blocked": True,
                "lane_checkpoints": checkpoint_paths,
            })
            _atomic_json(audit_path, audit)
            raise
