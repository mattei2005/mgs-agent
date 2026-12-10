#!/usr/bin/env bash
set -euo pipefail

BASE="${BASE:-/root/mgs-agent}"
HERMES_BIN="${HERMES_BIN:-/root/.local/bin/hermes}"
resolve_active_hermes_repo() {
  python3 "${MGS_RUNTIME_RESOLVER:-/root/mgs-agent/scripts/mgs-hermes-runtime-resolve.py}" --launcher "$HERMES_BIN" --field repo
}
REPO="${REPO:-$(resolve_active_hermes_repo)}"
PATCH_DIR="$BASE/patches/hermes"
WRITE_APPROVAL_IMPL="$REPO/tools/write_approval.py"
if grep -q 'def stage_failure_write' "$REPO/approval/write_approval.py" 2>/dev/null; then
  WRITE_APPROVAL_IMPL="$REPO/approval/write_approval.py"
fi
HONCHO_PROVIDER_ROOT="${HONCHO_PROVIDER_ROOT:-$REPO/plugins/memory/honcho}"
if [[ ! -f "$HONCHO_PROVIDER_ROOT/__init__.py" ]]; then
  HONCHO_PROVIDER_ROOT="${HERMES_HOME:-/root/.hermes/profiles/zeus}/plugins/honcho"
fi
LOG="${LOG:-$BASE/logs/ensure-hermes-mgs-patches.log}"
mkdir -p "$(dirname "$LOG")"

# Upstream moved these suites during the v0.21.3 decomposition. Resolve both
# layouts so the guard still validates the active rollback runtime as well as
# the new candidate.
BACKGROUND_REVIEW_TOOLSET_TEST="$REPO/tests/agent/test_background_review_toolset_restriction.py"
grep -q "test_skill_only_review_excludes_memory_tool" "$BACKGROUND_REVIEW_TOOLSET_TEST" 2>/dev/null \
  || BACKGROUND_REVIEW_TOOLSET_TEST="$REPO/tests/run_agent/test_background_review_toolset_restriction.py"
BACKGROUND_REVIEW_SUMMARY_TEST="$REPO/tests/agent/test_background_review_summary.py"
grep -q "test_surfaces_capacity_dead_letter_without_rejected_content_even_when_off" "$BACKGROUND_REVIEW_SUMMARY_TEST" 2>/dev/null \
  || BACKGROUND_REVIEW_SUMMARY_TEST="$REPO/tests/run_agent/test_background_review_summary.py"
HONCHO_STARTUP_TEST="$REPO/tests/plugins/test_honcho_startup_fail_open.py"
grep -q "test_honcho_provider_shutdown_stops_manager_async_writer" "$HONCHO_STARTUP_TEST" 2>/dev/null \
  || HONCHO_STARTUP_TEST="$REPO/tests/test_honcho_startup_fail_open.py"

log() { printf '[%s] %s\n' "$(date -Iseconds)" "$*" | tee -a "$LOG"; }

fail() {
  log "FAIL: $*"
  exit 1
}

apply_patch_if_needed() {
  local name="$1"
  local patch="$PATCH_DIR/$name"
  [[ -s "$patch" ]] || fail "missing patch artifact: $patch"

  if git -C "$REPO" apply --reverse --check "$patch" >/dev/null 2>&1; then
    log "patch already applied: $name"
    return 0
  fi

  if git -C "$REPO" apply --check "$patch" >/dev/null 2>&1; then
    [[ "${MGS_PATCH_GUARD_READ_ONLY:-0}" != "1" ]] || fail "read-only guard: patch needs application: $name"
    log "applying patch: $name"
    git -C "$REPO" apply "$patch"
    return 0
  fi

  # Some MGS patch bundles are supersets/composites after manual ports. In that
  # state `git apply --reverse --check` can fail because context drifted, even
  # though the required production invariants are already present. Treat those
  # known invariant-positive states as applied so the watchdog remains useful
  # instead of false-failing forever.
  case "$name" in
    checkpoint-store-serialization-*.patch)
      if grep -q "def _checkpoint_store_lock" "$REPO/tools/checkpoint_manager.py" \
        && grep -q "return self._take_locked(working_dir, reason)" "$REPO/tools/checkpoint_manager.py" \
        && grep -q "test_concurrent_managers_serialize_same_project_store" "$REPO/tests/tools/test_checkpoint_manager.py"; then
        log "checkpoint serialization invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    honcho-background-file-memory-freeze-*.patch)
      if { { grep -q "allow_memory_tool: bool = True" "$REPO/agent/background_review.py" \
            && grep -q "allow_memory_tool=review_memory" "$REPO/agent/background_review.py"; } \
          || grep -q 'review_toolsets = \["memory", "skills"\] if memory_on and review_memory else \["skills"\]' \
            "$REPO/agent/background_review.py"; } \
        && grep -q "test_skill_only_review_excludes_memory_tool" "$BACKGROUND_REVIEW_TOOLSET_TEST"; then
        log "Honcho background file-memory freeze invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    memory-dead-letter-structural-trace-*.patch)
      if grep -q "def emit_structural_write_receipt" "$REPO/tools/write_trace.py" \
        && grep -q 'result\["trace_receipt"\]' "$REPO/tools/skill_manager_tool.py" \
        && grep -q "capacity overflow preserved" "$REPO/agent/background_review.py"; then
        log "Memory/skill structural receipt invariants already present despite architecture drift: $name"
        return 0
      fi
      ;;
    memory-dead-letter-state-fingerprint-*.patch)
      if { grep -q "def _state_fingerprint" "$REPO/tools/memory_tool.py" \
          || grep -q "def _state_fingerprint" "$REPO/tools/memory_tool_store.py"; } \
        && grep -q '"state_fingerprint": context.get("state_fingerprint")' "$WRITE_APPROVAL_IMPL" \
        && grep -q "test_same_payload_against_different_state_gets_new_pending_id" \
          "$REPO/tests/tools/test_memory_capacity_dead_letter.py"; then
        log "Memory dead-letter fingerprint invariants already present despite architecture drift: $name"
        return 0
      fi
      ;;
    honcho-provider-shutdown-drain-*.patch)
      if { grep -q "self._init_thread.join(timeout=30.0)" "$HONCHO_PROVIDER_ROOT/__init__.py" \
          || grep -q "self._init_thread.join(timeout=max(0.0, deadline - time.monotonic()))" \
            "$HONCHO_PROVIDER_ROOT/__init__.py"; } \
        && grep -q "_context_prefetch_threads_lock" "$HONCHO_PROVIDER_ROOT/session.py" \
        && { grep -q "worker.join(timeout=30)" "$HONCHO_PROVIDER_ROOT/session.py" \
          || grep -q "worker.join(timeout=max(0.0, deadline - time.monotonic()))" \
            "$HONCHO_PROVIDER_ROOT/session.py"; }; then
        log "Honcho shutdown drain invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-runtime-customizations-*.patch|discord-deterministic-thread-rename-auto-add-users.patch)
      if grep -q "def _auto_thread_name_from_message" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "DISCORD_THREAD_AUTO_ADD_USERS" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "Auto-thread member sync" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "_append_thread_author_suffix" "$REPO/plugins/platforms/discord/adapter.py" \
        && { grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run.py" \
          || grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run_topics.py"; } \
        && grep -q "AUTO_ATTACH_LOCAL_FILES_ENV" "$REPO/gateway/platforms/base.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    planned-restart-auto-resume-active-sessions.patch)
      if grep -q "service-manager restarts while a chat task is active" "$REPO/gateway/run.py" \
        || grep -q "service-manager restarts while a chat task is active" "$REPO/gateway/run_shutdown.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    restart-recovery-checkpoint-idempotent.patch)
      if { grep -q "Internal restart recovery checkpoint" "$REPO/gateway/run.py" \
          && grep -q "Do not re-run" "$REPO/gateway/run.py"; } \
        || grep -q "Internal continuation event" "$REPO/gateway/run.py"; then
        log "patch invariants already present or superseded: $name"
        return 0
      fi
      ;;
    restart-recovery-natural-continuation-*.patch)
      if grep -Fq '_internal_auto_resume = bool(getattr(event, "internal", False))' "$REPO/gateway/run.py"; then
        /usr/bin/python3 - "$REPO/gateway/run.py" "${MGS_PATCH_GUARD_READ_ONLY:-0}" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
broken = '_internal_auto_resume = bool(getattr(event, "internal", False))'
fixed = '''_internal_auto_resume = bool(
                    isinstance(message, str)
                    and message.startswith("[Internal continuation event:")
                )'''
if text.count(broken) != 1:
    raise SystemExit(f"unexpected broken auto-resume marker count: {text.count(broken)}")
path.write_text(text.replace(broken, fixed, 1))
PY
        log "repaired undefined event reference in nested restart-resume worker: $name"
      fi
      if grep -q "Internal continuation event" "$REPO/gateway/run.py" \
        && grep -q 'message.startswith("\[Internal continuation event:")' "$REPO/gateway/run.py" \
        && grep -Eq "finish every outstanding|chronological order" "$REPO/gateway/run.py" \
        && grep -q "chronological order" "$REPO/gateway/run.py" \
        && ! grep -Fq '_internal_auto_resume = bool(getattr(event, "internal", False))' "$REPO/gateway/run.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-post-response-thread-title-rename.patch)
      if { grep -q "_schedule_discord_thread_title_rename" "$REPO/gateway/run.py" \
          && grep -Eq "Discord thread renamed from auto-generated title|Discord GPT-style thread title applied" "$REPO/gateway/run.py"; } \
        || { grep -q "_schedule_discord_semantic_thread_rename" "$REPO/gateway/run_topics.py" \
          && grep -q "discord auto-thread rename" "$REPO/gateway/run_topics.py"; }; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-new-thread-ai-title-once.patch)
      if grep -q "_remember_auto_thread_initial_title" "$REPO/plugins/platforms/discord/adapter.py" \
        && { { grep -q "_discord_thread_safe_to_autorename" "$REPO/gateway/run.py" \
            && grep -q "_discord_title_message_from_gateway_text" "$REPO/gateway/run.py"; } \
          || { grep -q "_schedule_discord_semantic_thread_rename" "$REPO/gateway/run_topics.py" \
            && grep -q "only_if_current_name" "$REPO/gateway/run_topics.py"; }; }; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-thread-title-deduplicate-safe-autorename.patch)
      if grep -q "def _sanitize_discord_thread_title" "$REPO/gateway/run_topics.py" \
        && grep -q "only_if_current_name" "$REPO/gateway/run_topics.py" \
        && grep -q "test_native_thread_rename_passes_only_the_initial_name_guard" \
          "$REPO/tests/gateway/test_session_title_rename_lane.py"; then
        log "Discord thread-title dedup/safe-rename invariants already present in modular runtime: $name"
        return 0
      fi
      ;;
    discord-bot-gateway-lifecycle-loop-guard.patch)
      if { grep -q "Shutdown notification suppressed for bot-originated Discord session" "$REPO/gateway/run.py" \
          || grep -q "Shutdown notification suppressed for bot-originated Discord session" "$REPO/gateway/run_shutdown.py"; } \
        && grep -q "Ignoring gateway lifecycle notice from bot" "$REPO/plugins/platforms/discord/adapter.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-report-infra-no-auto-thread.patch)
      if grep -q "Auto-thread skipped for REPORT-INFRA control-plane message" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "is_report_infra_message" "$REPO/plugins/platforms/discord/adapter.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-thread-title-author-suffix.patch)
      if grep -q "_append_thread_author_suffix" "$REPO/plugins/platforms/discord/adapter.py" \
        && { grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run.py" \
          || grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run_topics.py"; }; then
        log "Discord thread author-suffix invariants already present despite architecture drift: $name"
        return 0
      fi
      ;;
    discord-suppress-link-previews.patch)
      if grep -q "DISCORD_SUPPRESS_LINK_PREVIEWS" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "def _plain_message_send_kwargs" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "test_edit_preserves_suppressed_link_preview_flag" "$REPO/tests/gateway/test_discord_send.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-auto-continue-long-responses-*.patch)
      if grep -q "auto_continue_long_responses" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "def _pace_long_response_batch" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "test_send_auto_continues_past_cap_without_dropping_tail" "$REPO/tests/gateway/test_discord_split_cap.py"; then
        log "Discord long-response continuation invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    hidden-truncated-tool-recovery-*.patch)
      if { grep -q "_hidden_truncated_tool_retries" "$REPO/agent/conversation_loop.py" \
          || grep -q "_hidden_truncated_tool_retries" "$REPO/agent/turn_tool_validation.py"; } \
        && ! grep -Rqs "Response truncated due to output length limit" \
          "$REPO/agent/conversation_loop.py" "$REPO/agent/turn_tool_validation.py" "$REPO/agent/turn_truncation.py" \
        && grep -q "test_hidden_truncated_tool_call_retries_then_rebuilds_without_execution" \
          "$REPO/tests/agent/test_hidden_truncated_tool_recovery.py"; then
        log "Hidden tool-call truncation recovery invariants already present despite architecture drift: $name"
        return 0
      fi
      ;;
    discord-thread-auto-add-by-channel-*.patch)
      if grep -q "def _discord_thread_auto_add_user_ids" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "DISCORD_THREAD_AUTO_ADD_USERS_BY_CHANNEL" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "test_auto_add_is_scoped_to_parent_channel" "$REPO/tests/gateway/test_discord_thread_auto_add_by_channel.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-auto-reasoning-routing.patch)
      if { grep -q "def _resolve_turn_reasoning_config" "$REPO/gateway/run.py" \
          || grep -q "def _resolve_turn_reasoning_config" "$REPO/gateway/run_config_loaders.py"; } \
        && grep -q "def route_reasoning_config" "$REPO/gateway/reasoning_router.py" \
        && { grep -q "Auto: ON (medium/high/xhigh; global = fallback)" "$REPO/gateway/slash_commands.py" \
          || grep -q "Auto: ON (medium/high/xhigh; global = fallback)" "$REPO/gateway/slash_commands_model.py"; }; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-universal-media-*.patch)
      if { grep -q "async def _prepare_busy_steer_payload" "$REPO/gateway/run.py" \
          || grep -q "async def _prepare_busy_steer_payload" "$REPO/gateway/run_busy.py"; } \
        && { grep -q "for_mid_turn_steer" "$REPO/gateway/run.py" \
          || grep -q "for_mid_turn_steer" "$REPO/gateway/run_inbound.py"; } \
        && { grep -q "Image attached at:" "$REPO/gateway/run.py" \
          || grep -q "Image attached at:" "$REPO/gateway/run_inbound.py"; }; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-startup-merge-*.patch)
      if { grep -q "def _merge_startup_steer_into_message" "$REPO/gateway/run.py" \
          || grep -q "def _merge_startup_steer_into_message" "$REPO/gateway/run_busy.py"; } \
        && { grep -Eq "def _stash_startup_steer|def _reserve_startup_steer" "$REPO/gateway/run.py" \
          || grep -q "def _reserve_startup_steer" "$REPO/gateway/run_busy.py"; } \
        && grep -q "test_steer_mode_buffers_current_turn_when_agent_pending" "$REPO/tests/gateway/test_busy_session_ack.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-startup-race-hardening-*.patch)
      if { grep -q "def _promote_agent_and_consume_startup_steers" "$REPO/gateway/run.py" \
          || grep -q "def _promote_agent_and_consume_startup_steers" "$REPO/gateway/run_busy.py"; } \
        && { grep -q "async def _try_busy_steer_event" "$REPO/gateway/run.py" \
          || grep -q "async def _try_busy_steer_event" "$REPO/gateway/run_busy.py"; } \
        && grep -q "test_startup_barrier_waits_and_preserves_arrival_order" "$REPO/tests/gateway/test_busy_session_ack.py" \
        && grep -q "test_async_prepare_does_not_steer_into_replaced_agent" "$REPO/tests/gateway/test_busy_session_ack.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-reentrant-followup-*.patch)
      if { grep -q "direct_unclaimed_run = current_agent is None" "$REPO/gateway/run.py" \
          || grep -q "direct_unclaimed_run = current_agent is None" "$REPO/gateway/run_busy.py"; } \
        && { grep -q "Skipping stale startup agent promotion" "$REPO/gateway/run.py" \
          || grep -q "Skipping stale startup agent promotion" "$REPO/gateway/run_busy.py"; } \
        && grep -q "test_reentrant_followup_promotion_reuses_current_agent" "$REPO/tests/gateway/test_busy_session_ack.py" \
        && grep -q "test_reentrant_followup_does_not_mask_replaced_agent" "$REPO/tests/gateway/test_busy_session_ack.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-reentrant-rebuild-*.patch)
      if { grep -Eq 'allow_same_generation_replacement=(ctx\.)?_interrupt_depth > 0' "$REPO/gateway/run.py" \
          || grep -Eq 'allow_same_generation_replacement=(ctx\.)?_interrupt_depth > 0' "$REPO/gateway/run_turn_runner.py"; } \
        && grep -q "test_reentrant_followup_transfers_same_generation_rebuilt_agent" "$REPO/tests/gateway/test_busy_session_ack.py" \
        && grep -q "test_recursive_run_enables_same_generation_replacement" "$REPO/tests/gateway/test_busy_session_ack.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-pending-turn-fifo-*.patch)
      if { grep -q "def _merge_leftover_steer_into_pending_turn" "$REPO/gateway/run.py" \
          || grep -q "def _merge_leftover_steer_into_pending_turn" "$REPO/gateway/run_busy.py"; } \
        && { grep -q "Merging leftover /steer into earlier queued turn" "$REPO/gateway/run.py" \
          || grep -q "Merging leftover /steer into earlier queued turn" "$REPO/gateway/run_busy.py"; } \
        && grep -q "test_run_agent_merges_leftover_steer_into_earlier_queued_turn" "$REPO/tests/gateway/test_run_progress_topics.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    mgs-busy-steer-ack-ptbr-*.patch)
      if { grep -q "Mensagem adicionada à execução atual" "$REPO/gateway/run.py" \
          || grep -q "Mensagem adicionada à execução atual" "$REPO/gateway/run_busy.py"; } \
        && grep -q "Vou considerá-la no próximo passo" "$REPO/tests/gateway/test_busy_session_ack.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    memory-dead-letter-structural-trace-*.patch)
      if grep -q '"error_code": "capacity_overflow"' "$REPO/tools/memory_tool.py" \
        && grep -q "def stage_failure_write" "$WRITE_APPROVAL_IMPL" \
        && grep -q "def emit_structural_write_receipt" "$REPO/tools/write_trace.py" \
        && grep -q 'result\["trace_receipt"\]' "$REPO/tools/skill_manager_tool.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    memory-dead-letter-state-fingerprint-*.patch)
      if grep -q "def _state_fingerprint" "$REPO/tools/memory_tool.py" \
        && grep -q '"state_fingerprint": context.get("state_fingerprint")' "$WRITE_APPROVAL_IMPL" \
        && grep -q "def _valid_pending_id" "$WRITE_APPROVAL_IMPL" \
        && grep -q "capacity overflow preserved" "$REPO/agent/background_review.py" \
        && grep -q "test_same_payload_against_different_state_gets_new_pending_id" "$REPO/tests/tools/test_memory_capacity_dead_letter.py" \
        && grep -q "test_surfaces_capacity_dead_letter_without_rejected_content_even_when_off" "$BACKGROUND_REVIEW_SUMMARY_TEST"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    honcho-provider-shutdown-drain-*.patch)
      if {
        grep -q 'shutdown = getattr(manager, "shutdown", None)' "$HONCHO_PROVIDER_ROOT/__init__.py" \
          && grep -q 'manager.stop_async_writer()' "$HONCHO_PROVIDER_ROOT/__init__.py" \
          && grep -q "_context_prefetch_threads" "$HONCHO_PROVIDER_ROOT/session.py" \
          && grep -q 'spawn_context_thread(_run, name="honcho-context-prefetch")' "$HONCHO_PROVIDER_ROOT/session.py" \
          && grep -q "test_honcho_provider_shutdown_stops_manager_async_writer" "$HONCHO_STARTUP_TEST" \
          && grep -q "test_honcho_manager_shutdown_joins_context_prefetch_thread" "$HONCHO_STARTUP_TEST";
      } || {
        grep -q "Stop the manager lifecycle" "$HONCHO_PROVIDER_ROOT/__init__.py" \
          && grep -q "_context_prefetch_threads" "$HONCHO_PROVIDER_ROOT/session.py";
      }; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    skill-view-compact-linked-files.patch)
      if grep -q "def _linked_files_for_view" "$REPO/tools/skills_tool.py" \
        && grep -q '"linked_files_summary"' "$REPO/tools/skills_tool.py" \
        && grep -q "test_view_compacts_large_linked_file_inventory" "$REPO/tests/tools/test_skills_tool.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
    discord-thread-title-author-suffix.patch)
      if grep -q "_append_thread_author_suffix" "$REPO/plugins/platforms/discord/adapter.py" \
        && grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run.py"; then
        log "patch invariants already present despite context drift: $name"
        return 0
      fi
      ;;
  esac

  fail "patch does not apply cleanly and is not already applied: $name"
}

git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1 || fail "Hermes repo not found: $REPO"
[[ -d "$PATCH_DIR" ]] || fail "patch dir not found: $PATCH_DIR"

log "START ensure Hermes MGS patches"
log "repo=$(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo unknown)"

# Owner-confirmed main cutoff 7cc3fb8c: complete 101-path MGS port with
# byte-identical clean-target reproduction, reverse-check and broad baseline.
# Retained older runtimes remain read-only guardable through prior artifacts.
PRIMARY_PATCH="mgs-runtime-customizations-2026-12-02-main-b2ae3c05b1-final.patch"
LEGACY_CURRENT_PRIMARY="mgs-runtime-customizations-2026-11-03-main-29a61cb7.patch"
# shellcheck source=mgs-hermes-watchdog-test-overlay.sh
source "$(dirname "${BASH_SOURCE[0]}")/mgs-hermes-watchdog-test-overlay.sh"
PRIMARY_PATCH_READY=0
primary_patch_present() {
  local candidate_patch="${1:-$PRIMARY_PATCH}"
  git -C "$REPO" apply --reverse --check "$PATCH_DIR/$candidate_patch" >/dev/null 2>&1 && return 0
  mgs_watchdog_overlay_present "$REPO" "$PATCH_DIR" "$candidate_patch" && return 0
  # The performance supplement repairs a missing logging import in the
  # checkpoint test, changing the primary patch's import-context hunk. Require
  # the ENTIRE supplement plus every primary runtime hunk before accepting this
  # one precisely attributed test-file overlap. No general drift bypass.
  git -C "$REPO" apply --reverse --check "$PATCH_DIR/mgs-browser-budget-hygiene-2026-10-02.patch" >/dev/null 2>&1 \
    && git -C "$REPO" apply --reverse --check --exclude=tests/tools/test_checkpoint_manager.py "$PATCH_DIR/$candidate_patch" >/dev/null 2>&1
}
feature_base_present() {
  primary_patch_present || primary_patch_present "$LEGACY_CURRENT_PRIMARY" || primary_patch_present "mgs-runtime-customizations-2026-10-21-main-4d043038.patch"
}
if primary_patch_present; then
  log "primary patch already applied: $PRIMARY_PATCH"
  PRIMARY_PATCH_READY=1
elif git -C "$REPO" apply --check "$PATCH_DIR/$PRIMARY_PATCH" >/dev/null 2>&1; then
  [[ "${MGS_PATCH_GUARD_READ_ONLY:-0}" != "1" ]] || fail "read-only guard: primary patch needs application"
  log "applying primary patch: $PRIMARY_PATCH"
  git -C "$REPO" apply "$PATCH_DIR/$PRIMARY_PATCH"
  PRIMARY_PATCH_READY=1
else
  log "primary patch not applicable to this runtime; checking prior consolidated artifacts"
fi

# Every retained rollback runtime must remain guardable without trying to apply
# an unrelated historical patch. Newest retained surface wins.
PRIOR_PRIMARY_PATCHES=(
  "$LEGACY_CURRENT_PRIMARY"
  "mgs-runtime-customizations-2026-10-21-main-4d043038.patch"
  "mgs-runtime-customizations-2026-10-12-main-7cc3fb8c.patch"
  "mgs-runtime-customizations-2026-10-02-main-a510d6c6.patch"
  "mgs-runtime-customizations-2026-09-28-main-ad2d4822.patch"
  "mgs-runtime-customizations-2026-09-24-main-ee5ee84a.patch"
  "mgs-runtime-customizations-2026-09-19-main-005c746d.patch"
  "mgs-runtime-customizations-2026-09-19-main-b23f31c2.patch"
  "mgs-runtime-customizations-2026-09-19-main-469296c7.patch"
  "mgs-runtime-customizations-2026-09-14-main-14efb460.patch"
  "mgs-runtime-customizations-2026-09-14-v0213-345cd2b0.patch"
  "mgs-runtime-customizations-2026-09-10-main-67764dc0.patch"
)
if [[ "$PRIMARY_PATCH_READY" != "1" ]]; then
  for PRIOR_PRIMARY_PATCH in "${PRIOR_PRIMARY_PATCHES[@]}"; do
    if primary_patch_present "$PRIOR_PRIMARY_PATCH"; then
      log "prior primary patch already applied: $PRIOR_PRIMARY_PATCH"
      PRIMARY_PATCH_READY=1
      break
    elif git -C "$REPO" apply --check "$PATCH_DIR/$PRIOR_PRIMARY_PATCH" >/dev/null 2>&1; then
      [[ "${MGS_PATCH_GUARD_READ_ONLY:-0}" != "1" ]] || fail "read-only guard: retained primary needs application"
      log "applying prior primary patch: $PRIOR_PRIMARY_PATCH"
      git -C "$REPO" apply "$PATCH_DIR/$PRIOR_PRIMARY_PATCH"
      PRIMARY_PATCH_READY=1
      break
    fi
  done
fi

if [[ "$PRIMARY_PATCH_READY" != "1" ]]; then
  # v0.21.1 stable port (2026-09-10): 60-path reviewed MGS surface plus the
  # post-release upstream fix that preserves independent same-account OAuth
  # grants. Older runtimes fall through to invariant checks below.
  apply_patch_if_needed "mgs-runtime-customizations-2026-09-10-v0211-2237be35.patch"

  # v0.21.0 stable port (2026-09-01), preserving the complete reviewed 46-path MGS surface,
  # including checkpoint-store serialization, Honcho background memory freeze,
  # and configured-agent-bot Discord auto-add behavior. Apply the newest reviewed
  # surface first; legacy composite/per-feature patches below remain invariant
  # checks and backward-compatible fallback.
  apply_patch_if_needed "mgs-runtime-customizations-2026-09-01-v0210-29112bef.patch"
apply_patch_if_needed "hidden-truncated-tool-recovery-2026-09-10.patch"
apply_patch_if_needed "checkpoint-store-serialization-2026-08-20.patch"
apply_patch_if_needed "honcho-background-file-memory-freeze-2026-08-21.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-08-11-main-c0106e50.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-08-11-v0200.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-08-02-v0191.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-07-26.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-07-21.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-07-19.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-07-13.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-07-07.patch"
apply_patch_if_needed "memory-dead-letter-structural-trace-2026-07-13.patch"
apply_patch_if_needed "memory-dead-letter-state-fingerprint-2026-07-13.patch"
apply_patch_if_needed "honcho-provider-shutdown-drain-2026-07-17.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-07-05.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-06-30.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-06-26.patch"
apply_patch_if_needed "mgs-runtime-customizations-2026-06-20.patch"

apply_patch_if_needed "discord-deterministic-thread-rename-auto-add-users.patch"
apply_patch_if_needed "discord-thread-auto-add-by-channel-2026-07-13.patch"
apply_patch_if_needed "planned-restart-auto-resume-active-sessions.patch"
apply_patch_if_needed "restart-recovery-checkpoint-idempotent.patch"
apply_patch_if_needed "restart-recovery-natural-continuation-2026-07-11.patch"
apply_patch_if_needed "discord-post-response-thread-title-rename.patch"
apply_patch_if_needed "discord-new-thread-ai-title-once.patch"
apply_patch_if_needed "discord-thread-title-deduplicate-safe-autorename.patch"
apply_patch_if_needed "discord-bot-gateway-lifecycle-loop-guard.patch"
apply_patch_if_needed "discord-report-infra-no-auto-thread.patch"
apply_patch_if_needed "discord-thread-title-author-suffix.patch"
if [[ -f "$REPO/gateway/run_topics.py" ]]; then
  apply_patch_if_needed "discord-thread-initial-name-suffix-exact.patch"
  apply_patch_if_needed "discord-thread-initial-name-suffix-tests.patch"
  grep -q 'auto_thread_initial_name=self._auto_thread_initial_name_for_source(auto_threaded_channel)' "$REPO/plugins/platforms/discord/adapter.py" \
    || fail "Discord provisional name must use the exact creation-time record including suffix"
fi
apply_patch_if_needed "discord-suppress-link-previews.patch"
apply_patch_if_needed "discord-auto-continue-long-responses-2026-09-05.patch"
apply_patch_if_needed "mgs-auto-reasoning-routing.patch"
apply_patch_if_needed "mgs-busy-steer-universal-media-2026-07-10.patch"
apply_patch_if_needed "mgs-busy-steer-startup-merge-2026-07-11.patch"
apply_patch_if_needed "mgs-busy-steer-startup-race-hardening-2026-07-11.patch"
apply_patch_if_needed "mgs-busy-steer-reentrant-followup-2026-07-12.patch"
apply_patch_if_needed "mgs-busy-steer-reentrant-rebuild-2026-07-12.patch"
apply_patch_if_needed "mgs-busy-steer-pending-turn-fifo-2026-07-30.patch"
apply_patch_if_needed "mgs-busy-steer-ack-ptbr-2026-07-11.patch"
apply_patch_if_needed "skill-view-compact-linked-files.patch"
fi

# Post-delivery cleanup must precede a queued turn's generation handoff.
# Apply only on the current consolidated base, preserving rollback runtimes.
PROGRESS_CLEANUP_TESTS=()
if feature_base_present; then
  python3 - "$PATCH_DIR/current-runtime-manifest.json" "$MGS_WATCHDOG_OVERLAY_PATCH" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
name = "discord-progress-cleanup-before-drain-2026-10-29.patch"
assert name in m["absorbed_supplements"] and name not in m["supplemental_patches"]
assert sys.argv[2] in m["supplemental_patches"]
PY
  if primary_patch_present "$MGS_WATCHDOG_OVERLAY_PRIMARY"; then
    mgs_watchdog_overlay_ensure "$REPO" "$PATCH_DIR" "${MGS_PATCH_GUARD_READ_ONLY:-0}" \
      || fail "offline progress-cleanup fixture missing or not at the exact reviewed postimage"
    log "offline progress-cleanup fixture verified: $MGS_WATCHDOG_OVERLAY_PATCH"
  fi
  PROGRESS_CLEANUP_TESTS=("$REPO/tests/gateway/test_progress_cleanup_drain_race_mgs.py")
fi

# Codex refresh integrity: current consolidated runtime only. Keep retained
# rollback trees untouched; absence/drift on the active base fails closed.
CODEX_INTEGRITY_TESTS=()
if feature_base_present; then
  # The validated new composite owns these changes. Replaying the old
  # supplement is unsafe after upstream/test-harness relocation; require
  # exact guard/manifest ownership, then the behavioral integrity tests.
  python3 - "$PATCH_DIR/current-runtime-manifest.json" "$PRIMARY_PATCH" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
assert m["primary_patch"] == sys.argv[2], "manifest/guard primary mismatch"
name = "codex-refresh-integrity-2026-10-16.patch"
assert name in m["absorbed_supplements"] and name not in m["supplemental_patches"], "Codex refresh integrity ownership missing"
PY
  CODEX_INTEGRITY_TESTS=("$REPO/tests/agent/test_mgs_codex_refresh_integrity.py")
fi

# Performance supplement belongs to the current consolidated base; retained
# rollback runtimes remain guardable without forcing a new feature onto them.
mcp_test_path() {
  local name="$1"
  if [[ -f "$REPO/tests/tools/mcp/$name" ]]; then
    printf '%s\n' "$REPO/tests/tools/mcp/$name"
  else
    printf '%s\n' "$REPO/tests/tools/$name"
  fi
}
MCP_COMPAT_TESTS=()
if feature_base_present || primary_patch_present "mgs-runtime-customizations-2026-09-28-main-ad2d4822.patch"; then
  # The current manifest consolidates both features; supplements only repair the retained base.
  if ! feature_base_present; then
    apply_patch_if_needed "mgs-browser-budget-hygiene-2026-10-02.patch"
    apply_patch_if_needed "mgs-mcp-sdk-readonly-2026-10-02.patch"
  fi
  MCP_COMPAT_TESTS=(
    "$REPO/tests/tools/test_mgs_mcp_sdk_readonly.py"
    "$(mcp_test_path test_mcp_trust_gating.py)"
    "$(mcp_test_path test_mcp_schema_cache.py)"
    "$(mcp_test_path test_mcp_multiplex_connection_keys.py)"
    "$(mcp_test_path test_mcp_tool_session_expired.py)"
  )
fi

# A retired Discord bot must never be restored by an older composite patch.
# Keep this exact cleanup after every patch application so controlled updates
# converge to the current three-agent runtime.
python3 - "$REPO/gateway/run.py" "${MGS_PATCH_GUARD_READ_ONLY:-0}" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
retired_id = "1513006098133680290"
lines = [line for line in text.splitlines(keepends=True) if retired_id not in line]
cleaned = "".join(lines)
if cleaned != text:
    if sys.argv[2] == "1":
        raise SystemExit("read-only guard: retired Discord bot ID found")
    path.write_text(cleaned)
PY
! grep -q "1513006098133680290" "$REPO/gateway/run.py" \
  || fail "retired Discord bot ID restored by patch bundle"

# Invariants that must survive every Hermes update. If any grep fails, the
# update is not production-safe for MGS gateways.
grep -q "def _auto_thread_name_from_message" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord deterministic thread naming helper"
grep -q "DISCORD_THREAD_AUTO_ADD_USERS" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord explicit thread auto-add support"
grep -q "Auto-thread member sync" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord auto-thread member sync log marker"
grep -q "def _discord_thread_auto_add_user_ids" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord per-channel thread auto-add resolver"
grep -q "DISCORD_THREAD_AUTO_ADD_USERS_BY_CHANNEL" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord per-channel thread auto-add config bridge"
grep -q "test_auto_add_is_scoped_to_parent_channel" "$REPO/tests/gateway/test_discord_thread_auto_add_by_channel.py" \
  || fail "missing Discord per-channel thread auto-add regression test"
grep -q "semantic_fallback_title" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord semantic title fallback"
grep -q "Formatação de Tabelas" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord table-formatting title classifier"
grep -q "Erro Sistema Operacional" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord OS-error title classifier"
{ grep -q "service-manager restarts while a chat task is active" "$REPO/gateway/run.py" \
    || grep -q "service-manager restarts while a chat task is active" "$REPO/gateway/run_shutdown.py"; } \
  || fail "missing restart/service-manager auto-resume marker"
grep -q "Internal continuation event" "$REPO/gateway/run.py" \
  || fail "missing silent restart continuation event"
grep -Eq "finish every outstanding|chronological order" "$REPO/gateway/run.py" \
  || fail "missing chronological restart continuation instruction"
! grep -q '_internal_auto_resume = bool(getattr(event, "internal", False))' "$REPO/gateway/run.py" \
  || fail "undefined outer event reference remains in restart-resume worker"
! grep -q "Internal restart recovery checkpoint" "$REPO/gateway/run.py" \
  || fail "legacy recovery checkpoint still active"
grep -q "_remember_auto_thread_initial_title" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord exact provisional title memory"
if grep -q "_schedule_discord_semantic_thread_rename" "$REPO/gateway/run_topics.py"; then
  [[ $(grep -c "def _schedule_discord_semantic_thread_rename" "$REPO/gateway/run_topics.py") == "1" ]] \
    || fail "duplicate/absent modular Discord thread title scheduler"
  [[ $(grep -c "async def _rename_discord_auto_thread_for_session_title" "$REPO/gateway/run_topics.py") == "1" ]] \
    || fail "duplicate/absent modular Discord thread rename function"
  [[ $(grep -c "def _sanitize_discord_thread_title" "$REPO/gateway/run_topics.py") == "1" ]] \
    || fail "duplicate/absent modular Discord title sanitizer"
  grep -q "only_if_current_name" "$REPO/gateway/run_topics.py" \
    || fail "missing modular Discord one-time rename guard"
  grep -q "discord auto-thread rename" "$REPO/gateway/run_topics.py" \
    || fail "missing modular Discord rename audit marker"
else
  grep -q "_schedule_discord_thread_title_rename" "$REPO/gateway/run.py" \
    || fail "missing Discord post-response thread rename callback"
  grep -Eq "Discord thread renamed from auto-generated title|Discord GPT-style thread title applied" "$REPO/gateway/run.py" \
    || fail "missing Discord thread rename audit log marker"
  grep -q "_discord_thread_safe_to_autorename" "$REPO/gateway/run.py" \
    || fail "missing Discord one-time AI title rename guard"
  grep -q "_discord_title_message_from_gateway_text" "$REPO/gateway/run.py" \
    || fail "missing Discord title-generator text cleanup"
  [[ $(grep -c "async def _rename_discord_thread_for_session_title" "$REPO/gateway/run.py") == "1" ]] \
    || fail "duplicate/absent Discord thread rename function"
  [[ $(grep -c "def _schedule_discord_thread_title_rename" "$REPO/gateway/run.py") == "1" ]] \
    || fail "duplicate/absent Discord thread title scheduler"
  [[ $(grep -c "async def _discord_thread_safe_to_autorename" "$REPO/gateway/run.py") == "1" ]] \
    || fail "duplicate/absent Discord safe autorename guard"
  [[ $(grep -c "def _is_discord_thread_lane" "$REPO/gateway/run.py") == "1" ]] \
    || fail "duplicate/absent Discord thread-lane helper"
  [[ $(grep -c "def _sanitize_discord_thread_title" "$REPO/gateway/run.py") == "1" ]] \
    || fail "duplicate/absent Discord title sanitizer"
  [[ $(grep -c "MGS AI-generated session title" "$REPO/gateway/run.py") == "1" ]] \
    || fail "missing/duplicate MGS Discord rename reason"
  [[ $(grep -c "Hermes auto-generated session title" "$REPO/gateway/run.py") == "0" ]] \
    || fail "unsafe legacy Discord rename reason still present"
fi
grep -q "Auto-thread skipped for REPORT-INFRA control-plane message" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord REPORT-INFRA inline/no-thread guard"
grep -q "Ignoring gateway lifecycle notice from bot" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord bot lifecycle notice ignore guard"
{ grep -q "Shutdown notification suppressed for bot-originated Discord session" "$REPO/gateway/run.py" \
    || grep -q "Shutdown notification suppressed for bot-originated Discord session" "$REPO/gateway/run_shutdown.py"; } \
  || fail "missing Discord bot-originated shutdown notification suppressor"
grep -q "DISCORD_SUPPRESS_LINK_PREVIEWS" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord suppress-link-previews config bridge"
grep -q "def _plain_message_send_kwargs" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord plain-message link-preview suppression helper"
grep -q "test_edit_preserves_suppressed_link_preview_flag" "$REPO/tests/gateway/test_discord_send.py" \
  || fail "missing Discord link-preview suppression regression tests"
grep -q "auto_continue_long_responses" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord automatic long-response continuation config"
grep -q "def _pace_long_response_batch" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord paced long-response continuation helper"
grep -q "test_send_auto_continues_past_cap_without_dropping_tail" "$REPO/tests/gateway/test_discord_split_cap.py" \
  || fail "missing Discord complete long-response delivery regression test"
{ grep -q "_hidden_truncated_tool_retries" "$REPO/agent/conversation_loop.py" \
    || grep -q "_hidden_truncated_tool_retries" "$REPO/agent/turn_tool_validation.py"; } \
  || fail "missing hidden tool-call truncation automatic recovery"
! grep -Rqs "Response truncated due to output length limit" \
  "$REPO/agent/conversation_loop.py" "$REPO/agent/turn_tool_validation.py" "$REPO/agent/turn_truncation.py" \
  || fail "internal truncation placeholder is still user-visible"
grep -q "test_hidden_truncated_tool_call_retries_then_rebuilds_without_execution" \
  "$REPO/tests/agent/test_hidden_truncated_tool_recovery.py" \
  || fail "missing hidden tool-call truncation regression test"

# v0.21.1 introduced profile-to-root OAuth fork healing. The release-tag
# implementation guessed lineage from account identity and could collapse
# independent same-account grants. Require the post-release upstream fix when
# that healer exists; older runtimes without the healer are unaffected.
AUTH_HEAL_TESTS=()
if grep -q "def _heal_forked_single_use_oauth_grants" "$REPO/hermes_cli/auth_oauth_grants.py" 2>/dev/null; then
  grep -q "account/client can issue multiple independent grants" \
    "$REPO/hermes_cli/auth_oauth_grants.py" \
    || fail "OAuth healer may collapse independent same-account grants"
  grep -q "lineage_proven" "$REPO/hermes_cli/auth_oauth_grants.py" \
    || fail "OAuth provider-block heal is missing pool-row lineage propagation"
  [[ -f "$REPO/tests/agent/test_credential_pool_profile_oauth_fork.py" ]] \
    || fail "missing OAuth fork-heal regression test"
  AUTH_HEAL_TESTS+=("$REPO/tests/agent/test_credential_pool_profile_oauth_fork.py")
fi

grep -q "AUTO_ATTACH_LOCAL_FILES_ENV" "$REPO/gateway/platforms/base.py" \
  || fail "missing Discord/local file auto-attach safety gate"
grep -q "_auto_attach_local_files_enabled" "$REPO/gateway/platforms/base.py" \
  || fail "missing local file auto-attach helper"
{ grep -q "codex response remained incomplete" "$REPO/gateway/run.py" \
    || grep -q "codex response remained incomplete" "$REPO/plugins/platforms/discord/adapter.py"; } \
  || fail "missing Discord Codex incomplete/no-content noise filter"
grep -q "_DISCORD_BOT_LOOP_NOISE_MARKERS" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord multi-agent loop-noise marker set"
grep -q "_is_discord_bot_loop_noise" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord multi-agent loop-noise filter"
grep -q "_append_thread_author_suffix" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord initial thread author suffix"
{ grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run.py" \
    || grep -q "_append_discord_thread_author_suffix" "$REPO/gateway/run_topics.py"; } \
  || fail "missing Discord AI title author suffix"
grep -q "async def delete_message" "$REPO/plugins/platforms/discord/adapter.py" \
  || fail "missing Discord delete_message cleanup_progress support"
{ grep -q "def _resolve_turn_reasoning_config" "$REPO/gateway/run.py" \
    || grep -q "def _resolve_turn_reasoning_config" "$REPO/gateway/run_config_loaders.py"; } \
  || fail "missing MGS per-turn reasoning router integration"
grep -q "def route_reasoning_config" "$REPO/gateway/reasoning_router.py" \
  || fail "missing MGS deterministic reasoning router"
{ grep -q "async def _prepare_busy_steer_payload" "$REPO/gateway/run.py" \
    || grep -q "async def _prepare_busy_steer_payload" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS universal busy-steer media normalizer"
{ grep -q "for_mid_turn_steer" "$REPO/gateway/run.py" \
    || grep -q "for_mid_turn_steer" "$REPO/gateway/run_inbound.py"; } \
  || fail "missing MGS mid-turn media enrichment mode"
{ grep -q "def _reserve_startup_steer" "$REPO/gateway/run.py" \
    || grep -q "def _reserve_startup_steer" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS ordered startup steer reservation"
{ grep -q "def _promote_agent_and_consume_startup_steers" "$REPO/gateway/run.py" \
    || grep -q "def _promote_agent_and_consume_startup_steers" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS atomic startup steer barrier/promotion"
{ grep -q "async def _try_busy_steer_event" "$REPO/gateway/run.py" \
    || grep -q "async def _try_busy_steer_event" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS stale-agent revalidation for busy steer"
{ grep -q "def _merge_startup_steer_into_message" "$REPO/gateway/run.py" \
    || grep -q "def _merge_startup_steer_into_message" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS startup steer same-turn merge"
grep -q "test_steer_mode_buffers_current_turn_when_agent_pending" "$REPO/tests/gateway/test_busy_session_ack.py" \
  || fail "missing MGS startup steer regression test"
grep -q "test_startup_barrier_waits_and_preserves_arrival_order" "$REPO/tests/gateway/test_busy_session_ack.py" \
  || fail "missing MGS startup steer async FIFO/barrier test"
grep -q "test_async_prepare_does_not_steer_into_replaced_agent" "$REPO/tests/gateway/test_busy_session_ack.py" \
  || fail "missing MGS stale-agent busy steer regression test"
{ grep -Eq 'allow_same_generation_replacement=(ctx\.)?_interrupt_depth > 0' "$REPO/gateway/run.py" \
    || grep -Eq 'allow_same_generation_replacement=(ctx\.)?_interrupt_depth > 0' "$REPO/gateway/run_turn_runner.py"; } \
  || fail "missing MGS recursive rebuilt-agent ownership transfer"
grep -q "test_reentrant_followup_transfers_same_generation_rebuilt_agent" "$REPO/tests/gateway/test_busy_session_ack.py" \
  || fail "missing MGS rebuilt-agent follow-up regression test"
{ grep -q "def _merge_leftover_steer_into_pending_turn" "$REPO/gateway/run.py" \
    || grep -q "def _merge_leftover_steer_into_pending_turn" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS queued-turn + leftover-steer merge helper"
{ grep -q "Merging leftover /steer into earlier queued turn" "$REPO/gateway/run.py" \
    || grep -q "Merging leftover /steer into earlier queued turn" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS queued-turn + leftover-steer production integration"
grep -q "test_run_agent_merges_leftover_steer_into_earlier_queued_turn" "$REPO/tests/gateway/test_run_progress_topics.py" \
  || fail "missing MGS queued-turn + leftover-steer regression test"
{ grep -q "Skipping stale startup agent promotion" "$REPO/gateway/run.py" \
    || grep -q "Skipping stale startup agent promotion" "$REPO/gateway/run_busy.py"; } \
  || fail "missing upstream-compatible stale-generation promotion guard"
grep -q "test_startup_promotion_skips_stale_generation_without_overwrite" "$REPO/tests/gateway/test_busy_session_ack.py" \
  || fail "missing stale-generation ownership regression test"
{ grep -q "Mensagem adicionada à execução atual" "$REPO/gateway/run.py" \
    || grep -q "Mensagem adicionada à execução atual" "$REPO/gateway/run_busy.py"; } \
  || fail "missing MGS PT-BR busy-steer acknowledgment"
grep -q "Vou considerá-la no próximo passo" "$REPO/tests/gateway/test_busy_session_ack.py" \
  || fail "missing MGS PT-BR busy-steer acknowledgment regression test"
{ grep -q "Image attached at:" "$REPO/gateway/run.py" \
    || grep -q "Image attached at:" "$REPO/gateway/run_inbound.py"; } \
  || fail "missing MGS mid-turn image path marker"
grep -q "def _linked_files_for_view" "$REPO/tools/skills_tool.py" \
  || fail "missing compact linked-files skill_view helper"
grep -q '"linked_files_summary"' "$REPO/tools/skills_tool.py" \
  || fail "missing compact linked-files summary result"
grep -q "test_view_compacts_large_linked_file_inventory" "$REPO/tests/tools/test_skills_tool.py" \
  || fail "missing compact linked-files regression tests"
{ grep -q '"error_code": "capacity_overflow"' "$REPO/tools/memory_tool.py" \
    || grep -q '"error_code": "capacity_overflow"' "$REPO/tools/memory_tool_store.py"; } \
  || fail "missing machine-readable memory capacity_overflow result"
grep -q "def _stage_capacity_overflow" "$REPO/tools/memory_tool.py" \
  || fail "missing failure-only memory dead-letter dispatcher"
grep -q "def stage_failure_write" "$WRITE_APPROVAL_IMPL" \
  || fail "missing atomic capacity-overflow staging helper"
grep -q "def emit_structural_write_receipt" "$REPO/tools/write_trace.py" \
  || fail "missing structural autowrite receipt emitter"
grep -q 'result\["trace_receipt"\]' "$REPO/tools/skill_manager_tool.py" \
  || fail "missing background skill structural receipt integration"
{ grep -q "def _state_fingerprint" "$REPO/tools/memory_tool.py" \
    || grep -q "def _state_fingerprint" "$REPO/tools/memory_tool_store.py"; } \
  || fail "missing locked canonical memory-state fingerprint"
grep -q '"state_fingerprint": context.get("state_fingerprint")' "$WRITE_APPROVAL_IMPL" \
  || fail "missing state-scoped dead-letter idempotency key"
grep -q "test_same_payload_against_different_state_gets_new_pending_id" "$REPO/tests/tools/test_memory_capacity_dead_letter.py" \
  || fail "missing cross-state dead-letter idempotency regression test"
grep -q "def _valid_pending_id" "$WRITE_APPROVAL_IMPL" \
  || fail "missing pending-ID path traversal guard"
grep -q "capacity overflow preserved" "$REPO/agent/background_review.py" \
  || fail "missing mandatory background capacity-loss disclosure"
grep -q "test_surfaces_capacity_dead_letter_without_rejected_content_even_when_off" "$BACKGROUND_REVIEW_SUMMARY_TEST" \
  || fail "missing background capacity disclosure regression test"
GATEWAY_ONESHOT_TESTS=()
if grep -Fq 'The run itself goes through the gateway' "$REPO/hermes_cli/oneshot.py"; then
  grep -q 'launch_gateway_chat' "$REPO/hermes_cli/main.py" || fail "missing one-shot gateway dispatcher"
  grep -q 'agent.shutdown_memory_provider' "$REPO/gateway/run_shutdown.py" || fail "missing gateway memory drain"
  grep -q 'agent.close()' "$REPO/gateway/run_shutdown.py" || fail "missing gateway agent close"
  grep -q 'test_oneshot_no_longer_owns_an_inline_agent_or_session_db' "$REPO/tests/hermes_cli/test_tui_resume_flow.py" || fail "missing no-inline-owner regression"
  grep -q 'test_finalize_single_query_runs_cleanup_when_finalize_hook_fails' "$REPO/tests/hermes_cli/test_single_query_session_finalize.py" || fail "missing cleanup-on-error regression"
  GATEWAY_ONESHOT_TESTS=("$REPO/tests/hermes_cli/test_oneshot_gateway_routing.py" "$REPO/tests/hermes_cli/test_oneshot_exit_settles_session_row.py" "$REPO/tests/hermes_cli/test_single_query_session_finalize.py")
elif grep -q "def _close_agent" "$REPO/hermes_cli/oneshot.py"; then
  grep -q 'agent.shutdown_memory_provider' "$REPO/hermes_cli/oneshot.py" \
    || fail "missing modular one-shot memory drain"
  grep -q 'agent.close()' "$REPO/hermes_cli/oneshot.py" \
    || fail "missing modular one-shot agent close"
  grep -q 'session_db.close()' "$REPO/hermes_cli/oneshot.py" \
    || fail "missing modular one-shot session DB close"
  grep -q 'test_oneshot_run_agent_closes_agent_after_chat' "$REPO/tests/hermes_cli/test_tui_resume_flow.py" \
    || fail "missing modular one-shot agent-close regression test"
  grep -q 'test_oneshot_run_agent_closes_session_db_when_agent_init_raises' "$REPO/tests/hermes_cli/test_tui_resume_flow.py" \
    || fail "missing modular one-shot session DB regression test"
elif grep -q "def _close_oneshot_agent" "$REPO/hermes_cli/oneshot.py"; then
  grep -q "_close_oneshot_agent(agent)" "$REPO/hermes_cli/oneshot.py" \
    || fail "one-shot helper exists but is not used by the agent path"
  grep -q "test_close_oneshot_agent_drains_memory_before_close" "$REPO/tests/hermes_cli/test_oneshot_usage_file.py" \
    || fail "missing legacy one-shot Honcho shutdown regression test"
else
  # Upstream bfa7a794c/97fc8a4a3 absorbed and strengthened the MGS lifecycle
  # fix: memory drains before agent.close(), and the session DB is closed even
  # when construction or conversation fails. Accept only that complete shape.
  grep -q 'agent.shutdown_memory_provider(session_messages)' "$REPO/hermes_cli/oneshot.py" \
    || fail "missing upstream one-shot memory drain"
  grep -q 'agent.close()' "$REPO/hermes_cli/oneshot.py" \
    || fail "missing upstream one-shot agent close"
  grep -q 'session_db.close()' "$REPO/hermes_cli/oneshot.py" \
    || fail "missing upstream one-shot session DB close"
  grep -q 'test_oneshot_run_agent_closes_agent_after_chat' "$REPO/tests/hermes_cli/test_tui_resume_flow.py" \
    || fail "missing upstream one-shot agent-close regression test"
  grep -q 'test_oneshot_run_agent_closes_session_db_when_agent_init_raises' "$REPO/tests/hermes_cli/test_tui_resume_flow.py" \
    || fail "missing upstream one-shot init-failure session DB regression test"
fi
grep -q '"group_sessions_per_user"' "$REPO/hermes_cli/config.py" \
  || fail "group_sessions_per_user missing from known config roots"
grep -q '"known_plugin_toolsets"' "$REPO/hermes_cli/config.py" \
  || fail "known_plugin_toolsets missing from known config roots"

"$BASE/scripts/check-retired-host-references.py" \
  || fail "retired host reference reappeared on an operational surface"

if [[ -x "${PYBIN:-}" ]]; then
  :
elif [[ -x "$REPO/venv/bin/python" ]]; then
  PYBIN="$REPO/venv/bin/python"
elif [[ -x "$REPO/.venv/bin/python" ]]; then
  PYBIN="$REPO/.venv/bin/python"
elif [[ -x "$REPO/.hermes/bin/hermes" ]]; then
  PYBIN="$(python3 "${MGS_RUNTIME_RESOLVER:-/root/mgs-agent/scripts/mgs-hermes-runtime-resolve.py}" --launcher "$REPO/.hermes/bin/hermes" --field python)"
else
  fail "No validated dependency interpreter for $REPO"
fi
"$PYBIN" -m py_compile \
  "$REPO/plugins/platforms/discord/adapter.py" \
  "$REPO/gateway/run.py" \
  "$REPO/gateway/slash_commands.py" \
  "$REPO/gateway/reasoning_router.py" \
  "$REPO/gateway/platforms/base.py" \
  "$REPO/agent/background_review.py" \
  "$REPO/hermes_cli/config.py" \
  "$REPO/hermes_cli/_early_recovery.py" \
  "$REPO/hermes_cli/oneshot.py" \
  "$REPO/tools/skills_tool.py" \
  "$REPO/tools/memory_tool.py" \
  "$WRITE_APPROVAL_IMPL" \
  "$REPO/tools/skill_manager_tool.py" \
  "$REPO/tools/write_trace.py"
if [[ -f "$REPO/hermes_cli/auth_oauth_grants.py" ]]; then
  "$PYBIN" -m py_compile "$REPO/hermes_cli/auth_oauth_grants.py"
fi

if grep -q "test_provider_identity_signature_enters_under_memory_prefix_and_is_re_read_from_one_instance" \
  "$REPO/tests/gateway/test_agent_cache.py"; then
  :
elif grep -q "test_honcho_cache_busting_config_memoized_by_mtime" \
  "$REPO/tests/gateway/test_agent_cache.py"; then
  :
else
  grep -q "test_provider_change_different_signature" "$REPO/tests/gateway/test_agent_cache.py" \
    || fail "missing cache-identity regression test"
fi

# Upstream's canonical runner isolates every test file in a fresh interpreter;
# running this mixed surface in one pytest process leaks module-level state
# across files and can make the real-home I/O guard obscure the actual failure.
# Force the validated checkout venv instead of provisioning a PM testenv during
# a production watchdog run, and disable flake retries so any first failure is
# still observable.
MGS_GUARD_TEST_PYTHON="${HERMES_PATCH_TEST_PYTHON:-$PYBIN}"
if ! "$MGS_GUARD_TEST_PYTHON" -c "import pytest" >/dev/null 2>&1; then
  MGS_GUARD_TEST_PYTHON="$(python3 "${MGS_RUNTIME_RESOLVER:-/root/mgs-agent/scripts/mgs-hermes-runtime-resolve.py}" --launcher "$HERMES_BIN" --field test_python)"
fi
[[ -x "$MGS_GUARD_TEST_PYTHON" ]] || fail "No prebuilt test environment; refusing watchdog-side dependency installation"
MGS_TEST_RUNNER_WRAPPER="${MGS_TEST_RUNNER_WRAPPER:-$BASE/scripts/mgs-native-test-runner.py}"
[[ -f "$MGS_TEST_RUNNER_WRAPPER" ]] || fail "Native isolated test wrapper missing"
MGS_GUARD_TEST_COMMAND=("$REPO/scripts/run_tests.sh")
if [[ -n "${MGS_TEST_RUNNER_WRAPPER:-}" ]]; then
  MGS_GUARD_TEST_COMMAND=("$MGS_GUARD_TEST_PYTHON" "$MGS_TEST_RUNNER_WRAPPER" "$REPO" -j 2 --file-retries 0)
fi
(cd "$REPO" && env -u __HERMES_ACTIVATED -u __HERMES_TEST_PYTHON \
  HERMES_PYTHON="$MGS_GUARD_TEST_PYTHON" \
  HERMES_TEST_WORKERS="${HERMES_PATCH_TEST_WORKERS:-4}" \
  HERMES_TEST_FILE_RETRIES=0 \
  "${MGS_GUARD_TEST_COMMAND[@]}" -q \
  "$REPO/tests/gateway/test_restart_resume_pending.py" \
  "$REPO/tests/gateway/test_busy_session_ack.py" \
  "$REPO/tests/gateway/test_discord_send.py" \
  "$REPO/tests/gateway/test_discord_split_cap.py" \
  "$REPO/tests/agent/test_hidden_truncated_tool_recovery.py" \
  "$REPO/tests/gateway/test_discord_bot_filter.py" \
  "$REPO/tests/gateway/test_discord_free_response.py" \
  "$REPO/tests/gateway/test_discord_channel_controls.py" \
  "$REPO/tests/gateway/test_discord_edit_message_overflow.py" \
  "$REPO/tests/gateway/test_discord_slash_commands.py" \
  "$REPO/tests/gateway/test_extract_local_files.py" \
  "$REPO/tests/gateway/test_fast_command.py" \
  "$REPO/tests/gateway/test_session.py" \
  "$REPO/tests/gateway/test_mirror.py" \
  "$REPO/tests/gateway/test_agent_cache.py" \
  "$REPO/tests/gateway/test_discord_thread_auto_add_by_channel.py" \
  "$REPO/tests/gateway/test_reasoning_command.py" \
  "$REPO/tests/gateway/test_auto_reasoning_routing.py" \
  "$REPO/tests/gateway/test_telegram_photo_interrupts.py" \
  "$REPO/tests/tools/test_skills_tool.py" \
  "$REPO/tests/tools/test_memory_tool.py" \
  "$REPO/tests/tools/test_memory_capacity_dead_letter.py" \
  "$REPO/tests/tools/test_write_approval.py" \
  "$BACKGROUND_REVIEW_SUMMARY_TEST" \
  "$REPO/tests/hermes_cli/test_oneshot_usage_file.py" \
  "$REPO/tests/hermes_cli/test_tui_resume_flow.py" \
  "$REPO/tests/hermes_cli/test_config_validation.py" \
  "$REPO/tests/tools/test_write_trace.py" \
  "${GATEWAY_ONESHOT_TESTS[@]}" \
  "${MCP_COMPAT_TESTS[@]}" \
  "${PROGRESS_CLEANUP_TESTS[@]}" \
  "${CODEX_INTEGRITY_TESTS[@]}" \
  "${AUTH_HEAL_TESTS[@]}")

log "OK Hermes MGS patches present, py_compile, one-shot lifecycle, dead-letter/trace and busy-steer tests passed"
