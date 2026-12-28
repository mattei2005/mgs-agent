---
name: google-drive-agent-automation
description: "Use when operating MGS Google Workspace or Search Console."
version: 1.0.2
author: Zeus MGS
license: Proprietary
tags: [google-drive, google-sheets, search-console, service-account, shared-drive, quota, ares, automation, ops]
related_skills: [discord-ops, hermes-agent-operations]
metadata:
  hermes:
    tags: [google-drive, google-sheets, search-console, service-account, shared-drive, quota, ares, automation, ops]
    related_skills: [discord-ops, hermes-agent-operations]
---

# Google Drive Agent Automation

## When to Use

Load this skill for MGS Drive, Sheets, Shared Drive or Search Console access, API enablement, permissions, automation, diagnostics, batch writes and identity cutovers.

## Scope

Use this skill for MGS Google Workspace and Search Console automation, diagnostics, inventory, batch operations, canaries and access repair across Zeus, Atena and Ares. Drive/Sheets remain its primary surface; Search Console uses the same canonical Service Account and fail-closed identity rules.

## Canonical production identity

```text
Google Cloud project       mgs-core-prod
Service Account            mgsagent@mgs-core-prod.iam.gserviceaccount.com
1Password item             Google Service Account - MGS Agent
Canonical Shared Drive     MGS-AGENTS / 0AEwt4Ye690ocUk9PVA
Runtime auth mode          service_account
Personal user auth         permanently retired; never a fallback
Shared helper              /root/mgs-agent/scripts/mgs_google_workspace_auth.py
Watchdog                   /root/mgs-agent/scripts/monitor-drive-auth-unified.py
```

MGS production must fail closed if the Service Account is unavailable. Never create, restore, reauthorize or select a personal Google token, local client-secret file, refresh-token file, browser session, or alternate 1Password item as a compatibility path. A future architecture change requires Rodolfo's explicit Critical Subset authorization and a new isolated design; it must not revive retired artifacts.

## Destination rules

```text
Use case                                      Required destination
--------------------------------------------  ---------------------------------------------
New automated file upload or native Sheet      Approved MGS-AGENTS staging; resolve final backend
Existing operational Sheet in My Drive        Keep ID; share current file with canonical SA
Sheet with Forms/IMPORTRANGE/ID dependencies   Keep location unless migration is proven safe
Ares creative upload                           SA writes approved staging; owner lane delivers permanent archive
Service Account cannot access existing Sheet   Add canonical SA as Editor; do not change auth
```

A Service Account may edit an existing My Drive Sheet that was explicitly shared with it. For new native Sheets, use Drive `files.create` with the approved Shared Drive parent rather than creating in personal storage and trying to move it later. See `references/service-account-my-drive-quota.md` for the bounded create-and-resume recipe.

For storage-capacity or migration questions, classify the actual Drive with read-only metadata first, then distinguish access to existing files from creation of new files and storage ownership. Do not infer the Workspace edition from a displayed user/folder limit, or treat sharing a folder as transferring its storage charge. Compare expanding the existing Workspace storage before proposing a migration or authentication redesign; retrieve current official pricing and label account-specific eligibility as unverified until checked. Use `references/service-account-my-drive-quota.md` for the diagnosis sequence, capacity comparison and concise explanation.

## Cross-account cloud connector gates

For an explicitly approved owner-account connector, preserve the canonical SA for agents and keep the separate owner execution bounded to the approved account and roots. Keep steady-state processing in the cloud; do not introduce an operator computer or per-file approvals into an authorized unattended workflow. When Rodolfo asks to finish the automation and notify him only at completion, execute the remaining acceptance gates rather than repeatedly returning plans or partial-progress summaries. Interrupt only for a real decision/security gate; once owner setup and cloud execution are verified, do not ask him to repeat Google clicks merely to prove another internal layer.

### Whole-Drive completion preflight

Before a long whole-Drive migration:

1. Recover one completion ledger covering historical bytes, backups, controls, stock/shortcuts, active consumers, source retirement and the exact intake exception. Keep byte-copy completion distinct from final-layout completion.
2. Preflight the final topology before bulk execution: inspect compiled parent/owner pins, intake-folder inheritance, private backup ACLs and consumer resolution. Surface any genuinely new sharing/credential/destructive gate early, not after hours of copying; broad migration approval does not override an explicit exclusion.
3. Keep independent authorized transfers progressing while a separate decision is pending. Ask once for the precise missing scope, preserve already-approved work, and never turn an internal validator failure into another owner-setup request.
4. Prioritize the next unproven delivery gate. Bound investigation to a reproduced failure or concrete dependency; do not let speculative redesign, repeated context reads or documentation replace real execution and readback.
5. Before reporting, join each frozen manifest's unique source IDs to verified evidence, consume or safely quiesce supervised bursts, and state any unresolved gate separately. Keep historical media, controls, managed backups, unclassified legacy backups and the moved object graph as separate counts; these sets can overlap and must not be added into an invented grand total. Do not call the whole migration complete from a green monitor, a test count or one finished data class.
6. After observing scheduled operation, refresh the live retention preview and verified disposition journal before sealing final counts. A scheduled backup can create a newly eligible version during observation; reconcile it under the existing authorized policy rather than replaying migration, reusing an earlier zero-candidate preview or asking again for unchanged authority. Keep unapproved legacy classes excluded. Use the rolling-retention closure recipe in `references/private-vps-owner-connector.md`.
7. Close with one concise inline result: the requested access/layout outcome first, verified totals by class, retention versus preservation, real consumer/scheduled validation, and any exact remaining owner action—or explicitly none. Do not send raw execution traces, attachments or another progress plan in place of the completed result.

### Connector acceptance gates

1. Inspect the actual project manifest before the first owner run. Declare the scopes needed by dynamically loaded code explicitly and check them before executing the worker; automatic scope inference cannot see remote code.
2. Bind both publishers with Google-native `permissionId` values derived from trusted API identity/ownership metadata. Require exact pinned IDs, preserve leading zeros, and reject contradictory visible emails. An omitted cross-account email is not proof of an unauthorized publisher, but email/display name alone is not sufficient proof either.
3. Run one frozen canary, independently verify its receipt and source/copy bytes through the SA, and publish/read back its ACK before installing a timer. Preserve primary IDs and keep deletion disabled.
4. Verify recurrence with two fresh scheduled heartbeats from the same trigger, expected code hash and native publisher. Record configured cadence separately from observed elapsed time; tolerate dispatch jitter rather than demand exact timestamp equality.
5. Report the acceptance layer actually proven. A running timer does not prove recurring SA reconciliation, agent intake, consumer read cutover or cleanup. Distinguish a real isolated technical E2E from the first real production upload; when none is pending, retain first-upload acceptance as Zeus's internal monitoring duty rather than asking Rodolfo to manufacture an upload. Empty work after a verified canary is normal; `status:ok` with nonempty `blocked` is not operation success. For rotating or bounded reconciliation, compare `jobs_scanned` with `jobs_total` and revisit the exact previously blocked job IDs; a later green slice does not close incidents outside that slice. Report unresolved incidents separately from current scheduler health.
6. Separate automatic archiving from automatic quota release. Copy-only success does not free source storage. Keep proposed retention/deletion limits explicitly inactive until the required confirmation and retirement-aware implementation are validated; report the precise remaining gate instead of calling the whole storage objective complete.
7. Diagnose recurring runtime pauses before repeating a wait instruction: distinguish the code's budget, Google's trigger-runtime quota and Drive API request quotas; inspect both schedulers and the worker's admission/accounting order. When Rodolfo explicitly requests the official maximum, implement that ceiling for the verified executing account class instead of re-proposing the lower internal cap or asking again for the same non-critical change. Preserve real usage and account identity, and do not promise that more capacity removes provider limits. Explain what the owner must do now, what can resume unattended and what remains unproven. A completed manual probe needs no repeated owner Run merely because bulk processing is paused. Use the runtime-pause procedure in `references/apps-script-owner-queue-bridge.md`; do not describe an unimplemented efficiency recommendation as a recovered automation.
8. When Rodolfo asks to validate now, exercise the already-authorized consumer and acceptance flow in the current turn rather than merely assigning the next step to the monitor. Use the existing queue lock and scheduler; observe missing native events in a bounded foreground window, then verify the first eligible real request through owner receipt, full byte verification and SA ACK. Do not manufacture a manual scheduled event, artificial upload or second writer. Follow `references/backup-owner-automation.md` for the ordered live-validation commands; if the window expires, report the exact pending gate and existing retry coverage.

For an explicitly approved **private VPS owner connector**, load `references/private-vps-owner-connector.md`. Its owner credential is isolated from agent authentication; approval, real consent and exclusive production handoff are separate gates. Never turn it into a personal OAuth fallback or revive retired clients/tokens.

Use `references/apps-script-owner-queue-bridge.md` for the ordered deployment commands, owner handoff, consent recovery, provenance checks and staged acceptance.

## Operator-facing handoff

### Layout clarity and acceptance

1. Resolve the live tree and the latest requested design separately before explaining or declaring the organization complete. For Rodolfo, present the MGS Drive as a simple upload entrance and the 30 TB archive as the permanent organization by operation, format and manager; do not silently redefine that objective as a permanent operation/manager tree inside the entrance. A confirmed redesign is not an activated intake binding.
2. Inspect both the Shared-Drive root and the complete approved archive/corporate folder trees when he reports confusion. Identify whether his link opens the Drive root or an already-nested upload folder. Separate temporary staging, permanent stock, technical controls and exceptions; repeated folder names alone do not prove duplicated media.
3. Explain the result with one short tree per location and a few numbered findings using **Problema, Causa e Solução**. State responsibility directly for structures Zeus created, label unproven causes, and keep internal paths, exhaustive folder lists and test inventories out of the operator explanation. Say which tree exists now, which is desired, and what remains unimplemented.
4. Re-read the live roots before repeating an earlier “only UPLOAD MANUAL remains” conclusion, because later report producers can populate the source again. Enumerate UPLOAD MANUAL and its processing folder separately, then join current native file IDs to the registered request source sets before calling remaining inputs pending, unregistered or already delivered; filenames and an old root snapshot do not establish request membership. Report counts and preservation status, not guessed manager assignments. Include future producer destinations in remediation rather than moving the current exceptions once and calling the layout permanently fixed.
5. Preflight inherited access and cross-Drive role semantics before requesting the implementation confirmation, not after a long code preparation. If a genuinely new protected action is discovered later, retain the existing redesign approval and ask only for that precise additional action. Use the native access-preflight procedure in `references/private-vps-owner-connector.md`, section **Whole-Drive same-ID stock/layout closure**.

### Supervising another agent's Drive delivery

When Rodolfo asks whether Ares is following the storage structure, audit the exact batch through the canonical SA without becoming a second writer. Recover the current layout contract before interpreting logical inventory paths or requiring a Shared-Drive `driveId` on permanent owner-account files. Inspect an existing audit script before running it: a verifier may also rewrite inventory or completion state.

Report treatment, permanent archive/stock availability, delivery to the requester and temporary-source retirement as separate results. When Rodolfo asks to accompany all steps, follow the entire frozen request through verified delivery or a concrete decision gate; one technical batch, a successful cron or stale follower output is not completion. An empty upload root, a `complete` flag or a verified archive mapping does not prove staging cleanup; read back the exact original and treated staging IDs before claiming no copies remain. Preserve reservations and eligibility, and do not reprocess or recopy a successfully delivered batch to resolve a reporting or validator defect. Use the ordered read-only audit recipe in `references/private-vps-owner-connector.md`.

When a same-ID move times out and its folder remains at the original parent, do not treat an unchanged folder version or empty destination as proof that replay is safe. Under the canonical SA, join the immutable move intent and snapshot to a fresh paginated descendant census, per-file streams and prospective destination ACLs. Child membership can grow without a version change on the parent. Quantify the delta and existing access that must be preserved; if the exact mutation scope changed, freeze a separate proposal and obtain the missing authorization without rewriting the old snapshot, clearing the intent or starting a parallel writer. Keep the new request distinct from the old pending preservation. Creative flat intake defers a validated, unreceipted generation by native root ID; unknown failures still stop the flow. If a new batch shares the blocked operation, the canonical claim marks isolation and only its Ares executor uses `ares_autonomous_intake.py stage` for exact same-access bucket IDs. Never write staging by display name or claim the deferred generation is repaired from a later successful delivery. See `context/drive-flat-intake-cutover.md`.

### Archive performance and runtime-change coordination

- Diagnose slow archive delivery with phase timings and read-call counts before attributing it to Google or Hermes. Keep the approved batch size, single writer and every integrity/provenance check; optimize independent reads rather than remove verification. Follow **Archive verification performance** in `references/private-vps-owner-connector.md`.
- Separate a measured verifier speedup from end-to-end request throughput. Compare the same native IDs, full streams and validation outputs before/after; do not extrapolate a phase benchmark into a delivery-time promise.
- When Rodolfo explicitly asks to wait for an update running in another thread, stop further optimization work immediately. Disclose already-applied changes, preserve their exact hashes/rollback and a paused checkpoint linked to the dependency thread, and limit remaining activity to pause bookkeeping. Resume only after verifying that dependency's completion and revalidating the changed consumers; do not restart, update or roll back the other workstream by implication.

### Registered manager destinations and post-campaign usage

For the registered READY/Exclusivos/Usados layout, exact manager-folder delivery, same-ID post-use moves, provisioning and acceptance, load `references/manager-storage-standard.md`.

When Rodolfo asks how the resulting workflow works, explain it chronologically in plain Portuguese: where the person uploads, what Ares does, where originals and treated media remain, how general-stock delivery differs from manager-exclusive delivery, and what moves after actual campaign use. Use one concrete registered-manager example and actual folder names; close with a short READY → Exclusivos → Usados meaning summary, without implying that every general-stock asset must traverse the exclusive route. State what the person must do versus what automation performs. Explain that an upload is not campaign authorization, unused or failed-campaign pieces remain exclusive, and Usados is retained usage history rather than trash or automatically reusable common stock. Keep technical cleanup and first-real-use acceptance separate from ordinary operator work.

Before describing any stage as automatic, trace its live configuration consumer rather than trusting flags in a topology snapshot. Resolve intake mode from `data/ares/creative-ops/30tb-archive/flat-intake-binding.json`: an active validated flat binding consumes exact native-human requests in `flat-intake-requests.json`, while `upload-context-layout.json` supplies only the historical contextual-slot mode and registered operation catalogue. Resolve manager destinations from `data/ares/creative-ops/manager-storage-standard.json`, and treatment activation from the CONFIG consumed by `scripts/ares_autonomous_intake.py` (currently `30tb-archive/intake-config.json`, keys `enabled` and `live_treatment_enabled`). Check archive and disposition activation through their own current consumers. Flat same-ID preservation is a move, not destructive retirement: verify the recurring maintenance/relocation receipt and preserve the no-DELETE gate. A layout receipt can retain false preparation-time flags after the runtime is enabled; reconcile an old awaiting-first-request marker with the latest checkpoint and exact real-request acceptance receipt before reporting setup as pending. Keep intake/archive/delivery acceptance separate from first actual campaign use: a completed creative request does not prove a campaign ran, and a live treatment flag proves neither campaign execution nor source cleanup. Trace maintenance to the component that actually invokes it instead of attributing every storage stage to the archive monitor. Keep creative-source housekeeping confined to `mgs_flat_maintenance.py --apply --creative-only` from `ares_autonomous_intake.monitor`: unrelated corporate reports in the Drive root are deferred with exact IDs, not moved, permission-changed or treated as a gate for independent creative delivery. Preserve report-specific plans/guards and any report incident separately; never solve that coupling by weakening media/ACL guards or repeating completed creatives. Verify the real monitor returns the original request's pending/resume state, then keep Ares as sole creative executor through full delivery/readback. Report configured activation, observed execution and first real campaign acceptance as distinct facts.

1. Resolve historical disposition from the current canonical decision before requesting more evidence. Folder labels alone do not prove use, but Rodolfo's explicit operational declaration can resolve the exact historical cohort; record it as human evidence rather than native Meta assignment, and do not ask him or the gestores to confirm the same disposition again. Preserve future-flow and destructive-retirement gates.
2. Describe actual folder names in executive replies, such as `NICOLAS - Usados`; use `<NOME> - Usados` only when explicitly identifying a naming template. State whether folders were created now, created in an earlier approved phase, or merely reused for same-ID file moves, because a generic “GESTOR” label can be mistaken for a literal new folder.
3. When asked whether organization has pending work, read the latest checkpoint and acceptance receipt, then distinguish usable working layout, historical exceptions resolved, intentionally retained originals/references, uncompleted legacy/test cleanup, and first real new-flow acceptance. Do not call preservation a forgotten-file backlog, deletion authorized by organization approval, or a technical canary a real campaign. Answer the practical readiness question first and name any remaining cleanup separately; first-use observation remains Zeus's internal duty, not a request for Rodolfo to manufacture work.

### Folder provenance and file-movement attribution

When Rodolfo rejects repeated operation folders, distinguish the routine that creates/preserves entire staging trees per batch from any later numeric rename. Under the approved consolidation binding (`folder-consolidation-1567557554018590782/binding.json`), use `mgs_flat_consolidation.py` from the existing private maintenance lane: unify retained source binaries into existing operation/format/status buckets, append immutable canonical-SA proofs for the exact original snapshots/jobs/assets, and preserve empty folder IDs outside the operation surface. Keep stock/provider media, reservations and catalogue IDs unchanged. Join every frozen generation to full source/provider streams, unchanged effective ACLs and exact native consumer reconciliation; preserve technical canaries and exact reuploads as distinct evidence classes, not fabricated production jobs. No DELETE/trash is authorized by consolidation, and a dry-run must never invoke the owner mutation path. Inspect the exact native folders, their parents, maintenance manifests and producer code before defending the repetition as historical preservation. Accept responsibility for the implemented topology where proven; an unknown rename actor does not explain away automation-created repeated trees. A green path/alias reconciliation proves consumer recovery, not compliance with the requested single operational organization. Do not claim duplicated media from repeated folder names or merge/delete trees without exact membership, dependency and authorization checks.

Before asking Rodolfo whether a folder or placement is legitimate, resolve the exact folder ID against the approved layout and native metadata. Separate **who created the folder**, **whether its purpose was approved**, and **who later moved a file into it**; an authorized intake folder can contain an independently unexplained movement. Correlate native properties with the layout manifest, audit and original approval; `lastModifyingUser` identifies the last modifier, not necessarily the creator or movement actor. When evidence establishes Zeus created the folder, state that responsibility directly rather than presenting the folder itself as suspicious. Answer the narrow authorship question first, then identify only the remaining attribution gap. If the last modifier is the corporate automation account, disclose that fact without either blaming or exonerating automation: only event-level evidence establishes the mover. Use the folder-provenance recipe in `references/private-vps-owner-connector.md`.

### Explain file identity and placement alerts

1. **Resolve the comparison before saying “same” or “different.”** For a same-name or moved-file question, compare each current object with its own frozen request entry, not with a neighbouring variant. Through canonical-SA `ares_archive_bridge.Drive(False)`, read `meta(sourceId)` and `hashes(sourceId)`; require the original native ID plus full-stream size, MD5 and SHA-256 parity before calling it the same unchanged file. Report native identity, byte identity and parent changes separately: the same ID can have edited bytes, and different IDs can contain identical bytes. Do not infer visual equivalence from unequal hashes.
2. **Answer the practical question before protocol details.** Explain a placement-only alert as “the recorded folder differs from the current folder,” then say whether content is intact and what, if anything, needs a decision. When multiple variants are involved, say that each matches its own earlier record before noting whether the variants differ from each other; otherwise “they are different” can sound like a reason to replace or move them. If Rodolfo reports confusion, shorten the explanation rather than repeating the full incident report.
3. **Distinguish changing files from reconciling records.** Name the proposed action explicitly—retain current placement, update a location record, or physically move an object—because “correct,” “change” and “reconcile” can imply an unwanted media modification. A historical-parent mismatch alone does not justify returning intact reserved media to general stock. In a read-only preservation audit, a Drive `version`-only increment is not proof of content, access or placement change: retain the failed comparison, independently compare the full Sheet values/formulas/layout plus exact identity/parent/ACL, and qualify the revision observation without guessing its author. Do not use that read-only interpretation to weaken move/update CAS guards, re-freeze an immutable mutation plan or block an independent creative delivery on the unrelated revision.
4. **Treat “leave it as it is” as preservation, not blanket repair approval.** Bind the decision to the exact discussed IDs/current destination and persist it through the institutional decision/checkpoint workflow. Preserve media, reservations and eligibility; do not silently convert that instruction into catalogue rewrites, validator exceptions, alert suppression or changes to neighbouring files. Keep accepted placement, unknown movement authorship and unvalidated runtime recovery distinct. Consult the recorded decision before requesting the same placement confirmation again, and never claim the monitor was repaired merely because the decision was recorded.

### Human console setup and account clarity

- During an explicitly approved human setup, name the account and target resource for the **current step before sending the link**. Distinguish network administration, Google Cloud project administration and final Drive-owner consent; access to one does not prove access to another. Say whether the current screen actually requires a Google login: viewing a private setup page can require device network connectivity without requiring the Drive owner's Google session. Request an account switch only at the step that uses that identity. Verify the stable project ID rather than treating its display name as a different project. Label an unverified administrator identity as a candidate instead of asserting its permissions.
- Guide Rodolfo one visible screen or short form at a time, using the exact UI labels and field values. State the next click and expected screen; do not resend the whole architecture or ask him to repeat a completed setup step. Validate a client form **before** creation, because the following screen can expose its secret; do not request that credential screen or a downloaded client JSON in chat.
- After he saves credentials, read back the exact approved vault item and report only field-presence/format/binding results. Distinguish configured credentials from provider-validated credentials, completed consent and productive execution. For unattended user-OAuth connectors, check publishing/token-lifetime readiness before presenting the authorization as durable; use the ordered human setup in `references/private-vps-owner-connector.md` only for the explicitly approved isolated design.

- When Rodolfo asks about media already processed by Ares, keep that exact delivery in focus: permanent storage in the 30 TB archive with catalogue/lineage, access, organization and consumer references preserved, without reprocessing. Infrastructure disaster-recovery backups are a separate class, not the creative media or a substitute for reporting its migration. Under an authorized processed-first delivery request, prioritize only not-yet-enqueued assets already present in the frozen approved manifest: processed catalogue IDs, then original/container IDs, then auxiliaries, with stable ordering. Preserve manifest membership, frozen bytes/hashes, existing requests, batch/runtime caps and cleanup gates; exercise the real producer and read back its exact request rather than only testing a sorting helper. Join the processed catalogue to the frozen historical manifest before presenting a processed-only count; broad manifest totals can include originals and auxiliaries. Do not initiate a historical infrastructure-backup batch merely to answer that creative-delivery request or silently cancel existing approved flows.

- For an "old Drive contains only UPLOAD MANUAL" requirement, enumerate active objects **and trash separately** before reporting zero copies or a fully emptied source. Active-layout acceptance does not establish that old trash was archived. Join trash IDs/size/checksums to verified evidence; describe unmatched files as unproven, not missing or safely backed up. Permanent purge requires the additional Critical confirmation against the disclosed exact target set, explicitly acknowledging any unproven copy coverage. Freeze IDs/bytes/types, preserve intake/destination baselines, delete only those individually revalidated trashed IDs (never a blanket `emptyTrash`), journal each response without ambiguous mutation replay, and verify full source enumeration shows every target absent and protected active objects unchanged. Report logical bytes separately from provider-measured quota release.

- For an "old Drive contains only UPLOAD MANUAL" requirement, audit the deployed stock and control contracts before claiming completion: Shared-Drive aliases, old-root request/receipt queues and a historical byte index not joined to the consumer resolver are real remaining work. Do not erase those dependencies or silently redefine "only upload" as "plus permanent stock/control". Preserve active safety gates while preparing their validated cutover. A request to remove the 24-hour wait needs the additional destructive confirmation; use that gate only for destructive activation, not as an excuse to stop authorized copy/reconciliation work.
- When the storage objective is to use the old Drive only for intake/staging, include the existing archive explicitly in the migration boundary. Inventory the whole creative tree, including non-media auxiliaries and existing shortcuts; a LEGACY-only audit or a future-upload pipeline is not a full migration. Do not claim the overall objective complete while historical bytes or dependent links remain unmigrated.
- Keep historical copy authorization distinct from destructive historical retirement. Reuse neither a future-only cleanup approval nor a date-cutoff exception to remove old assets. Freeze the full target manifest, preserve business IDs/reservations and shortcut consumers, and explain any remaining owner-code or destructive gate without reducing the task to a documentation edit.

- When Rodolfo asks what is missing or whether work remains manual, answer that practical question first. Separate owner setup already completed, automatic scheduling, productive archiving enabled, the first real archive verified, historical migration and destructive retention; a manual probe or working timer alone does not make every layer automatic. State the exact owner action, or explicitly say none is required, and identify who executes the remaining step. Keep the explanation short and avoid making him repeatedly ask for validation that is already authorized.
- Before confirming that operators can keep uploading normally, resolve the active intake mode and explain its actual accepted destination in the same answer. For a contextual-slot binding, state upload root → operation → manager; for a validated flat binding, state the single upload root and the explicit request/batch context required by its consumer. Never hard-code the older hierarchy as a permanent operator requirement or describe a desired flat entrance as already deployed. Identify unmatched root-level or legacy content without guessing its manager, and say whether original media can be uploaded without preprocessing; a bare “same folder” can send files to an unmonitored location.

## Native manual backup migration pilot

- Preserve the original disaster-recovery root and tier IDs while the active uploader still resolves that source layout. Bind an owner-created empty destination by exact IDs, parents, owner and approved ACL; metadata adoption must not silently redirect the uploader or activate archival/retention.
- For the first binary move, freeze one retained, previously restore-tested encrypted backup: exact ID/name/parent/version/size, Google-native MD5/SHA-256 and private managed properties. Require its native SHA-256 to match the earlier actual restore receipt. Use only the explicitly approved native owner/browser initial-migration boundary; never retry an unsupported SA ownership/quota operation or introduce browser auth into agent consumers.
- Distinguish the one-file access/restore pilot from a historical batch or production cutover. After the human move, independently verify the same ID and bytes, destination ancestry, owner/ACL, private managed properties and the untouched source staging; then perform the isolated restore by that exact ID. Require a new PASS after the first post-move verification timestamp; an earlier PASS, intact metadata or zero CLI exit alone is not post-move recovery proof.
- Observe actual canTrash/canDelete on the archived binary before designing retention; editing or downloading a Gmail-owned file does not establish trash authority. Preserve existing source policy, credentials and schedules, and report manual verification separately from an implemented automatic archive/retention pipeline.
- Verify the live CLI with `python3 scripts/mgs-offsite-backup.py restore-test --help`, then run the supported `restore-test --remote-id EXACT_ID` command. Add output/notification flags only when the current parser exposes them; otherwise a guessed convenience flag prevents the drill from starting. Follow with `python3 scripts/mgs_backup_archive.py verify-pilot`; its pending-restore exit is not acceptance.
- Plan temporary-space and recovery handling before the binary drill. Load `vps-maintenance-and-backup-governance` and follow its backup-retention reference's “Interrupted encrypted restore” procedure for verified input reuse and isolated replay. Keep transport recovery there rather than treating an observed timeout value as a permanent provider limit.
- Keep assisted migration finite: after a representative pilot proves the needed ownership/access/recovery boundary, continue the approved backend integration and validate recurrence before guiding a historical batch. Do not request repeated manual moves merely to re-prove the same layer or let initial assistance become the unattended workflow.

For the ordered future-backup producer/owner move/SA reconciliation and non-destructive retention preview, load `references/backup-owner-automation.md`. Keep published code, native owner acceptance, first real archive and destructive retention as separate gates.

## Required preflight

1. Load `/root/mgs-agent/.env` without printing values.
2. Require these selectors:
   - `ARES_DRIVE_AUTH_MODE=service_account`
   - `MGS_DRIVE_AUTH_PRIMARY=service_account`
   - `MGS_GOOGLE_SHEETS_AUTH_MODE=service_account`
   - `MGS_META_APP_ROLES_GOOGLE_AUTH_MODE=service_account`
3. Resolve the 1Password item and validate only non-secret metadata:
   - project ID is `mgs-core-prod`;
   - client email is the canonical Service Account;
   - private key exists;
   - required APIs are enabled.
4. Validate the target on both surfaces:
   - Drive `files.get(...supportsAllDrives=true)`;
   - Sheets `spreadsheets.get` for spreadsheets.
5. For Shared Drive writes, verify the Shared Drive identity with `drives.get`; `files.get` on the root ID may legitimately return a generic folder name such as `Drive`. Use `files.get(...supportsAllDrives=true)` for the root `driveId` and capabilities, then require the relevant `canAddChildren`, `canEdit`, and `canModifyContent` gates on the exact target.
6. For a My Drive Sheet, require exact file-level `canEdit=true`; do not attempt file upload to a My Drive folder.
7. Before a batch, run one bounded canary and restore/clear it.

## Canonical health check

```bash
python3 /root/mgs-agent/scripts/monitor-drive-auth-unified.py --dry-run --force-sa
```

Expected:

```text
drive_auth status=ok primary=service_account sa=root_access_ok guard=legacy_runtime_clean guard_hits=0 sa_checked=1 dry_run=1
```

A generic watchdog pass does not prove a specific consumer. After this check, run the exact blocked consumer or probe its exact Sheet/file ID.

For Search Console API enablement, Service Usage IAM, property access and read-only inspection, use `references/search-console-service-account-access.md`. Treat API enablement and property membership as separate gates; neither proves the other.

## Direct viewer grant on one existing workbook

For an exact-file, named-recipient viewer grant, confirm the authorized requester, intended audience, exact workbook ID and native title (the conversational label may be different), and approval boundary before changing ACL. Resolve the file and parent/Shared Drive through the canonical Service Account, verify `canShare`, and paginate both file and parent/Drive ACLs. Do not change Drive restrictions, memberships, link sharing or the file's placement to make a grant succeed. If matching access is already a direct `user` `reader`, do not post again; reconcile inherited or higher access before any mutation.

Capture the original ACL in a restricted rollback receipt and use a single `permissions.create` on the workbook ID with explicit `type=user`, `role=reader`, and the exact approved recipient. Exact permission GET plus the post-write ACL diff must show only the added direct file permission; unrelated ACLs and parent/Drive membership must remain identical. Re-read both Sheets' metadata and values/formulas to validate preservation when only sharing is authorized; in that access-only case the narrowly scoped ACL itself is the canary and no sentinel may be written to cell content. Treat a timed-out or ambiguous POST as a readback problem first, not an instruction to issue another grant. Use compact Sheets partial-response masks without whitespace, e.g. `spreadsheetId,properties(title),sheets(properties(sheetId,title))`.

## Sheets verification

### Verify whether an automated column is updating

1. Resolve the exact spreadsheet ID and numeric `gid` from the supplied link, then confirm the live tab title and column header through the canonical Service Account. Explain the header's actual metric and period; a revenue column is not the same metric as investment in an adjacent monitoring workflow.
2. Identify the writer and inspect its live scheduler entry, latest completed state receipt and matching execution-log record. Separate configured cadence, successful scheduled execution and the time of this verification; an enabled cron or a file modification timestamp alone does not prove a Sheet update.
3. Read the full bounded column with `UNFORMATTED_VALUE`. Compare numeric-cell, positive-value and explicit-zero counts and a Decimal cents total against the same completed write receipt; keep blank/unmatched cells distinct from numeric zero. Use row-level receipt values for exact cell parity when available. Matching counts and totals establish aggregate parity, not that every row's value is correct.
4. Do not rerun `--apply`, write a sentinel or change a healthy schedule merely to answer a status question. If the existing receipt and live column agree, return a verified no-op; if they disagree, reconcile later edits or writes before classifying a failure or replaying the sync.
5. Answer briefly with the verdict, last successful update in the operational timezone, configured cadence, covered dates and material mismatch or caveat. Include a total only when useful, and state whether this check performed any writes.

### Rolling revenue window changes

Treat a request to restore a period and refill an automated column as a calculation-and-writer change, not merely a header rename or restoration of old amounts. Keep the existing cadence unless separately requested.

1. **Resolve the live contract.** Identify the spreadsheet, numeric tab ID, current header, writer, scheduler and latest window decision. A screenshot's table name is not its tab name, and OCR can confuse identifier characters; corroborate the target against canonical configuration and live metadata rather than silently repairing an OCR token. A header already showing the requested period does not prove the calculation matches it.
2. **Map dependencies before editing.** Search the helper's aggregation symbol and exact old header across callers and tests, not only the revenue test filename: investment suites can also assert the shared Sheet contract. Classify fixed-date recovery adapters separately; inspect their original queue state before changing them, because a completed incident's historical validator is not an active rolling-window consumer. Preserve unrelated investment calculations and the native fetch contract when those consumers share the report.
3. **Freeze rollback and test the candidate.** Preserve code, state, the original header and the bounded Sheet values/formulas before any mutation. Select revenue rows by exact `DATE`, convert request instants to the operational calendar, require every selected date and reject stale end dates. Test first/last-day inclusion, missing dates, out-of-window rows, expected header and unchanged investment behavior using the scheduler's actual interpreter. For the Messenger writer, run both `test_sb_messenger_revenue*.py` and `test_meta_app_invest_3d.py` through unittest discovery with the native scripts directory on `PYTHONPATH`; do not weaken rejection of an unrelated header just to migrate the authorized one.
4. **Capture once and validate independently.** Acquire the existing writer lock and browser admission, fetch one fresh native report, and retain only allowlisted date/profile/metric fields. Independently sum that same frozen capture with Decimal at the established profile-rounding grain, then apply the existing identity/alias and coverage gates. Reuse the capture for the native write path so a second live fetch cannot make changing partial-day revenue look like a calculation discrepancy. Preserve unmatched rows as blank and explicit source zeros as numeric zero.
5. **Coordinate header and values.** Re-read row identities and old values immediately before mutation. Perform the authorized header transition under the same lock as the native canary/backup/write/readback flow; keep the steady-state header guard strict. Validate every expected numeric cell and every expected blank, then compare all bounded non-target values/formulas. On failure, reconcile what landed and restore only this operation's changes; do not restore a label blindly if the values or writer remain on the new period.
6. **Close the persistent contract.** Supersede the prior window decision and stale checkpoint instructions, update the scheduler description and runtime inventory, and retain prior receipts as history. Report the new period, actual dates, whether today is partial, verified fill coverage and preserved columns briefly. Distinguish manual end-to-end success from a subsequently observed scheduled execution.

### Source-to-Sheet financial reconciliation

- For two-decimal monetary subtotals and grand totals, publish locale-compatible rounded SUM formulas and validate computed Sheets values against independently calculated Decimal totals. In `pt_BR`, use `=ROUND(SUM(...);2)`; comma-separated ROUND arguments can land as formula parse errors. If that happens, read back and repair only the exact formula cells, preserving landed values, formatting and the immutable baseline. Raw `SUM` can return binary floating artifacts even when the displayed cents look correct. If values already landed before this gate fails, read back the exact formula cells and correct only those formulas; preserve the original snapshot, account rows, notes, links and formatting instead of replaying the dataset.

- Match the exact spreadsheet, numeric tab ID, headers and unique account row before writing; use issuer/product plus the displayed card suffix rather than row position alone. Keep credentials and full card numbers out of evidence and Sheets.
- Treat each financial field independently: balance owed, available credit, available to spend, spending limit and Pay Over Time limit are not interchangeable. Publish only a source-explicit value with its original meaning; never infer a total limit from a balance or a blank detail panel.
- Write only authorized, verified differences and preserve unknown fields, formulas and formatting. When the source already matches the Sheet, report a verified no-op rather than claiming an update. When only one field is verified, report partial field coverage and identify any preserved older value as unvalidated.
- Preserve a pre-write snapshot and compare the full bounded values/formulas range after the narrow write, so a successful cell update cannot hide an accidental change elsewhere.

For issuer-dashboard navigation, card-suffix reconciliation, short session recovery and the exact read/write/readback sequence, use `references/bank-card-limit-reconciliation.md`. Browser authentication belongs to `secure-remote-windows-automation`, not Google identity selection.

For DigitalTRChat portfolio page-count refreshes, use `references/dtr-page-count-reconciliation.md`: it defines row-occurrence scope, duplicate switcher-name resolution, immutable backup, numeric-string canary readback, narrow writes and monitor pause/resume closure.

For every cutover or permission change:

1. `spreadsheets.get` must return HTTP 200.
2. Drive metadata must return HTTP 200 and `canEdit=true`.
3. Select a currently blank, unmerged and unprotected cell.
4. Write a unique sentinel with the canonical Service Account.
5. Read it back exactly.
6. Clear/restore the cell in `finally`.
7. Read back the original blank/value.
8. Validate formula/error parity for any affected operational range.

For rolling-window source data joined into an append-only operational Sheet, never use all historical destination names as the sole match-ratio denominator. A legitimate source contraction can make that ratio fall while every live source profile still maps. Keep independent live-source scope bounds (row count, publisher/entity scope and date window), require an absolute matched-row floor, gate primarily on the share of live source identities mapped to the Sheet, and retain historical Sheet density only as telemetry. Read back the exact written range after apply.

Never declare success from Drive visibility alone. Sheets API enablement, file permission and quota-project attribution are separate gates.

### Group-separated inventory Sheets

When building an inventory for Rodolfo whose records belong to named groups, organize the review surface by group instead of stopping at one long flat tab:

1. Keep an overview tab with every record and a summary tab with one row per group unless Rodolfo explicitly asks to replace them.
2. Create one tab per group, containing only that group's records and the safe identifiers needed to reconcile them. Never copy AdsPower remarks, proxy credentials, passwords, tokens, cookies or login material into the Sheet.
3. Derive tab titles deterministically from the group name: replace Google Sheets-forbidden characters `: \\ / ? * [ ]`, collapse line breaks/whitespace, trim to 100 characters, and append a stable numeric suffix after truncation if sanitized names collide. Preserve the exact original group name and ID in the summary, plus the actual tab title used.
4. Add the tabs in source-sorted order with bounded `gridProperties`, a frozen header row and only the required columns; avoid the default 1,000-row × 26-column allocation for a large tab fan-out because unused cells consume the workbook's cell limit.
5. Write values with `RAW` in bounded `values:batchUpdate` batches, then apply filters, readable column widths, wrapping and banding in separate bounded formatting batches. If formatting fails, read back values first and retry only the missing layer.
6. Validate with `values:batchGet` across every group tab, not a sample: require exact rows, unique record IDs, the sum of group counts to equal the source total, summary-to-tab-title parity, and structural readback showing every tab has its filter, banding and frozen header. Sample effective formatting only after all structural gates pass.

### Executive summary, detail parity and next-case handoff

When a cleanup/audit is tracked by visible finding rows or an executive summary, treat that surface as an acceptance criterion rather than an optional presentation layer. Update the detailed evidence tabs **and** the corresponding finding/status/decision/evidence rows in the same operation. Read back both surfaces after the final write; adding technical tabs while leaving the visible summary stale is an incomplete Sheet update even when every underlying cell write succeeded.

When Rodolfo asks for the next case in a Sheet-backed queue:

1. Read the canonical priority and pending tabs live through the Sheets API; do not answer from session history or an earlier exported snapshot. When Rodolfo asks for the next task referring to this worksheet, default to its first unresolved finding in the established row/order sequence; do not reinterpret the request as the next domain or silently replace that task with your preferred priority. Present any alternative recommendation separately. Apply the one-domain boundary only when the current request explicitly asks for a domain/site.
2. Reconcile the case just completed before selecting the next one. If runtime receipts/checkpoints prove closure but the visible row still says open, update every summary/detail/cleanup/final surface under the existing authorization, then read back exact values and effective colors.
3. Keep the completed row green. Move any vendor-blocked, destructive, legal-review, or otherwise out-of-scope residue to a distinct yellow row with its own decision gate; do not leave the completed case red merely to preserve that residue.
4. Select the next actionable case from the reconciled live state and stated priority/order, excluding resolved rows, validated false positives, and blockers that cannot currently be acted on. Report the exact case ID, label, source tab/row, present evidence counts, and the first safe review step.
5. Distinguish **next case**, **next audit**, and **next action**. If the highest-priority domain already has a completed full audit but remains open for remediation, report that domain as the current remediation case—not as a new audit. Search the remaining priority rows for a separately defined unaudited domain; if none exists, state that the Sheet has no next unaudited domain yet instead of inventing an `F` number or selecting a cross-portfolio workstream.
6. Under a one-domain-at-a-time policy, do not promote a fleet-wide row such as aliases, PHP migration, database grants, or plugin integrity into the “next domain” slot. Keep it as a separate workstream unless the Sheet explicitly binds it to one domain.
7. When calling `spreadsheets.values.get` through a REST path for a tab with spaces or accents, percent-encode the complete A1 range while preserving only `!` and `:` (for example, `urllib.parse.quote(range_name, safe="!:")`). Leaving a literal space in the URL path raises an invalid-URL error before the API receives the request; fix the path encoding and retry the same read without changing identity or widening scope.

### Visual state semantics for resolved findings

Treat labels, colors and tab cues as part of the operational result, not decoration. A closed finding must not remain visually red or appear currently critical merely because its historical severity was P0/P1.

1. Before changing status presentation, read the status values, `effectiveFormat`, `userEnteredFormat` and the sheet's `conditionalFormats`. A conditional rule can override a green user-entered background, so validating only the written format produces a false success.
2. Preserve audit history while making the current state unambiguous: use a current-state-first label such as `RESOLVIDA — histórico crítico`, and rename an ambiguous `Prioridade` header to distinguish current state from historical severity when both share a column.
3. Keep red/yellow conditional rules available for genuinely open P0/P1 rows. For resolved rows, avoid the literal trigger token in the display label or narrow the rule to open-state rows; do not delete a reusable severity rule merely to recolor a closed batch.
4. Apply one representative row as a canary, then read back the cell's **effective** background, foreground, bold state and label before formatting the full bounded range.
5. Use green consistently across the executive summary, finding rows, cleanup/final tabs and any closed-review status columns. Preserve factual/evidence text and historical severity in prose rather than turning the whole report into an undifferentiated success screen.
6. After the batch, read back every changed status label, the effective color of each styled range, the expected row counts and tab colors. A values-only readback is insufficient for a visual-status correction.
7. When closing one authorized finding reveals a separate out-of-scope risk, keep the closed row green and create a distinct yellow/open row for the new risk with its own scope and gate. Do not leave the completed item visually critical or silently absorb the new risk into its authorization.

When validating Sheets colors, account for 8-bit RGB quantization instead of requiring arbitrary decimal inputs to return bit-identically. Prefer writing exact byte-derived channels (`n/255`). If an already-written decimal color is returned quantized, inspect the exact cell and retain the failed receipt before fixing only the validator; observed readback may truncate to `int(v*255)/255`, not round. Do not replay landed values or overwrite the original rollback snapshot to recover from a color-validator failure. Continue to validate conditional overrides and effective foreground/background/bold state.

For values-only status updates, distinguish authored formatting from computed presentation: compare `userEnteredFormat` and conditional-rule definitions for structural preservation, then validate current `effectiveFormat` against the new state. Do not require whole effective-format equality when changed text can legitimately affect a conditional rule, number interpretation or hyperlink presentation. Save both pre-write surfaces. If that gate fails after values landed, read back the exact planned cells first and repair only the validator or missing formatting layer; never replay the values blindly.

### Replay-safe report publication

1. Verify the audience of the exact workbook before writing confidential operational data. Page through Drive `permissions.list` for the target and inspect inherited access on the intended parent before creating a file. Treat an `anyone` entry as broad access even when `allowFileDiscovery=false`; a new or hidden tab does not narrow the workbook audience. If the original workbook is too broadly shared and the requester authorizes a separate Sheet, create it in verified restricted staging, leave the original and its sharing unchanged, and recheck the new file's effective audience before writing report data.
2. Freeze the planned dataset and preserve the original values and tab metadata in an immutable pre-write snapshot; save subsequent attempt snapshots separately so retrying cannot destroy the rollback baseline.
3. Before resuming, read the exact target ranges with `values:batchGet`. Skip cells already equal to this operation's expected output, write only still-authorized missing cells, and stop on unexpected nonblank values rather than overwrite another editor's work. Use `RAW` for audit text so source strings cannot become formulas.
4. Reconcile formatting as well as values. Read existing `conditionalFormats` before adding rules; compare target ranges, conditions and intended formats so a successful retry does not duplicate rules. Remove only duplicates attributable to this operation, in descending rule-index order, preserving user-authored rules.
5. After the last factual qualification and formatting change, read every published range again with `valueRenderOption=UNFORMATTED_VALUE`. Normalize planned `None` to a blank cell and pad only API-omitted trailing empty cells to the planned dimensions; do not coerce identifiers or other string values to make a mismatch disappear. Treat `totalUpdatedCells` only as coarse transport evidence because blank-filled rectangular ranges can make it differ from logical nonblank counts. Require exact full-range values and dimensions, then regenerate the final dataset hashes and verification receipt.
6. Deliver the verified tab link with its numeric `gid` and the main finding. Distinguish the finished workbook, the human recipient's access, and permanent archival: a Service Account readback proves neither of the latter. If access is unverified, ask for the exact work Google account only if needed to resolve access; do not share by link or grant access without the applicable authorization. Checkpoint a pending same-ID archive separately and never launch unrelated intake or housekeeping to move one report. Seal the evidence manifest only after the final dataset and receipt are stable.

## Shared Drive verification

For the canonical root, validate:

- HTTP 200;
- `driveId` present;
- not trashed;
- `canAddChildren=true`;
- `canEdit=true`;
- `canModifyContent=true`;
- membership role sufficient for the requested operation.

For Ares, preserve raw assets in the canonical Drive lineage, upload only cleaned/final copies, and record source ID, destination ID, filename and operation status. Never use the same lineage twice as independent candidates.

When auditing catalogue `webViewLink` after archival, parse the actual URL and require the trusted HTTPS host, expected file-ID path and live provider metadata/bytes. Preserve Google-native query parameters such as `?usp=drivesdk`; a mismatch with a hand-built query-free URL is a validator defect, not proof that the catalogue still targets staging. Retain the failed diagnostic receipt, fix only the read-only validator, then rerun the complete bounded audit without rewriting correct catalogue links.

Local creative media is transient after successful delivery, but validation does not itself authorize deletion. Resolve the active storage backend before preparing cleanup. For Shared-Drive destinations, require live `files.get(...supportsAllDrives=true)` readback with the approved `driveId`, non-trashed state, exact size, MD5 and recorded SHA-256. For an approved owner-account archive, validate the unchanged logical ID, registered provider and stock IDs, private owner/root/parent scope, RAW→clean lineage, native ACK and full provider bytes against the local file; do not impose a Shared-Drive `driveId` on valid My Drive media. Preserve the compact provenance manifest and exact original→final name map before cleanup, then apply only the separately authorized deletion scope. A missing mapping, name-only match, stale report, partial batch or failed readback must retain the local file.

For residual media that may have been renamed, inventory the full bounded local media scope and the canonical Shared Drive, then join by **exact size + Drive MD5**, never by filename. This proves byte identity despite renaming. Revalidate every proposed remote ID with individual `files.get` readback immediately before freezing the deletion manifest; include local path, size, MD5, SHA-256, remote ID, `driveId`, and readback status. Preserve every unmatched, derived, frame-extracted, metadata-changed, or recompressed file: similarity is not identity. Before Critical Subset confirmation, verify the exact local targets have no process, literal script/cron/systemd, symlink, or mount references, bind authorization to a target-set hash, and never include parent directories merely to remove matched children.

This local-media rule never authorizes deletion of persistent browser authentication state. Ares browser profiles, cookies/storage, collector locks, collector runtime, and the Playwright browser revision required by that collector are a separate protected class.

## Consumer contract

Active MGS consumers must either import `mgs_google_workspace_auth.py` or implement the same Service Account JWT contract against the same 1Password item. They must reject every auth mode other than `service_account`.

For an approved layout or delivery-workflow change, trace the live producer → resolver → stock move/finalizer → catalogue → reconciliation/retirement chain before editing. Update affected executable guards, bindings and agent procedures together; documentation alone cannot change compiled parent/path assumptions. Preserve immutable evidence and exercise both existing deliveries and future writes before reporting the new workflow ready.

### Documentation consistency after a storage change

Treat consistency of the reachable documentation routes as an acceptance gate, not an optional follow-up. Matching primary SKILL files and mirrors alone does not cover a reachable old guide.

1. **Map the readers before editing.** Start with the canonical operational map and primary skills, then follow secondary intake, capability, delivery and verification guides, including adjacent Paid Acquisition and Taxonomy readers. Search their configured roots for old physical paths, folder-derived context, Shared-Drive predicates imposed on My Drive stock and preparation-only flags. Read and classify each hit as active instruction, logical inventory namespace or historical evidence; only the first class should be rewritten as current behavior.
2. **Freeze the documentary baseline.** Record exact live paths and hashes, corresponding mirrors and the affected native job prompt. Preserve logical IDs/namespaces and immutable history; explicitly supersede historical instructions rather than silently rewriting past events. First accept an already-equal live/mirror pair as a verified no-op, because an authorized synchronizer may have propagated the change before the manual sync. For a divergent pair, inspect its diff and reconcile an exact intermediate revision authored by this task separately from unrelated changes; do not overwrite unexplained content.
3. **Validate the reference graph.** Resolve canonical context paths, same-skill relative references and cross-skill references against their actual installed roots. Handle cross-skill reference files and skill entry points as well as same-skill relative links; checking only relative paths produces false missing-link failures. Require every audited target to exist and every affected live/mirror pair to match.
4. **Publish only a fresh successful validation.** Bind the receipt to the audited file hashes and scope. If a validator fails, invalidate or mark the current receipt blocked before updating inventory or completion state; a JSON left by an earlier pass is not evidence for the failed attempt. Chain dependent commands with checked return codes so a later successful command cannot mask the failure. Preserve the earlier receipt separately and regenerate the final one after recovery.
5. **Keep concurrent work separate.** Attribute unexpected runtime changes through the canonical reconciliation process before calling them anomalies. For a documentation-only audit, report an independently authorized recovery as separate work rather than demand a globally frozen runtime, overwrite its helper or certify its unfinished result. Preserve operational digest gates when operational acceptance is actually in scope.
6. **Close with bounded evidence.** Rescan the affected routes, verify mirrors and the native prompt, then report corrected documents, checked references and remaining gaps. Distinguish a keyword scan from semantic review, and reference occurrences from unique sources. If the earlier update missed secondary guides, acknowledge that gap directly; do not turn a successful scoped audit into a claim that all unrelated agent documentation was reviewed.

Current critical consumers include:

- `monitor-drive-auth-unified.py`
- `dtr-sb-page-health-sync.py`
- `sb-restricted-transition-monitor.py`
- `process-revenue-spend-report.py`
- `ares-drive-thumbnail-sampler.py`
- `ares-drive-upload-manual-inventory.py`
- `ares-execute-creative-copy-clean.py`
- `meta-app-roles-watch.sh`
- `b011-dtr-link-watch.sh`
- `mgs-offsite-backup.py`
- REC/P1 Gemini image generation through its separate canonical API-key item

Generic Google Workspace helper scripts that expect a personal token or local client-secret file are not valid MGS routes and must fail closed in MGS profiles.

For operational Sheet datasets, do not use public `gviz` or CSV export URLs as the source of truth. Those exports can honor an active basic filter and silently return only visible rows while still returning HTTP 200 and valid headers. Read the named canonical tab through Sheets API `spreadsheets.values.get` with the canonical Service Account, validate required headers, require a non-empty operational scope, and then validate the exact consumer. A filtered export is not a safe fallback.

## Google Sheets API batchUpdate pitfall

When moving a trailing Total column into the left frozen region with `moveDimension`, snapshot all values, formulas, formats, merges and frozen counts first. Unmerge affected presentation headers, move the existing column rather than rewriting the dataset, then explicitly restore `frozenColumnCount` **before** recreating merges: moving a column into the frozen area can expand the frozen boundary, causing a later merge to fail as crossing frozen/non-frozen columns. Preserve non-anchor header text before remerging, verify that native formula references shifted correctly, and compare the entire table against the exact column permutation. After a rejected batch, read current headers before retrying; never replay a landed column move.

`copyPaste` with `PASTE_FORMAT` can carry source merges and alternating-color banding, not just paint. On a differently structured destination, a copied merge can hide/erase a non-anchor formula, and a subsequent explicit `addBanding` can fail on the already-banded range. Use explicit `userEnteredFormat`-only writes for cross-layout styling; inventory merges/bands, require non-anchor cells empty, reject merges spanning the frozen-column boundary, validate actual grid bounds, and compare all numerical/formula cells after formatting. After any failed batch or ambiguous response, reconcile the actual target and committed batch receipts before retrying.

For `spreadsheets.batchUpdate`, do not add a top-level `fields` property inside an `addBanding` request. The `addBanding` schema accepts `bandedRange` only; an extra `fields` key makes the entire batch fail atomically with `INVALID_ARGUMENT`. If a mixed values-and-formatting workflow reports this error, first read back the exact value ranges to reconcile whether data already landed, then retry only the still-missing formatting batch without replaying the values write.

## Failure handling

```text
Failure                                       Required action
--------------------------------------------  ---------------------------------------------
Canonical item unreadable                     stop; report infrastructure failure
Project/client identity mismatch              stop; do not mint token
Drive 404 / Sheets 403 for known Sheet         share exact file with canonical SA; retry
Sheets API disabled                            enable in mgs-core-prod; retry same identity
My Drive upload quota failure                  use MGS-AGENTS; do not change identity
Shared Drive capability missing                correct membership/role with authorization
Canary write succeeds, restore fails           stop and restore before further writes
Any non-service-account selector               stop as configuration conflict
```

## Residue audit after cutover

Scan live scripts, profile skills, `.env` key names, Hermes jobs, root crontab, systemd units, `.secrets` and operational state files. Do not print values.

When Rodolfo asks whether **anything** was left behind, do not stop at active production roots. Perform both operational closure and retention closure across `work/`, `tmp/`, agent artifacts, archived skills, curator snapshots, local backups and encrypted off-site backups. If full disaster-recovery archives included `.secrets` while the retired credential existed, classify those archives as credential-bearing even though encrypted. Create and restore-test a clean replacement before requesting the Critical Subset confirmation needed to delete old remote backups.

Use `references/deep-google-auth-residue-and-backup-closure.md` for the full filesystem/process/backup sequence, neutralization patterns, continuous guard and final reporting contract.

The final state requires:

- no credential-bearing personal Google files;
- no active wrapper selecting a retired mode;
- no active skill instructing personal token setup;
- no cron/job/systemd consumer of retired utilities;
- historical Git/audit/backups clearly outside runtime;
- canonical selectors present and read back;
- exact consumers tested.

## Service Account replacement closure

When a project or Service Account identity changes, do not stop after validating the Shared Drive root. Permissions on individually shared My Drive Sheets belong to the exact old principal and do not transfer to a same-named identity in a new project. Rebuild the active file closure, probe every file with the new identity on Drive and Sheets, repair exact file permissions, run a reversible canary, and only then remove the old credential path.

Use `references/service-account-identity-replacement-permission-closure.md` for the complete cross-agent permission, residue-scan, fail-closed compatibility and evidence checklist.

## Verification checklist

- [ ] Canonical project and client email match.
- [ ] 1Password item read succeeds without exposing values.
- [ ] Shared Drive root and capabilities pass.
- [ ] Every active Sheet returns Drive + Sheets HTTP 200.
- [ ] One write/readback/restore canary passes after permission changes.
- [ ] All production selectors are `service_account`.
- [ ] Generic personal-auth helpers fail closed in every MGS profile.
- [ ] No active legacy credential file, job, cron, service or fallback remains.
- [ ] Work/tmp/artifact/archive residues are migrated or explicitly fail closed.
- [ ] Full off-site backups created during the retired credential lifetime are classified; a clean replacement is restore-tested before any Critical Subset deletion.
- [ ] Inventory, checkpoint, audit and REPORT-INFRA are updated.
