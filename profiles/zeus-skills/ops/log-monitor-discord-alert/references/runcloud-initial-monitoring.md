# RunCloud monitoring: collection, quota and transport

Use for RunCloud connection, expected services, disk and backup-status monitoring. Resolve current targets, cadence, permissions and activation state from the canonical artifacts; this procedure is not an independent source of current production settings.

## 1. Freeze the current contract

1. Read `data/runcloud-alert-config.json`, `data/runcloud-alert-state.json`, the exact root cron entry and the matching runtime artifact in `data/infra-inventory.json`.
2. Reconcile the runner `scripts/monitor-runcloud.py`, watchdog `scripts/monitor-cron-stale-logs.sh`, schedule proof `data/runcloud-alert-schedule-validation.json` and activation receipt `data/runcloud-alert-activation.json`. Use the latest validated checkpoint/report to resolve superseded receipts.
3. Record configured hosts, expected services, health schedule, `backup_cadence_seconds`, `backup_max_age_hours`, timezone, stagger, locks and timeout. Treat memory/load, SSL, SSH-security checks and remote remediation as separate capabilities unless the active contract explicitly includes them.
4. Preserve an exact rollback copy of the affected script/config/scheduler before mutation. Restore only the approved scope, preserving unrelated concurrent changes; do not delete evidence or backups incidentally.

## 2. Budget the full workload before proposing capacity

1. Inventory API consumers across root/system cron, operational Hermes profiles, systemd and application schedulers. Separate recurring consumers from manual inventory/deployment helpers; code references alone do not prove scheduled use.
2. Parse retained monitor logs programmatically. Count emitted request attempts, successful collections and blocked collections separately. Do not equate attempts with provider-billed calls, claim exclusive account attribution, or label undated archives as one billing period.
3. Count connection, health and service requests per host; list pagination; snapshot-history requests per eligible backup; confirmation reads; and retries. A small health cadence can hide a much larger per-backup fan-out.
4. Calculate a full billing-period projection with tools, including a long-month case and headroom for retries, inventory growth and other consumers. Label it a nominal projection, not measured consumption.
5. Compare source choices before recommending a paid add-on or reduced freshness. Present the exact new intervals and detection impact before changing cadence. Distinguish checking backup status from executing backups; reducing the former must not change the latter.

## 3. Handle quota exhaustion without hammering the provider

1. On HTTP 429, inspect the bounded response body and rate-limit headers. The exact message `Monthly API quota limit exceeded.` identifies a monthly block, not a server outage.
2. Stop the entire API collection after the first 429. Do not retry each remaining host or backup endpoint against an account-wide exhausted allowance.
3. Persist only known fields in the existing locked `api_control` state: kind, observation time, HTTP status, quota limit/remaining and retry deadline. Never persist arbitrary response bodies or credential values.
4. Honor the later valid `Retry-After` and `X-RateLimit-Reset`. Parse `Retry-After` as seconds or an HTTP date; reject non-finite and out-of-range timestamps. Do not truncate a monthly wait to a short retry sleep. Without valid headers, the current implementation uses a bounded daily monthly-quota probe or a short transient-rate-limit backoff; test the actual constants before changing them.
5. Before retrieving the RunCloud credential, check persistent cooldown. Blocked cycles must skip both RunCloud API calls and its 1Password lookup while keeping cron and Discord outbox processing operational.
6. Preserve unknown host/backup observations, existing incidents, the last successful backup-check timestamp and pending deliveries. Neither a fresh log nor a deferred cycle proves provider recovery.
7. Allow a fresh probe after the deadline. Clear cooldown only after a real successful API response; announce monitoring recovery only after a complete valid collection. A controlled recovery fixture does not prove that the live provider has recovered.
8. When answering a reset-date question, convert the persisted provider timestamp with timezone-aware tools. Attribute it to the API headers; do not present it as a confirmed billing renewal date without account-level evidence.

## 4. Change cadence end to end

1. Apply `context/cron-scheduling-policy.md`: inventory every scheduler, normalize timezones, expand eight civil dates, classify continuous/dense baselines, inspect resources/durations and require zero non-baseline operational conflicts.
2. Choose the least-contended compatible minute, preserving approved cadence and any deterministic stagger. Historical overlap exceptions are not automatically applicable to a new schedule.
3. Check that the collector actually reads `backup_cadence_seconds`; changing JSON alone does nothing when the implementation hardcodes an interval. Reject invalid interval types/values and test just-before, exact-boundary and explicit-force behavior.
4. Update the stale-log watchdog in the same change. Its tolerance must match the new health interval plus a stated grace period, rather than inheriting a permissive daily fallback.
5. Back up the live crontab, construct a candidate with only the authorized entry/comment changes, inspect its diff and use native `crontab -n` syntax validation before applying. If a preflight fails to open an existing long-path candidate, prove that the live crontab is unchanged and retry with a short relative filename and `cwd` inside protected profile scratch.
6. Apply only if the frozen live crontab still matches. Require exact readback of schedule, enabled runner, timezone, lock, stagger, timeout and delivery target; rerun the global collision audit afterward.
7. Preserve financial schedules and actual backup jobs. Retain superseded configuration/exception evidence and update current inventory and institutional pointers instead of leaving two active cadence descriptions.

## 5. Evaluate a hybrid SSH/API design before requesting new access

This section is a read-only readiness procedure and rollout acceptance contract, not evidence that an SSH collector is already deployed.

1. Inspect the current consumer's code to establish whether it uses provider HTTPS calls, direct SSH, or both. A developer's screenshot is a proposal/setup claim; a stored key is not proof that the agent uses it.
2. Resolve the exact authorized host/login items through `scripts/mgs-op-with-service-account.sh`. Filter item metadata before output, and keep credential values in memory. Do not ask Rodolfo to generate or paste credentials before checking whether existing authorized access already supports discovery.
3. Run a bounded read-only probe on each configured host. Preserve `StrictHostKeyChecking=yes` and the canonical pinned known-hosts file. With an existing password-based helper, pass the password through an inherited pipe to `sshpass -d`, not argv, logs or a plaintext temporary file. Do not weaken host verification or create an access path to make a probe pass.
4. Collect only readiness evidence: actual user/home, readability of disk and service state, installed unit names, and `authorized_keys` existence/mode/entry count/hash. Never print key material. Map provider service aliases to real guest units; an installed PHP version or template unit is not automatically an expected running service.
5. Separate predicates: guest service state, disk and local logs can be read without the RunCloud API; provider connection state and managed backup completion/storage records may still require it. A local backup file does not prove successful offsite delivery. Preserve these distinctions in alerts.
6. If a dedicated production key is needed, freeze a separate credential-installation proposal: exact hosts/users, dedicated monitor identity, private-key storage, allowed read-only operations, public-key additions and preserved existing access. Do not reuse a developer's identity or an unrelated narrowly scoped key by implication; RSA is an option, not the definition of SSH access.
7. Keep discovery separate from the production credential gate. For an owner asking what they must do, explain the verified readiness and request only the exact remaining confirmation; do not delegate agent-owned setup steps to them.
8. Before claiming restricted access is active, require successful allowed probes and rejection of arbitrary commands, shell/PTY and forwarding as applicable to the approved design. Do not silently fall back to a broader privileged credential when a restricted command is denied. These are acceptance requirements, not permission to install unconfirmed keys or alter SSH/firewall policy.
9. Cut over only after the collector, credential path and failure semantics are tested. Preserve the approved hosts, intervals, locks, outbox and provider-only backup checks unless separately changed. Keep SSH authentication/connection failure distinct from evidence that a target service is stopped.

### Restricted SSH implementation invariants

- The deployed transport uses `scripts/mgs_runcloud_ssh.py`, the exact forced-command collector `scripts/runcloud-ssh-readonly.py` installed under the authorized user's `.ssh`, and `restrict,command=...` public-key options. Resolve the current item ID, hosts and unit maps from config and the activation receipt; never infer them from this reference.
- Load the private identity through native `op read` with `ssh-format=openssh` into memory only. Use a mode0600 anonymous memfd addressed as `/proc/<live-parent-pid>/fd/<fd>` while SSH runs: OpenSSH closes inherited descriptors, so `/proc/self/fd/<fd>` can disappear in the child. Close the descriptor afterward. Set `IdentityFile=none` plus the explicit identity, `IdentityAgent=none`, public-key-only BatchMode and pinned host keys, so an inaccessible identity cannot fall back to unrelated default keys or passwords. Prove this path with real SSH, not only a mocked runner.
- The forced command must accept only exact `mgs-health-v1`, reject arbitrary commands/shell/PTY, disable forwarding through the key's restriction, and return bounded fixed-schema read-only data. Map provider aliases to actual guest units and validate sample freshness/schema. A transport/authentication failure is unknown health, not proof that the host or a service stopped.
- In hybrid mode, run SSH health independently of `api_control`; apply API cooldown only to provider backup/status requests. Skip provider host endpoints and skip its credential lookup when blocked or when the daily backup check is not due. Do not close the API incident because SSH succeeds, or translate SSH reachability into a RunCloud-agent-connected predicate.
- Keep `tests/test_runcloud_ssh.py` in the acceptance gate alongside the three original suites. Require real allowed probes and rejection of arbitrary command, injection, shell, PTY and forwarding on every target before cutover. Retain original authorized-key bytes and existing access; do not delete retained key backups or failed artifacts incidentally.

## 6. Preserve collection and delivery semantics

- Obtain app-to-server bindings from projected `/webapps` objects; never persist deployment/pull keys or raw webapp objects. Alert backups by numeric ID without private domain labels.
- Treat provider online/agent-connected flags as provider predicates, not proof of public website behavior. Independently validate public availability when required.
- Confirm critical provider observations with another GET when quota permits. Warnings require consecutive observations; unavailable observations break candidate streaks and never resolve a published incident.
- An older failed backup superseded by a completed snapshot is historical, not an active failure. Preserve explicit timestamp interpretation and the configured age tolerance; a completed snapshot is not a restore test.
- Persist outbox intent before POST and returned message ID before GET. After accepted delivery retry GET only. Reconcile ambiguous POST outcomes by the unique footer/nonce instead of reposting blindly; cancel unsent rejected alerts only when fresh evidence invalidates them.
- Deliver with the existing Zeus bot, without a recurring webhook-secret lookup. Require exact Discord GET for actual messages; do not publish fake incidents as smoke tests.
- Verify the live log-rotation configuration and retained history. Exercise a scratch fixture for rotation; shortening retention or deleting logs is a separate operation.

## Periodic agent-version review

- Compare `dpkg-query` installed version with `apt-cache policy runcloud-agent` after a successful fresh `apt-get -o APT::Update::Error-Mode=any update`; confirm the exact server API `agentVersion`, `online` and `connected` separately. Store full package-policy evidence but print only installed/candidate/repository and health.
- Inspect `runcloud-upgrade.timer` and its service before claiming automatic updates are active. A static inactive timer with `OnActiveSec` is an on-demand updater, not a recurring verified automatic schedule.
- Use a profile-local relative wrapper filename for `cronjob_manage.script`; the live scheduler may reject an absolute repository path even when the exposed schema describes absolute support. Keep the actual tested implementation in the canonical repository and make the wrapper execute that exact path.
- For an interval of 15 calendar days at a collision-audited local minute, a daily no-agent dispatcher may use a durable due-date gate before any vault/SSH/API work; advance the due date by 15 days only after complete validated collection. Retain failed predicates and independent host successes; bounded recovery must stop blind attempts and expose a precise blocker.
- FullTech permission to request updates does not waive the Critical Subset: this package owns `/etc/systemd/system` and `/usr/share/doc` paths. Schedule/perform read-only review under delegated authority, but freeze any discovered exact update and obtain Rodolfo's critical confirmation before installation; never substitute a broad vendor `apt upgrade` for the requested agent-only scope.
- Authoritative vendor recipe: `https://runcloud.io/docs/how-to-update-runcloud-agent-manually`. A missing generic documentation URL should be replaced through search with the exact supported page, not treated as unavailable vendor guidance.

## Public website and server-reachability coverage

- Keep guest/provider health separate from public HTTPS. Reuse `scripts/monitor-mattei-uptime.py` and its explicit `data/mattei-uptime-config.json` contract for the infra-dev panel; never describe RunCloud agent connection or an open TCP port as proof that an entire site renders correctly.
- Discover bindings from the loaded `nginx-rc -T` configuration and recursively resolve its included main/root snippets. A domain file can contain only the ACME challenge root while its real `/home/.../webapps/...` root is included elsewhere. Collect only projected fields after a positive corporate scope filter; do not export raw global Nginx output.
- Count unique public hostnames separately from server bindings. The same hostname may be configured on more than one server; configuration presence does not establish which origin public DNS currently selects. Preserve that distinction in the panel and totals.
- Recheck the current corporate catalog and origin binding at every scope change; the authorized technical channel does not grant permission to list private or non-MGS projects hosted alongside MGS. Never widen the catalog from possession of a hosting credential.
- Classify DNS, TLS, timeout, application/HTTP failure, slow response and WAF challenge separately; retry an initial failure safely and compare explicit configured origins without disabling TLS verification. Challenge/403 is not proof of an offline host; failure of TCP 22/80/443 from one probe is not proof that the machine is powered off.
- Choose a collision-audited schedule from live global inventory rather than silently forcing a dense default. State the actual detection interval and single-probe limitations, preserve independent locks/timeouts, and enroll the new log in the stale watchdog with a cadence-specific tolerance.
- Verify panel POST/PATCH by exact GET, preserve accepted message IDs before readback, reconcile ambiguous delivery by nonce/footer and never repost blindly. Test classification, transient recovery, origin fallback, persistent incident dedupe, ambiguous POST and accepted-POST/failed-GET recovery with isolated mocks, not fake public incidents.
- When an authorized operator explicitly changes the public monitor to a one-minute infrastructure baseline, preserve the exact site/server scope, replace the existing cron instead of adding a second writer, and keep independent locks and deterministic stagger. Inventory eight civil dates and disclose unavoidable minute coincidences; never label a dense schedule collision-free. Change the panel cadence from config and the stale watchdog together; verify at least two native successive ticks and exact panel GET. Measure the real full collection: the existing 300s timeout and non-overlap lock mean a prolonged incident can extend the effective interval, so a one-minute launch schedule is not a guaranteed maximum outage-detection SLA.

## On-demand backup coverage and recurrence audit

- For a request to identify sites without backups, start from authorized site-to-webapp bindings, not from the monitor's active-job list. Reconcile complete paginated RunCloud webapp/domain and per-server backup results by `webApplicationId`; preserve inactive/archived matches, distinguish missing link from no active schedule, and count domains separately from jobs. Project only positively scoped domains and non-secret fields; an unverified alias or host is neither approved scope nor evidence of missing backup. A separate database dump, manual archive, or hosting snapshot is not proof of a RunCloud job for the webapp.
- Inspect the dated snapshot history for each in-scope job, compare completion intervals to the configured cadence, and report the actual visible window and counts. A current `active` job is not a completed backup; an empty `FAILED` set does not prove a longer failure-free history. Use retained monitor receipts or approved Backup Activity Logs for corroboration, identifying where checks are aggregate, incomplete, or limited to the latest snapshot. Re-read missing-job findings before reporting. An on-demand audit is read-only and does not enable schedules or alter the monitor.

## 7. Test and close

1. Exercise the deployed interpreter with `tests/test_monitor_runcloud.py`, `tests/test_runcloud_quota.py` and `tests/test_runcloud_cadence.py` before promotion. Run new regressions against the old implementation first, then rerun all relevant suites on the candidate and deployed files.
2. Cover monthly versus transient 429, finite/date-based deadlines, persistent cooldown across processes, zero API/credential calls while blocked, unknown-state preservation, configured backup intervals, watchdog tolerance and delivery deduplication/readback.
3. Run `--dry-run` and prove production state is unchanged. Exercise the exact installed command, including its lock, stagger, timeout and log redirection; inspect resulting state as well as exit status. A deliberate nonzero status while quota is unavailable is not a failed containment fix or successful collection.
4. Distinguish manual execution of the installed command, native scheduler readback and an actually observed future scheduler tick. Never report one as the other or create an extra production job just to simulate scheduling evidence.
5. Reconcile inventory, canonical configuration, schedule validation, checkpoint, procedural learning and REPORT-INFRA. Report deployment success separately from any provider block; name an owner decision only when one truly remains.
