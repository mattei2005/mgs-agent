# Hermes update — pre-port baseline and patch-coverage gate

Use this reference before porting a large local Hermes customization surface to a moving upstream.

## Why this gate exists

A narrow patch guard can be green while the wider locally modified test surface is already red. Likewise, `ensure-hermes-mgs-patches.sh` can know about newer feature patches that a separately hardcoded updater precheck never tests. Both conditions create false confidence before the port begins.

## Required sequence

1. Fetch once, capture `HEAD`, target upstream SHA, latest public tag, timestamp, and ancestry. Freeze that SHA for the port; do not chase later commits mid-port.
2. Reconcile recently completed agent/thread work before snapshotting the local surface. Use direct operational threads first, then audit log, inventory/REPORT-INFRA, Git, and session history only as needed. Confirm live configs still match versioned mirrors.
3. Capture the complete local surface:
   - tracked, staged, and untracked files;
   - local files also changed upstream;
   - untracked-path collisions with the target;
   - current canonical patch artifacts and guard invariants.
4. Run a **broad baseline suite** over every locally modified production module and its associated tests, not only the tests named by the current patch guard. Discover runnable test files separately from `conftest.py` and fixture/support modules: accounting for a source file is not evidence that tests executed in it. Record exact passed/failed/subtest counts. Resolve every unexplained failure before semantic port work starts; keep inherited skips/xfails separately classified rather than calling them passed.
5. Treat a test-only compatibility failure as a real baseline gate. Example class: production starts passing a new keyword argument such as `suppress_embeds`, but an older fake `channel.send()` has a fixed signature. Update all relevant fakes to accept the production contract (explicit argument or `**kwargs`) and rerun the broad suite. Do not mislabel this as a production outage, but do not port from a red baseline.
6. Eliminate dual patch inventories:
   - derive the updater precheck list from the canonical guard/manifest, or validate exact set equality;
   - require all post-consolidation feature patches to be represented by the newest consolidated runtime artifact or explicitly tested as supplemental patches;
   - fail closed if the guard references artifacts omitted by precheck, or if precheck tests stale artifacts no longer canonical.
7. In a clean worktree at the frozen SHA, require:
   - consolidated patch applies cleanly;
   - no untracked collision;
   - broad baseline plus target-upstream overlap tests pass;
   - fresh-checkout reproduction succeeds.
8. Only then stage the live update without restart. Prefer reversible `git stash push -u` and `git merge --ff-only <frozen-sha>` over `git reset --hard` or a moving `origin/main` target.

## Preservation proof for a large customization surface

Do not equate “patch applied” with “nothing was lost.” Build an explicit preservation proof:

1. Before porting, create a manifest of every tracked modification and untracked MGS file with path, size, SHA-256, and tracked status. Archive those files and the binary Git diff separately; verify both archives by checksum.
2. Materialize the complete local surface as a snapshot commit in the isolated clone. Port onto the frozen target, preserving upstream behavior and reintroducing each MGS invariant with its regression test. If `git apply --3way` cannot find moved paths, first read back the candidate index and worktree. From a clean candidate at the target, where the snapshot and target share the verified upstream base, use `git -c core.hooksPath=/dev/null merge --no-edit --no-commit --no-ff "$local_snapshot"` in the isolated repository for rename-aware reconciliation. Save the unmerged paths and index stages (`git ls-files -u`, `git show :<stage>:<path>`) before editing; never take a whole side over auto-merged hunks.
3. Generate the consolidated binary patch from `frozen-target..validated-port`; never synthesize it from a partial list of old patch files.
4. Prove exact reproduction in an independently initialized clean target. For the Git-tree check without another full checkout, set `GIT_INDEX_FILE` to a fresh scratch path, run `git read-tree "$frozen_target"`, `git apply --cached --check "$patch"`, `git apply --cached "$patch"`, then require `git write-tree` to equal the tested candidate tree and `git apply --cached --reverse --check "$patch"` to pass. This proves byte-level tracked-tree reproduction, not imports, runtime behavior, or integration with the production guard.
5. Compare the pre-port manifest path set with the final port diff. Every original path must either remain in the final patch or be explicitly proven byte/behavior-equivalent to upstream. After live staging, compare every final port path byte-for-byte with the staged checkout.

This separates three claims that must not be conflated: all original paths were accounted for, the consolidated artifact is reproducible, and the live stage exactly matches the reviewed port.

For the concrete semantic-merge pattern, one-shot Honcho teardown diagnosis, exact guard predicates, OAuth gate, and restart-snapshot expansion discovered during a 976-commit port, load `references/hermes-update-2026-07-19-port-lifecycle.md`.

## Semantic compatibility after upstream refactors

1. Locate the target's actual call site, implementation and regression tests before adapting a patch. When code moves into mixins or extracted modules, carry the MGS invariant into the new owner and test that path; a method name retained in the old file or a syntax-only pass does not prove startup works.
2. Map every baseline test module to the candidate. For retired entry points, trace the current caller to its new owner and test the original guarantees there, including cleanup on error or stale ownership where applicable. For example, when one-shot execution moves from an inline agent to the gateway, use gateway-routing, settlement, and cleanup tests and assert it does not recreate an inline owner. Record one-to-many replacements and update both guard predicates and test selection; do not resurrect a removed private API or silently drop its coverage.
3. Test both new calls and persisted replay when mutation APIs change. A transition from whole-entry replacement to span patching must preserve already-reviewed pending records, unchanged files on rejection, capacity-error metadata and dead-letter behavior; passing only the new action leaves old durable records stranded.
4. Run `git diff --check <frozen-target>` as well as the working-tree check before exporting the final patch, because committed port changes can contain whitespace errors that the latter omits. Correct introduced errors without unrelated reformatting, then recreate and verify the exported artifact.

## Test isolation and failure classification

- Allocate isolated OS home and temp directories, remove production credentials/routing variables, and inspect the target conftest before setting `HERMES_HOME`. If it protects the pre-import home, leave `HERMES_HOME` unset and let the conftest allocate it; otherwise use a disposable test home. Keep the synthetic OS `HOME` distinct from the parent of a profile fixture named `.hermes` unless the test explicitly exercises default-home behavior: `HOME/.hermes` can select the default credential store instead of the fixture's profile route. Tests must not inherit production channel scope, bot policy, or session state.
- A sandboxed port baseline should mount scratch-backed storage at a short guest path for Unix sockets, expose the isolated worktree's Git metadata read-only, and give the gateway conftest its own writable `.pytest-cache`. Bind only the exact required helper plus synthetic config when a test expects an MGS absolute path; never mount the live profile or bypass its guards to fix a fixture. Record environment failures, then rerun those same modules and reconcile the full test set before interpreting candidate regressions.
- Build an isolated target venv with the exact relevant extras before interpreting provider/platform failures. A missing optional extra is a test-environment gap, not a runtime regression.
- If failures suggest module-order pollution or mocked SDK leakage, rerun each failed module in its own fresh Python process, not all failed modules together. Record broad and isolated results separately; compare an unresolved failure with clean upstream under the same environment before blaming the port. Require every port-relevant failure to pass in isolation or have an explicit, evidenced applicability disposition.
- Production keyword changes such as `suppress_embeds`/`suppress` require updating all fake `send()`/`edit()` signatures and assertions. Also isolate tests from live env values rather than weakening production behavior to satisfy old fixtures.
- Filesystem timestamp tests must force a distinct `mtime_ns`; back-to-back writes can share one timestamp tick and create false cache failures.
- Tests for a legacy/fallback data source must mock the new primary source. Otherwise live state (for example `state.db`) can win before the fixture under test is consulted.
- Place media fixtures under sandbox roots accepted by the native delivery policy; do not relax production media protection to make fixtures pass. Report environment failures, fixture incompatibilities and test timeouts separately from runtime defects.

### Fixture and immutable-evidence invariants

- When a host-cwd unit fixture sits under `/root`, the native container-prefix detector may intentionally classify it as container-local. In that isolated test only, mark the exact synthetic launch path as host; do not relax production path classification or Docker access policy.
- Once a supplement is absorbed into a new consolidated artifact, require guard/manifest ownership equality and its behavior tests instead of reverse-applying the obsolete supplement against refactored source or normalized fixtures. Keep rollback artifacts unchanged and fail closed if ownership is missing.
- Adapt the patch guard and manifest in a staged MGS base, not in production. Run the guard read-only on both the patched candidate and the previous runtime clone; run the updater's actual guard/manifest selection logic against that staged base and apply-check its exact selected patches on the untouched upstream tree. For regression tests selected by the guard, use an isolated per-file runner that fails if any named path is missing or duplicated, and preserve separate receipts for candidate and rollback compatibility. Read-only guard mode must refuse corrective writes, including retired-ID cleanup.
- Never update checksum-frozen initial preparation metadata to track a rebased candidate. Keep a separate `candidate-state.json` and append-only validation receipts; preserve and verify the original rollback manifest before promotion.

### Bounded native-runner recipe

1. Inspect `scripts/run_tests.sh` and its argument/environment handling in the frozen target. When that runner exists, invoke it from the candidate with `HERMES_PYTHON=<candidate>/.venv/bin/python`, `HERMES_TEST_WORKERS=2`, and the exact module list. Set supported file-timeout/retry controls explicitly; do not substitute a guessed runner interface.
2. Give each named batch its own isolated `HOME`, scratch-backed `TMPDIR`/`TMP`/`TEMP`, log and result JSON. Stream child stdout/stderr directly to the retained log. Bound the batch below the tool's observed execution ceiling, not merely its advertised timeout; on interruption inspect surviving owned processes and partial evidence before resuming only uncompleted work.
3. Save each batch's tested upstream SHA, port HEAD, requested/completed module lists, process exit status, timeout flag and native summary. Aggregate with code and require exact set equality with the approved module plan; preserve skipped and expected-failure classifications rather than counting them as passed.
   - When invoking `run_tests_parallel.py` through a scratch-confinement wrapper, pass `--paths` as ONE colon-separated value; multiple following positional paths can override it and silently omit the first file. Override only `_runner_scratch_root` in memory, keep the native runner unchanged, and verify the actual completed path set. Some native runners select `/var/tmp` regardless of TMPDIR; inspect this before the first batch.
   - Keep scratch-specific fixture repairs narrow. An ancestor named `profiles` can trigger the cron named-profile fail-closed policy, and a `/root` ancestor can correctly deny generated media. Create only the named synthetic homes and allow only the test's exact generated-media root; assert profile-relative paths relative to the fixture root. Never relax production path or deleted-profile guards to make fixtures pass.
   - Split genuinely long parameterized soak modules into disjoint, exhaustive `-k` batches with preserved scenarios instead of reducing virtual days or hiding timeouts. Retain interrupted receipts, reconcile child processes, aggregate each parameter once, and keep inherited xfails separate from new regressions.
4. On a new target or after a candidate edit, retain prior receipts and use new run names. A focused rerun closes the specific diagnostic only; for acceptance, seal the candidate with `git write-tree`, verify no unstaged or unexpected untracked files before and after, and reconcile disjoint shard receipts for that exact tree. Never combine passes from different candidate trees into a final green suite. Keep broad-suite, patch-guard and post-upstream results separate and disclose overlap.
5. Prefer the native per-file summary parser or structured counts when aggregating results. If parsing compact progress labels, anchor count tokens at a token boundary: `(?:^|\s)(\d+)s(?=\s|,|$)` matches a skipped-count token without reading the fractional seconds in `0.7s` as seven skipped tests. Reconcile module identities and aggregate counts against native batch summaries before reporting totals.
6. For a known upstream xfail, compare the installed baseline and candidate under the same scenario, then inspect the relevant live selectors or pool metadata before judging applicability. Record pre-existing behavior, newly introduced behavior and currently inapplicable conditions separately; never remove an xfail marker or count it as a pass to close the upgrade.

### Launcher ownership at controlled cutover

- Validate runtime discovery against both the current launcher and a candidate launcher minted with the candidate's native `hermes_cli._launchers.stage_launcher`. Mint only into scratch, use an isolated home/store, and prove the canonical launcher unchanged; this tests identity without activating a gateway.
- For a native PM shell launcher, obtain its machine-readable command with `--print-runtime-command` instead of deriving a repository from `#!/bin/sh`. Validate the returned argument list; identify the literal source root from the bootstrap's `sys.path.insert(0, ...)` using AST parsing, not `eval`. Query that checkout's read-only `pm.environments.selected_venv` and `venv_python` APIs with the returned bootstrap interpreter, then exercise the selected interpreter's real operational SDK imports. Do not confuse bootstrap Python, runtime dependencies and test environments.
- Before promoting a native-PM checkout, require the watchdog to resolve the exact destination checkout's prebuilt test generation under the real cron profile environment and import pytest plus the required platform SDK. A green suite in the staging checkout does not provision the activated checkout's distinct PM install key. Build the locked `dev`/`test` side environment explicitly via native PM with the required extras (including Discord for the MGS guard), outside the watchdog; never install test dependencies into the application generation or fall back to another checkout's venv. Verify the unchanged application selector and run the unchanged canonical watchdog read-only after provisioning. For recovery, reconcile the native job and existing notification before any retry; the native scheduler's next real tick and independently verified delivery remain separate from a successful manual wrapper run.
- Preserve the selected venv interpreter path without resolving its final symlink: `Path.absolute()` retains the venv entry point, while `Path.resolve()` can collapse it to base CPython and lose dependency discovery. Validate existence and executable permission independently.
- Inventory patch guards, update/restart scripts and monitors that infer `.venv` ownership before a launcher-format migration. A standalone resolver probe proves only that adapter; integration into production consumers remains a separate implementation/test gate before cutover.
- Reconcile a launcher-drift abort before retrying: native source publication can replace a venv symlink with a regular shell forwarder to the same checkout. Reproduce it in scratch with the native publisher; do not call it an unauthorized concurrent action or weaken the exact-target/hash gate merely because `readlink -f` changed.
- For an MGS-owned Git/venv deployment updated exclusively by the controlled port workflow, declare the existing external update owner using the target's native `write_install_stamp.py --update-mechanism external`; preserve the actual commit/version and do not falsely label it Nix/Docker. This prevents native self-publication from competing with the MGS launcher owner. Validate the supported ownership contract, unchanged live launcher, dependency interpreter, guard, regressions and real canaries before retry. Include `install-stamp.json` in every deployment/restart snapshot and assert its reviewed hash before each agent; never disable a safety check or rely on an unrecognized wrapper shape to avoid publication.

### Cutover configuration and real-smoke refinements

- Apply pre-handoff boolean changes with the **currently running** runtime's native config CLI/writer. A candidate CLI can bump `_config_version` before the old gateway has been replaced, even when the only requested change is `sessions.auto_prune`. Compare complete parsed before/after mappings, preserve compatibility until handoff, and sync mirrors with the native atomic writer; treat schema metadata separately from operational settings. Use the serializer actually installed in that runtime rather than assuming PyYAML is present.
- A named-profile CLI may dispatch to its already running gateway rather than execute the candidate locally. Do not treat that as a pre-activation inference test of new code or bypass the ownership policy. Reject unsupported local-only options without changing global config; run real canaries after fresh PIDs prove the new owner. Require rc=0, an actual `honcho_profile` tool-use, a successful tool-result, and the exact final result text—not merely a marker echoed in input or logs.

## Safe staged dependencies and post-merge hooks

- For a PM-owned source launcher, probe the native committed generation, not a prebuilt `venv` merely found by the resolver. Request omitted platform extras explicitly (`all` need not include Discord). Preserve a deployed SDK pin through the PM plugin member's staged authoritative declaration: when `pyproject.toml` declares `project.dependencies`, a matching edit to `plugin.yaml` alone has no effect. Compare the selected interpreter's installed versions, plugin imports and the resolved lock; do not edit an already-selected generation or any live plugin to force a pin.

- Treat a green PM core/test install as distinct from operational plugin dependency readiness. PM refuses `--extra` combined with `--test-environment`; install the runtime extra first, then prepare `--test-environment=all,<required-extra>` separately. Copying a plugin or setting `plugins.enabled` alone does not admit its dependencies: use the native plugin admission transaction in the isolated home, then probe the actual runtime generation for Discord/Honcho SDK imports. Test and runtime generations can intentionally have different plugin closures; retest the affected surface when a required SDK becomes present, preserve the reviewed plugin pin, and never use a production profile or credentials for this preparation.

- Do not mutate the active production venv during the no-restart stage. Clone it to a versioned next-venv (prefer `cp -a --reflink=auto` when supported), then use `uv pip install --python <next>/bin/python -e '<repo>[active-extras]'` to upgrade the target while preserving optional packages already present. Avoid repeated `uv sync --extra ...` on that production candidate: extras omitted from a later sync can be uninstalled. Run the full guard/config checks with an overridable `PYBIN`. Swap/activate that venv only inside the separately authorized detached restart window.
- After copying a venv, inspect its console-script shebangs and activation scripts for references to the source runtime. Editable installation may relocate only the Hermes launcher. In the isolated copy only, replace the exact source-prefix with the candidate-prefix, preserve file modes and package versions, record before/after hashes, verify the source launchers unchanged, and exercise the deployed entrypoints plus SDK imports. An absent optional CLI extra is not a failed native SDK: classify applicability before installing anything.
- Before staging, fingerprint `HEAD`, porcelain status, tracked binary diff, cached diff, service PIDs, patch SHA, and target SHA. Abort on any drift.
- A Git post-merge hook may automatically run the MGS guard and apply the consolidated patch. Therefore, after `merge --ff-only`, inspect the guard log and run reverse-check before issuing a second explicit `git apply`. If the second apply returns nonzero because the patch is already present, do not replay or roll back blindly: verify target `HEAD`, patch reverse-check, expected status count, and byte identity against the reviewed port. Record the wrapper nonzero honestly while classifying the actual staged state from readback.
- Keep the pre-update stash by immutable commit hash; never pop it during staging. Prove it is a complete rollback artifact: require the third parent created by `stash push -u`, compare tracked and untracked path sets with the pre-port manifest, and hash every stashed file against that manifest. Rollback must avoid `git reset --hard` and preserve the stash until post-restart acceptance is complete.
- Treat `npm install-scripts approve --dry-run` as potentially mutating on npm 12: it can still add `allowScripts` entries to `package.json`. For read-only inspection, prefer `npm install-scripts ls --all --json`. If an approval dry-run is used, fingerprint Git status first and inspect `git diff -- package.json` immediately; restore any unintended write before accepting the staged surface.
- Classify blocked npm install scripts by deployed surface instead of treating every warning as a gateway blocker. Run actual import/version probes for the packages MGS uses, rerun Web/TUI builds and `npm audit`, and isolate Electron/node-pty native failures as desktop-only unless an active service imports them. Do not weaken npm script policy merely to make optional desktop modules load.
- Repeat the attribution and freeze gate immediately before activation: audit log → inventory → REPORT-INFRA → Git → session history. Require no uncommitted or in-flight concurrent profile/skill/runtime work. An authorized concurrent change is not an anomaly, but it invalidates the previous activation snapshot; extend the finalizer target set, rerun affected validation, and freeze new hashes before scheduling any restart.

## Verification output

Report separately:

- upstream delta from installed `HEAD`;
- newly arrived commits since the prior plan;
- commits since the latest public tag;
- local tracked/untracked counts;
- overlap files;
- patch guard artifact count versus updater-precheck coverage;
- broad baseline result, candidate module coverage, skips and historical-failure disposition;
- configuration checks, read-only credential status, real inference smokes and post-restart readiness as separate gates; a configured or refreshable grant is not proof of a successful model request;
- remaining gate before live staging.

A plan is not ready when either patch coverage or the broad baseline is unresolved.