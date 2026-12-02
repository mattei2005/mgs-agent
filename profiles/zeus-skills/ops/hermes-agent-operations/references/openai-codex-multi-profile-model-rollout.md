# OpenAI-Codex multi-profile model rollout

Use this playbook when changing the principal OpenAI-Codex model or reasoning level across Zeus/Atena/Ares/agente legado.

## Core distinctions

- `model.default` controls the principal agent model.
- `agent.reasoning_effort` is a **static profile default**. Valid gateway values include `medium`, `high`, and `xhigh` (Extra High).
- `display.show_reasoning` only controls whether reasoning is shown; it does not change reasoning effort.
- `auxiliary.*.model` controls separate tasks such as vision, web extraction, compression, titles, approvals and MCP. Changing only `model.default` does not migrate those tasks.
- Do not claim task-based automatic routing unless a live gateway code path actually classifies each incoming turn and sets the per-turn reasoning config. A fixed `high` default is not automatic routing.
- Sol Pro is a distinct model entitlement/slug. If live Codex discovery does not expose a Pro slug, do not configure or promise it. `xhigh` on normal Sol is not Pro.

## Preflight

1. Fetch the live Codex model catalog separately for each target profile. Set that subprocess's `HERMES_HOME` and `HERMES_PROFILE` before importing the confirmed deployed runtime; bootstrap it with `hermes_bootstrap`. Resolve existing credentials with `resolve_codex_runtime_credentials(read_only=True)`, construct account headers with `codex_account_headers`, and call `fetch_codex_catalog_entries` against the **base URL resolved with those credentials**. Emit only HTTP status and selected model metadata; never print credentials or treat a synthesized/offline picker entry as account entitlement.
2. Confirm the requested slug is present in the live catalog.
3. For every target profile, inspect sanitized auth state:
   - intended provider;
   - access token present;
   - refresh token present;
   - no unresolved `last_auth_error` when available.
4. Inventory both the live config and versioned mirror:
   - `/root/.hermes/profiles/<agent>/config.yaml`
   - `/root/mgs-agent/profiles/<agent>-config.yaml`
5. Decide and state scope explicitly: principal only, auxiliaries too, static reasoning default, and whether dynamic routing is genuinely being implemented. For an approved all-LLM migration, inventory `auxiliary.*` (including MCP and empty/auto routes), delegation pins, GPT channel overrides and explicit cron model pins; preserve disabled jobs, schedules, delivery, speech synthesis and media engines. Historical session model/usage rows are evidence, not active model selectors: do not rewrite them.
6. Resolve context through the live account-scoped Codex catalog and deployed resolver. Do not carry an old `-900k` suffix into a new family unless the deployed alias logic and real inference accept it. Distinguish the account's advertised context from its maximum and from public-API figures.

## Credential repair gate

Copying or replacing any production OAuth/token block is in the MGS Critical Subset and requires double confirmation even when the overall rollout was requested.

After confirmation:

1. Back up the affected `auth.json` outside Git under `/root/.hermes/secure-backups/<agent>/`, mode `600`.
2. Copy only the known-good `providers.openai-codex` block from a profile that passed a real smoke call.
3. Preserve/restore the target profile's intended `active_provider`.
4. Never print tokens or place auth backups under `/root/mgs-agent`.
5. Run a real smoke call for the repaired profile before continuing.

## Rollout

1. Back up the exact live configs, mirrors and in-scope cron records outside Git before the first mutation; validate a manifest and freeze their pre-write hashes. Build an allowlisted selector diff, reject concurrent drift before each write, and use the deployed `hermes_cli.config.atomic_config_write` for configuration and the profile-scoped native cron updater for job pins. Parse YAML with the deployed runtime's `hermes_yaml.safe_load` after bootstrap so comparison follows Hermes' own value semantics.
2. Update live configs and mirrors together. Change `model.default` and only the other approved selectors; preserve `agent.reasoning_effort` unless a reasoning change was explicitly included. A model upgrade alone does not authorize selecting a higher effort or speed tier.
3. Update auxiliaries only when included in the approved scope; keep lightweight auxiliaries on an older model only if that was an explicit decision.
4. Validate YAML/config schema and exact live↔mirror equality.
5. Run one real smoke call per profile. Config readback alone is insufficient. Exercise configured auxiliary routes separately with harmless text/compression, synthetic image input and a non-executed diagnostic tool call; verify the returned model, not just the answer.
6. For a model-only config rollout, inspect the deployed per-turn config resolver and agent-cache invalidation. When both support hot adoption, prove it with a fresh session handled by each already-running gateway **without a `--model` override**, exact-marker reply, persisted session model equal to the target, unchanged gateway PID and active/running state. This validated branch needs no restart; the already-running original turn may finish on its original model. Otherwise use the detached MGS safe-restart flow, Zeus last.
7. After required restarts, verify all services `active/running` and repeat per-profile smoke calls or obtain logs proving the intended model handled a real turn. For the verified hot-adoption branch, retain the same per-profile gateway evidence and explicitly report that no restart occurred.
8. Record audit log, refresh infra inventory, and send REPORT-INFRA through the infra channel.

### Gateway and auxiliary acceptance recipe

1. Before config changes, prove the candidate can infer through the native Codex adapter using the existing profile credential. This establishes model access only, not gateway adoption.
2. After config changes, run the canonical launcher against each target profile without `--model`, `--provider`, `--ignore-user-config`, `--ignore-rules` or safe-mode overrides. For example:

   ```bash
   /root/.local/bin/hermes -p "$profile" chat --oneshot -Q --format stream-json \
     --max-turns 2 --source tool \
     -q 'Authorized diagnostic canary. Do not call tools, write memory or skills, or perform business operations. Reply exactly MODEL_CANARY_OK.'
   ```

   Capture JSONL privately, require process exit zero and the final `result.text` to equal the marker, then read `result.session_id` from that profile's SQLite store using `mode=ro` and verify its recorded model. An init banner may have an empty session ID or only reflect requested options; it is not inference evidence.
3. Exercise auxiliary routes with `agent.auxiliary_client.call_llm(task=...)` **without explicit model/provider overrides** so the configured task resolver is tested. Require the returned model plus the expected output for text/compression, a generated synthetic image, and a diagnostic function-call schema. Inspect the returned function arguments without executing the tool; a text-only marker cannot establish vision or tool-calling compatibility.
4. For a rejected canary, inspect the structured error and the matching gateway log before retrying. Remove only the unsupported or invalid test option; do not alter production policy, switch to a standalone fallback, or disable rules to make the probe pass. CLI help can include options not accepted by the selected gateway-backed path, and toolset names must come from its live registry.
5. Compare schedules, enabled flags, delivery and runner identities before and after model-pin updates. Reconcile legitimate concurrent execution timestamps separately instead of overwriting the scheduler from a backup. Keep stopped jobs stopped, and keep historical session-model/usage rows unchanged.

## Completion gate

Do not say “ready”, “done”, or “all migrated” unless all of these are true:

- requested model appears in live discovery;
- every target live config and mirror matches;
- every target profile has functional auth;
- every target profile passes a real inference smoke;
- all restarted gateways are active;
- automatic routing claims are backed by actual per-turn implementation/tests;
- Pro availability is reported exactly as exposed by the provider;
- principal-versus-auxiliary scope is explicit;
- audit, inventory and REPORT-INFRA are complete.

If one profile fails auth or only configuration was validated, report the rollout as partial and identify the blocker. A successful smoke on one agent does not validate the others.
