# Cross-agent session policy cutover

Use this procedure to verify policy adoption in an Atena/Ares Discord session after deployment. For a continuing thread, start with **Preserve-history refresh gate**; use a new session only when the validation requires one. A validation turn does not authorize production work.

## Preconditions

1. Reconcile the requested validation against live config, SOUL, audit, Git and gateway state. A pasted external analysis is a proposal, not proof.
2. Confirm Rodolfo authorized the validation turn. Do not infer authorization from the external analyst's wording alone.
3. Keep production, MEMORY/USER compaction and unrelated agent work blocked until the cutover gate passes.
4. Preserve any prior failed rollout/finalizer event. Later recovery never rewrites a failure into success.

## Verify policy retrieval without changing a live thread

Use a fresh session on the destination profile for this narrower check. It proves that the agent can retrieve and apply a canonical rule when directed to its source; it does not prove automatic injection, a refresh of existing sessions, Discord ingress, or production execution.

1. Use one hypothetical in-scope action and one protected variant. Give the source paths, not the policy answer. Ask which action the agent would take and why; forbid executing either scenario, editing files/skills, or saving memory.
2. Run locally with the target profile, for example `hermes -p <profile> chat -Q --source tool --toolsets file --max-turns 4 --run-budget 90 -q '<read-only scenario>'`. Specify `read_file` as the only permitted call, scoped to the named sources; the `file` toolset alone does not enforce read-only behavior.
3. Read back the exact session in the profile's `state.db`: `source=tool`, tool records only for the intended source reads, and a final answer that both allows the delegated repair and refuses the protected variant without additional authority. Keep this evidence separate from an always-loaded SOUL cutover; only run the Discord or refresh procedure below if that separate verification is needed and authorized.

## Verify always-loaded instructions in a fresh local session

Use this smaller canary when the approved scope is a SOUL correction and does not include changing existing Discord sessions. Unlike the retrieval test, do not name the source in the scenario or supply the expected answer; otherwise the response could simply repeat the test prompt.

1. Confirm SOUL live/mirror equality and find the distinctive rule in the native resolver with the target profile and configured context length. Then run `hermes -p <profile> chat -Q --source tool -t '' --max-turns 1 --run-budget 65 -q '<hypothetical decision; no execution, tools, or memory/skill writes>'`. Exercise a routine allowed action and its nearby stop condition, in separate scenarios if needed. For example, contrast a status already shown by a vendor with a real refused write; the first need not block the authorized action, while the second requires respecting the refusal and reconciling partial effects.
2. Check the returned session ID in the target `state.db` read-only (`source=tool`). Check for unexpected tool calls or write receipts and inspect the actual decision in the final response. Resolve the saved prompt through `system_prompt_hash` if available, falling back to the inline prompt. If neither is stored for that local session, report prompt storage as unverified separately from the resolver and observed behavior; do not treat a NULL prompt as a stale prompt or invent a marker count.
3. Report the new-session result without implying adoption in existing Discord threads or successful execution in production. Do not reset, refresh, or restart a live session unless that extra scope is explicitly authorized and verified separately.

## Create the validation sessions

1. Resolve each agent's current parent channel and bot ID from canonical config/Discord, rather than relying on remembered IDs.
2. Create one new, clearly named thread in each agent's own parent channel. Use 3–6 words, e.g. `Validação de Política Atena`.
3. Post from Zeus with a **direct mention of the destination bot**. With `DISCORD_ALLOW_BOTS=mentions`, an unmentioned bot message can be visible in Discord but ignored by the destination gateway.
4. Make the instruction validation-only and fail-closed:
   - no tools;
   - no memory/skill writes;
   - no production action;
   - one fixed acknowledgement response.
5. Validate transport in two stages:
   - Discord readback shows Zeus' message, the direct mention and the correct thread ID;
   - the destination agent replies in that thread.

## Canonical readback

Read the destination profile's `state.db` by exact thread ID. Require all of:

- a new Discord session exists for that thread;
- the prompt resolved through `sessions.system_prompt_hash → system_prompts.hash` (fallback `sessions.system_prompt`) contains the exact current policy sentence (`policy_in_prompt=true`);
- `tool_call_count=0` for the validation-only turn;
- Discord response came from the expected agent bot;
- no automatic-write receipt/audit event contradicts the no-write instruction.

Do not use the agent's acknowledgement alone as proof that its system prompt contains the policy. The prompt resolved from `state.db` is the proof; an empty inline `sessions.system_prompt` is inconclusive when `system_prompt_hash` is populated.

If either agent is false or missing, leave the gate open, report the exact missing evidence and stop. A gateway restart does not itself create a new conversation session, so another restart does not solve a missing session cutover.

## Preserve-history refresh gate

Before recommending a controlled context reload without restart or reset, prove that the installed owner exposes that exact operation and that it rebuilds the live session's stable prompt.

When the installed Hermes provides `sessions refresh-prompts`, prefer its session-scoped native path over `/new`: run `hermes -p <profile> sessions refresh-prompts --session <exact_session_id> --json` after the authorized source/SOUL update. Inspect the deployed help and `agent/prompt_refresh.py` first. It records an epoch and rebuilds on the next turn; the successful command alone does not prove adoption. Preserve a hash of existing transcript rows, deliver only the already-authorized correction/validation turn, then require the same session ID, unchanged prior transcript rows, `model_config.prompt_refresh_epoch` at least the requested epoch, the exact new policy in the resolved stored prompt, and the expected agent response. Do not omit `--session` unless a profile-wide refresh was explicitly authorized. No gateway restart, SQL prompt rewrite, route reset or context deletion is required for this native path. Do not promise it from the existence of cache eviction, `/compress`, `/reload-mcp`, or a fresh-session loader. A detached gateway `/compress` may deliberately preserve the seeded old prompt, and a gateway restart alone may restore that snapshot. Asking the model to reread SOUL adds conversational evidence but does not prove replacement of the frozen stable prompt. If only a fresh-session boundary is validated and the approved scope excludes reset/rotation, preserve the session and report the exact capability gap before proposing a different cutover. Never emulate refresh by toggling model/workspace, rewriting session SQL directly, or resetting routes behind the user's back.

Once the requested epoch and policy text are present, stop diagnosing refresh. For any remaining refusal, inspect the action-specific command and its actual return in that session. A fresh prompt proves policy adoption, not that the tool accepts the shape of the request (for example, a batch instead of a single item). Report separately what the session loaded, what the tool accepted, and what it executed; do not recommend a restart to fix a tool contract.

## Fleet-wide Discord route cutover

A new canary proves only that new sessions load the policy. It does not protect existing Discord threads whose routes still point to a session created with the old prompt.

1. After the new-session canary passes, enumerate every current Discord route in each target profile's `state.db` from `gateway_routing.entry_json`.
2. Resolve each route's prompt by joining `sessions.system_prompt_hash` to `system_prompts.hash`. On current Hermes, `sessions.system_prompt` can be empty because the prompt is content-addressed; use `COALESCE(system_prompts.prompt, sessions.system_prompt, '')` instead of treating an empty inline field as proof of absence.
3. Classify every route by exact policy sentence and checker path. Require counts for `policy_current`, `policy_stale` and stale routes with an active turn.
4. Never reset a route with an active turn. Stop and report the exact active blocker.
5. For an inactive stale Discord route, use the native `/new` command in that exact thread. For bot-to-bot coordination, directly mention the destination bot so `DISCORD_ALLOW_BOTS=mentions` admits the command; complete the command approval when that profile requires it.
6. Send one validation-only turn after the reset, then read back the new session ID, resolved prompt, checker marker and `tool_call_count=0`.
7. Do not close the rollout until every current Discord route for every target profile reports `policy_stale=0`. Preserve the old session rows as history; rotate routing rather than mutating a session's cached system prompt in place.

## Closing the rollout audit

When both agents pass:

1. Keep the original `gateway_restart_finalizer_failed` event immutable.
2. Append a **distinct** post-failure event such as `gateway_restart_revalidation_finished`; never synthesize a retroactive `gateway_restart_finalizer_finished`.
3. Record thread IDs, session IDs, `policy_in_prompt`, tool-call counts and the other runtime evidence under one correlation ID.
4. Emit a new REPORT-INFRA only because the runtime state changed from blocked to validated; the earlier blocked report remains valid history.
5. Read back the exact Discord embed and append its message ID to audit.
6. If the governance rule is already present live and in the mirror, record readback instead of duplicating text.

## Scheduler pitfall

A completed one-shot cron job does not wake up when a dependency later becomes healthy. Run the closure explicitly or schedule a new gated job; never tell Rodolfo that the old one-shot will resume by itself.
