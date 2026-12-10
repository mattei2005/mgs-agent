# Sourced by the MGS patch guards. This exception attests one exact offline test
# postimage; it never accepts other drift or changes gateway behavior.
MGS_WATCHDOG_OVERLAY_PRIMARY=mgs-runtime-customizations-2026-12-02-main-b2ae3c05b1-final.patch
MGS_WATCHDOG_OVERLAY_PATCH=discord-progress-cleanup-offline-ledger-2026-12-10.patch
MGS_WATCHDOG_OVERLAY_TEST=tests/gateway/test_progress_cleanup_drain_race_mgs.py
MGS_WATCHDOG_OVERLAY_BEFORE=e0e2a3c16750a2087150069ca71b6a9a979d2603
MGS_WATCHDOG_OVERLAY_AFTER=0e03f2b51fa970a4529a1ec23e073f2353a5db82
MGS_WATCHDOG_OVERLAY_PATCH_SHA256=322aabb38b8048b77f34f8c184b3945eec275754842d1ffe37ea61257d0baea5

mgs_watchdog_overlay_artifact() {
  local digest
  digest=$(sha256sum "$1/$MGS_WATCHDOG_OVERLAY_PATCH") || return 1
  [[ "${digest%% *}" == "$MGS_WATCHDOG_OVERLAY_PATCH_SHA256" ]]
}

mgs_watchdog_overlay_hash() {
  local repo="$1" file="$1/$MGS_WATCHDOG_OVERLAY_TEST"
  [[ -f "$file" && ! -L "$file" && ! -x "$file" ]] || return 1
  git -C "$repo" hash-object --no-filters "$MGS_WATCHDOG_OVERLAY_TEST"
}

mgs_watchdog_overlay_present() {
  local repo="$1" patches="$2" primary="$3"
  [[ "$primary" == "$MGS_WATCHDOG_OVERLAY_PRIMARY" ]] || return 1
  [[ "$(mgs_watchdog_overlay_hash "$repo")" == "$MGS_WATCHDOG_OVERLAY_AFTER" ]] || return 1
  mgs_watchdog_overlay_artifact "$patches" || return 1
  git -C "$repo" apply --reverse --check "$patches/$MGS_WATCHDOG_OVERLAY_PATCH" >/dev/null 2>&1 &&
    git -C "$repo" apply --reverse --check --exclude="$MGS_WATCHDOG_OVERLAY_TEST" "$patches/$primary" >/dev/null 2>&1
}

mgs_watchdog_overlay_ensure() {
  local repo="$1" patches="$2" read_only="$3" patch="$2/$MGS_WATCHDOG_OVERLAY_PATCH"
  mgs_watchdog_overlay_present "$repo" "$patches" "$MGS_WATCHDOG_OVERLAY_PRIMARY" && return 0
  [[ "$(mgs_watchdog_overlay_hash "$repo")" == "$MGS_WATCHDOG_OVERLAY_BEFORE" ]] || return 1
  mgs_watchdog_overlay_artifact "$patches" || return 1
  git -C "$repo" apply --reverse --check "$patches/$MGS_WATCHDOG_OVERLAY_PRIMARY" >/dev/null 2>&1 || return 1
  git -C "$repo" apply --check "$patch" || return 1
  [[ "$read_only" != 1 ]] || return 1
  git -C "$repo" apply "$patch" || return 1
  mgs_watchdog_overlay_present "$repo" "$patches" "$MGS_WATCHDOG_OVERLAY_PRIMARY"
}
