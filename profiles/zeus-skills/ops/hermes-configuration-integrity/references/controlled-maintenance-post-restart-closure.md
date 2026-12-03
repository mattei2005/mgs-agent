# Controlled Hermes/VPS Maintenance — Post-Restart Closure

Use after a detached safe finalizer has activated a frozen Hermes target and the remaining work is independent validation, durable closure, and one final REPORT-INFRA. Substitute IDs, SHAs, PIDs, expected test totals, and markers from the current authorized maintenance record.

## Required inputs

- Frozen target SHA and expected `origin/main` relationship.
- Canonical runtime patch path, SHA-256, and expected path count.
- Previous gateway PIDs.
- Finalizer reason, unit, log, order, and authorization source.
- Inventory and checkpoint IDs.
- Expected guard/regression totals and one-shot markers.

Do not infer missing values; recover them from audit, inventory, checkpoint, and the authorized task.

## 1. Prove finalizer completion

1. Inspect a bounded tail window of `logs/events-audit.jsonl`; derive the tail line range first rather than loading a multi-megabyte JSONL file broadly.
2. Locate `prepared`, `scheduled`, `started`, one READY event per agent, and `finished` for the exact reason.
3. Open only the named finalizer log. Require READY in the requested sequential order, systemd+Discord readiness per agent, and terminal `DONE`.
4. If `DONE` is absent, inspect the named transient systemd unit. Wait only while it is still running. Do not schedule or perform a second restart merely because the validator arrived early.

### Early user check-in while validation is still running

If the user asks whether the update succeeded before the external validator finishes:

1. Verify the finalizer and live gateways first.
2. Inspect the existing validator job/session rather than launching duplicate guard, regression, or smoke suites concurrently.
3. Report the narrow truth: activation/reconnection passed, but final closure is still running.
4. Wait for the existing validator's terminal result, then issue one consolidated report. Do not call the maintenance complete from READY markers alone.

### Resume an activation whose validator stopped or never closed

When activation is already live but the independent validator terminated, was never scheduled, or left only `activated_pending_validation`:

1. Reconcile audit, finalizer log, unit history, wrapper/process provenance, and current gateway state before acting. Do not infer that the target is inactive from a missing final-status file.
2. Inspect the validator entry point before invoking it. If its normal `main()` can roll back pointers or restart gateways on a failed gate, never run that entry point inside the active gateway turn.
3. Use a side-effect-free acceptance function/mode, or execute the exact gates individually in foreground: immutable/target checks, live provenance, current readiness, config/auth, mirrors, patch reverse-check, guard, regression, and exact-marker one-shots.
4. Treat readiness artifacts as PID-bound. A READY file for an earlier process proves only that earlier activation. If current healthy PIDs differ, validate fresh service start times and Discord connection markers; do not relabel stale readiness as current or call it a target failure.
5. If every gate passes, persist the result, `final-status.json`, inventory, checkpoint, audit, and one REPORT-INFRA readback without a duplicate restart or a second thread post. If a gate fails, classify target failure versus controller defect and use only the authorized detached rollback path—never a foreground rollback from the live agent.

## 2. Revalidate gateways independently

For every gateway read `ActiveState`, `SubState`, `MainPID`, `ExecMainStatus`, `NRestarts`, and start time. Require:

- `active/running`;
- `MainPID` differs from the recorded pre-restart PID;
- `ExecMainStatus=0`;
- no restart loop;
- an agent-log Discord connection marker later than that gateway's restart/start time.

Finalizer READY is evidence, but it does not replace current live readback. Service names and `hermes --version` banner text are not sufficient runtime provenance: the banner can show a fetched `upstream <sha>` while the wrapper/process still runs an older checkout. Triangulate literal wrapper `readlink`, resolved entrypoint and shebang, service PID command line, active repository `HEAD`, editable import path, and installed metadata version. Any disagreement blocks closure until reconciled.

## 3. Validate the VPS without widening scope

Check the exact package/version requested, `dpkg --audit`, snap refresh status, and `/var/run/reboot-required`. Report reboot/autoremove truthfully. Do not run autoremove, reboot, package upgrades, or cleanup unless separately authorized.

## 4. Validate the frozen target and local patch

Treat Git as authoritative. The cutover-blocking snapshot must contain only runtime-critical immutable inputs: target code/patch, launchers, managed profile config/SOUL, readiness/finalizer helpers, and the exact execution scripts. Back up profile `auth.json`, but do not use its exact bytes as a cutover blocker because OAuth refresh can legitimately rewrite it during an active conversation; instead require existence, parseability, permission sanity, and live `auth status` in preflight/acceptance. Do not include self-improvement-managed skills, reports, inventory, checkpoints, audit logs, or notifier state in that blocking hash set: authorized closure forks can legitimately update those mutable artifacts after preparation and cause a false pre-cutover drift. Fingerprint mutable artifacts separately for reconciliation and REPORT-INFRA, then read them back after closure; their legitimate mutation is not target-runtime drift.

- exact `HEAD`;
- local `origin/main` and `HEAD..origin/main` count;
- ancestry relationship;
- exact patch SHA-256;
- `git apply --reverse --check`;
- exact live patch path set.

A version banner may identify the release correctly while update-status text is cache-shaped. If it conflicts with the graph, report release/version and Git behind count separately. An upstream commit arriving after freeze is not target drift.

### Planned cutover writes need two-state validation

If the finalizer intentionally replaces a managed config, SOUL, launcher, or other frozen path during cutover, a pre-cutover checksum manifest cannot be replayed blindly after activation: the expected transition will look like drift.

1. Keep the preimage checksum immutable as rollback evidence; never regenerate it from the already-active bytes merely to make validation green.
2. Name every planned transition path in the controller contract before scheduling.
3. In post-cutover validation, exclude only those named paths from the preimage comparison and require each one to equal its separately frozen target bytes exactly, including its live/versioned mirror pair when applicable.
4. Any other mismatch remains a hard failure. An unnamed changed path must not be excused as “probably part of cutover.”
5. Contract-test both sides: the planned target transition passes, while drift in any non-transition path still fails.

This separates a legitimate state transition from mutable closure artifacts and prevents both false rollback and post-hoc snapshot blessing.

- Exercise the actual gateway startup entry point with disposable copies of the deployed config and mirror. Calling `load_config()` alone does not exercise startup disk writes to `_config_version`. If startup only advances that stamp, accept only the exact tested source and target integer versions, compare the entire remaining parsed config recursively by both type and value, and require live/mirror equality. Test that other changed keys, type changes and unexpected stamp values still abort. Preserve the original preimage, and record separately which config and DB schema stamps persist after a code-only rollback.
- Do not wait for the periodic mirror during a restart gate. Verify the live config against the frozen native startup result, then acquire the periodic publisher's actual lock. Inspect the scheduler command as well as the script: MGS can acquire `/var/lock/sync_souls.lock` via `flock` in the cron entry rather than in `sync-souls.sh`. Use that lock only after confirming both publishers honor it; a private lock does not serialize the periodic writer. Do not invoke full `sync-souls.sh` to publish one config: it also mirrors SOUL and runs `rsync --delete` on skills.
- Under that lock, accept the named profile's mirror if it already matches the validated live bytes. Otherwise, publish only if the plan authorizes the write and the mirror still equals its frozen preimage. Stage the exact bytes in a mode-0600 sibling file, recheck live bytes and mirror preimage immediately before atomic replace, then read back both files before continuing. Fail closed on an unexpected live or mirror state. Exercise stale mirror, already-synced retry, and competing edit using the corrected controller on disposable profiles, not a separate imitation of its logic.

### Path-set pitfall: tracked diff can undercount

`git diff --name-only HEAD` excludes untracked files. A 39-path patch can therefore appear as 33 tracked modifications when six patch files are new/untracked. Validate the set instead:

1. Derive unique patch paths from `+++ b/<path>` headers or an equivalent parser.
2. Collect live changed paths with `git status --porcelain=v1 -uall`.
3. Normalize rename syntax if present.
4. Require equal sets, zero missing paths, and zero extra paths.

Never lower the expected patch count based only on tracked diff output.

### Retry preflight: prove the controller contract before another cutover

After a controller/validator-caused rollback, first read the exact prior receipt, launcher, live PIDs, and current live/mirror pairs. Reuse the frozen candidate only if its code, patch, and relevant test evidence still match. A code-only rollback can leave a legitimately migrated config or database in place; do not restore old bytes simply to make old preflight hashes pass. Verify the migrated state against the already-proven transition, preserve the historical preimage, and freeze a separate retry baseline including current PIDs and per-profile config state. A profile already on the target schema may need no mirror write. Verify the referenced rollback artifact itself is readable and intact; link existence or file size alone does not prove recovery. Require an isolated controller contract test before scheduling another attempt:

1. Read and transform execution scripts from their direct file bytes. Do not reconstruct production shell from a rendered/redacted tool excerpt: secret masking or output compaction can turn an intended variable into a truncated name such as `$AUTH_` or append unrelated text to the same shell word.
2. Rebuild every authorization/source line from an exact known template. Then scan all uppercase shell-variable references and require each to be assigned globally, declared locally, or explicitly allowlisted as an intentional environment input.
3. Make producer/consumer filenames a checked contract. If the validator consumes `activation-context.json`, require that exact file to exist and be included in the frozen snapshot; a near-name such as `context.json` is not equivalent.
4. Syntax-check the exact controller and verify its input checksums. Exercise its actual entry point in isolation with external effects mocked: success in the authorized order; pre-acceptance failure stopping before the next agent and rolling back only touched agents; and post-acceptance report failure leaving live runtime in place without a second send. Assert terminal receipt states and report-ID handling. Verify real read-only collector output separately (for example, that `systemctl show` actually requests every property the validator consumes); permissive mocks can supply keys the production collector never returns.
5. Give the validator an explicit `preflight` mode that skips only facts impossible before cutover—live wrapper pointer and new gateway PIDs/runtime provenance. It must still run the exact candidate snapshot/path checks, version, config/auth, canonical guard, regression, one-shots, mirrors, failed-unit check, and post-validation path-set check. Write a separate `preflight_pass` result; never let it masquerade as live production acceptance.
6. After any script correction, regenerate both execution checksums and the immutable snapshot entries for those scripts, then validate both again. A green preflight proves the procedure is ready; it does not prove production activation.

Only a fresh authorization after the corrected preflight may reopen the production cutover.

- Separate the owner's status questions from changes to maintenance authority. A detached controller that treats every new human message as a cancellation makes the update incompatible with live follow-up. Bind the cancellation path to an authenticated, explicit hold/stop or scope change; preserve a fail-closed path for genuinely ambiguous instructions. Exercise the actual controller with a normal progress question and an explicit stop arriving between agents: the first must leave the rollout running; the second must stop before the next agent and follow the approved containment path. Do not hot-edit a frozen or running controller to compensate. Keep progress and the verified verdict in the original thread; use the infra embed for technical audit, not as the user-facing verdict.

## 5. Acceptance tests

Run the canonical patch guard and post-upstream regression pack with the live venv and required `BASE`, `REPO`, and `PYBIN`. Require command rc=0 and the operation's expected totals. Keep finite jobs in foreground in Discord operations. For native PM installs, resolve a prebuilt test interpreter before scheduling with `python3 /root/mgs-agent/scripts/mgs-hermes-runtime-resolve.py --launcher "$HERMES_BIN" --field test_python`. Run that absolute interpreter from the frozen checkout, require `import pytest` and verify the runtime module's import path belongs to that checkout. Pass the executable path explicitly as `HERMES_PATCH_TEST_PYTHON` to the detached read-only guard; an interactive shell's PATH or test environment is not evidence of what the controller will use. The operational interpreter can be healthy without pytest. If only the post-cutover guard lacked the test environment and all gateways already accepted the target, run the missing read-only guard with the validated native test generation and close the existing activation without another restart. The safe-restart exception may run detached only through the canonical finalizer/controller; never attach raw process completion notifications. Do not use `cronjob deliver=origin` as a user-facing restart notifier in MGS Discord: Hermes wraps its stdout with `Cronjob Response`, job ID, separators, and an English management footer, which creates operational noise and is not a normal thread reply. This scheduler wrapper is unrelated to Discord `tool_progress`; do not change the MGS policy `tool_progress: all` to hide cron cards. If Rodolfo explicitly asks to be notified, explain before restart that the canonical asynchronous closure is the REPORT-INFRA; send a normal origin reply only when a resumed/active user turn exists, never by cron wrapper or raw background process.

## 6. Config checks and exact one-shot smokes

Select profiles with `HERMES_HOME`:

- root: `/root/.hermes`;
- agent: `/root/.hermes/profiles/<agent>`.

For each profile:

1. Validate the exact candidate CLI invocation during preflight with `hermes --help`; do not add legacy or undocumented quiet flags. In Hermes v0.19.0, `-q` is not accepted, so the validated one-shot form is `hermes -z "..."` plus the profile selector where applicable.
2. `hermes config check` must return rc=0.
3. Run `hermes -z` with a profile-specific exact marker.
4. Require both rc=0 and marker presence. Complete stdout with nonzero teardown is not a pass when the closure contract requires rc=0.

Summarize only rc and marker presence; never print auth material.

When the real Codex/Honcho canary runs out of a disposable `HOME` and its spawned local gateway says no PM dependency environment is committed, seed the isolated install key with the frozen candidate's exact `facts.json` and expose only its validated dependency generations for reuse; do not run `pm repair`, borrow the live profile, or change the deployment launcher just to make the test pass. Do not copy reusable production OAuth refresh tokens or unrelated secrets into the disposable profile. Use `honcho_profile(peer="ai")`, keep memory writes disabled in the test, and require a single exact-argument read with a successful tool result, real model/provider, exact response and exit 0. A successful test with the candidate still does not prove that any production gateway loaded it.

## 7. Preservation checks

- Compare live and versioned config/SOUL byte-for-byte for every managed agent.
- Verify each required bundled capability by checking its `SKILL.md` in root and agent homes.
- For Atena/Ares MGS Google Workspace compatibility skills, verify the canonical Service Account route remains documented and the retired compatibility entry point still fails closed with its expected rc. Do not treat this deliberate fail-closed rc as a generic smoke failure.

## 8. Durable closure and REPORT-INFRA order

Only after all gates pass:

1. Atomically update inventory to `activated_validated` with finalizer unit/log/order, old and new PIDs, result, and timestamp.
2. Append activation audit and validate both writes by readback.
3. Complete the checkpoint through `mgs-knowledge-control.py checkpoint-upsert`; run knowledge validation and read back the exact checkpoint.
4. Send exactly one final REPORT-INFRA Embed through the canonical helper: empty `content`, no mentions, no thread, and no text duplicate.
5. Parse the returned message ID and perform Discord GET readback. Require destination channel, exact message ID, empty content, one embed, zero mentions, and required fields.
6. Atomically store message ID/readback in inventory and append a dedicated report-readback audit event.
7. Perform final readback of inventory, checkpoint, Git target/behind count, gateways, and VPS package/reboot state.
8. Reconcile writes produced during closure. A validator, inventory discovery pass, or self-improvement hook can create new mirror/inventory diffs after an earlier auto-commit. Compare local HEAD with its remote, identify the exact residual paths, and classify them explicitly:
   - operational drift or missing artifact: block closure;
   - validated documentation/inventory housekeeping under an auto-versioning policy: report as pending automatic consolidation, not as a runtime failure.
9. Confirm the one-shot validator has terminated or been removed from the active schedule before saying no background work remains. Never claim a fully clean repository from an earlier status snapshot if a closure fork could still write afterward.

10. Require every terminal controller path to write a machine-readable `final-status.json`: `activated_validated`, `activation_failed_rolled_back`, `activation_failed_rollback_incomplete`, or `activated_validated_closure_pending`. A notifier must not infer completion from partial logs.
11. On rollback, atomically restore inventory provenance to the runtime actually active after rollback: checkout path, `HEAD`, metadata version, literal wrapper target, gateway state, rollback result, and timestamp. Preserve the target trial results in a separate field; never leave target paths labeled active after a successful rollback.
12. A fully green independent stage after rollback proves release readiness, not production activation. Keep checkpoint/inventory state explicitly `not_completed` until a later authorized cutover passes live validation.
13. Do not create a `cronjob deliver=origin` for completion notices in MGS Discord. If a previously created bounded notifier exists, inventory its script/job ID, verify it is completed/removed, remove the orphan scheduler script, and report the cleanup; REPORT-INFRA remains the canonical asynchronous closure when no active origin turn can safely resume.

If any gate fails, persist the real failed stage and distinguish a validator-invocation defect from a target-runtime defect. Send one failure REPORT-INFRA and state containment. Execute only the reversible pointer/runtime rollback that was explicitly authorized in the maintenance contract; never improvise a destructive rollback. If the bad gate was only an invalid CLI invocation, validate the corrected exact command against the independent stage without restarting, but require fresh authorization before another production cutover.

## Executive output

Report only VPS state; Hermes version/target/behind count; patch count/reverse-check; guard/regression totals; config/smoke totals; gateway order and old→new PIDs; inventory/checkpoint closure; final REPORT-INFRA message ID/readback; and any bounded residuals. Separate frozen-out upstream commits, development-only dependency advisories, and pending auto-versioning housekeeping from runtime blockers. Do not include raw traces or credentials.
