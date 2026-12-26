# Service Account and My Drive quota — MGS canonical rule

Google Service Accounts do not have personal Drive storage quota. Folder visibility or `canAddChildren=true` in a shared My Drive folder does not prove binary upload viability.

## MGS production behavior

- Existing Google Sheets may remain in My Drive when directly shared with `mgsagent@mgs-core-prod.iam.gserviceaccount.com`; preserve IDs, Forms, formulas and `IMPORTRANGE`.
- New automated file uploads must target `MGS-AGENTS` and have a real `driveId`.
- Consumers use only `service_account` and fail closed on every other selector.
- Do not solve My Drive quota by changing identity.

## Preflight

1. Fetch root/file metadata with `supportsAllDrives=true`.
2. For uploads require `driveId`, `canAddChildren`, `canEdit` and `canModifyContent`.
3. For an existing Sheet require Drive HTTP 200, Sheets HTTP 200 and `canEdit=true`.
4. Run a one-item or one-cell write/readback/restore canary.
5. Stop before downloading or processing a queue if the destination is a My Drive folder.

## Create a native Sheet under a verified Shared Drive parent

1. Complete the skill preflight. Freeze the intended dataset and authorization source with a single-writer checkpoint. Query `files.list` within the exact Shared Drive and parent, filtering active files by a request-specific `appProperties` marker. Consume all pages; reuse a single known match only after verifying its identity and current state. Stop on duplicate or incomplete results.
2. If there is no match and no unresolved create attempt, record the intent and call `POST https://www.googleapis.com/drive/v3/files?supportsAllDrives=true` through the canonical helper with `name`, `mimeType: application/vnd.google-apps.spreadsheet`, `parents: [approved_parent_id]`, and the same `appProperties` marker. Capture the returned ID. On an ambiguous outcome, reconcile by checkpoint ID and marker before considering another create; an empty immediate search alone is not proof the create failed.
3. Read the exact file back via Drive and Sheets. Verify the parent, `driveId`, native MIME, request marker, edit capability and the effective ACL before populating it. Read the actual initial tab ID, then write, read and clear a unique value in one blank cell. Verify it is blank again before restructuring the tabs. Follow **Replay-safe report publication** for the real data and final readback.

## Storage-capacity and migration assessment

1. Establish the current storage type through the canonical helper, using a read-only Drive scope for diagnosis. Read `drives.get(driveId, fields=id,name,restrictions)` and `files.get(fileId, supportsAllDrives=true, fields=id,name,driveId,capabilities)`. A root named `Drive` is not evidence of My Drive; use the actual `driveId` and `drives.get` identity.
2. Separate permission, ownership and capacity. Sharing a Shared Drive with a personal account or adding a shortcut does not move its storage consumption to that account. For My Drive, new files ordinarily belong to the creating identity, not the parent folder's owner; granting the Service Account Editor access does not let its new uploads consume the folder owner's personal subscription. Distinguish reading/downloading and permitted edits of existing files from creating new binaries or copies. Never broaden this upload limitation into a claim that the Service Account cannot access My Drive at all.
3. Treat a move, copy, ownership transfer and shortcut as different operations. Check the exact source/destination and Google organization restrictions before claiming a move is supported. Copies create new IDs; moving or transferring a folder alone does not prove child ownership, storage attribution or consumer compatibility. Do not present manual archiving as a complete automatic solution until future archive writes and retrieval through recorded lineage are designed and tested.
4. Check capacity before redesigning authentication. In Admin Console, inspect **Billing > Subscriptions** for the actual edition, license count and commitment, and **Storage** for pooled capacity, usage and user/Shared Drive limits. A displayed limit alone does not identify the edition or total organizational capacity. If the account-specific console was not inspected, state that gap rather than claiming a purchase is available to this tenant.
5. Compare an edition upgrade with the **Google Workspace Additional Storage** add-on using current official sources. Include pooled storage per licensed user, total recurring cost for the affected subscription, region/currency, promotional versus ongoing pricing and contractual commitment. Monthly payment does not necessarily mean a cancellable monthly contract. Do not hard-code prices into this reference or assume storage from a personal Google subscription can be pooled into Workspace.
6. Prefer expansion of the existing Workspace when it meets the need, because it avoids moving files and changing IDs or authentication. Present the technical conclusion first, the concrete affected operation second, and the least-disruptive recommendation third. For a follow-up asking why sharing is insufficient, explain the creator-versus-folder-owner distinction directly rather than repeating a broad migration warning.
7. Keep assessment read-only. Billing, ownership, permissions and authentication changes need their applicable approval gates. If an isolated architecture is later approved, inventory consumers and lineage, define rollback, run one bounded write/readback/recovery canary, and validate the exact consumers before claiming equivalent operation.

### Isolated cloud archive proposal — approval and proof gates

When Workspace expansion and a user's always-on computer are excluded, assess an isolated account-authorized Google Apps Script copy connector as a candidate, not as an active Service Account fallback. Require explicit approval for the separate architecture and initial account consent; preserve the agents' canonical Service Account and never restore retired OAuth artifacts. Keep the Shared Drive as bounded staging only if lineage and all real consumers can support archive IDs outside it.

For a copy-only pilot, use Drive's server-side `files.copy` rather than downloading video blobs through Apps Script URL Fetch. Verify effective account, target ownership, exact source ancestry, matching size/MD5 and unchanged source state. Use a single-writer lock, durable source-ID/checksum marker and a pending-before-copy sentinel; an ambiguous non-idempotent response without visible landed state must block instead of replaying blindly. Local contract tests are not Google deployment or copy proof. Require exact destination readback and retrieval with the canonical Service Account before reporting end-to-end success.

Keep deletion and scheduling absent from the first pilot. Trashing still consumes storage; permanent source cleanup needs its separate bounded Critical Subset confirmation, dependency checks and retention/recovery policy. A locked or unavailable protected login is an authentication blocker, not permission to extract a password into chat, use another identity, ask for a chat code or create an alternate token. Record the approved operational requirement separately from deployed capability so future sessions do not treat unattended operation as already active.

A Google sign-in rejection saying `This browser or app may not be secure` immediately after account identification is a browser-security gate, not evidence of wrong credentials or 2FA failure. Verify the exact Login username/standard-password presence safely, stop after bounded official-entry checks, and request one-time interactive sign-in/consent through a supported browser. Do not create a secret relay before a usable password stage, read a password exposed in a screenshot, choose an alternate saved password field without evidence, weaken account security or misrepresent initial manual setup as an always-on computer dependency.

The Apps Script management/execution API does not support Service Accounts (https://developers.google.com/apps-script/api/concepts). Do not request script Editor sharing with the canonical Service Account as a supposed remote-edit or execution path. Drive file permissions do not prove Apps Script API compatibility. When the owner supplies an Apps Script project URL, preserve its exact ID, mark ownership/content as unverified until read back, and guide the initial owner-side setup one step at a time. Enabling the Advanced Drive v3 service in a default Apps Script Cloud project enables its corresponding API automatically; do not request unrelated Cloud billing, API keys or global Apps Script API access merely for this service.

For a one-file archive pilot, read the source's ancestry and ACL with the canonical Service Account before asking the Gmail identity to copy it. Pin the exact source ID, parent, drive, size and checksum plus exact destination in the copy-only code. A directly shared file need not expose its ancestor folders; do not grant the whole archive merely to satisfy an ancestry traversal. Inspect existing permissions before creating a grant; if the destination account already has sufficient access, preserve it and report that no permission was added. Keep the bounded pilot-code scope distinct from any broader access that already existed.

For screenshot-only Apps Script receipts, do not treat OCR of opaque IDs as authoritative or repair lookalike characters. Resolve the exact copied file through the already-verified destination folder plus the approved source-ID/checksum property marker, require exactly one match, and use the API-returned ID for readback. Validate private ownership/parent/size/MD5 and stream both source and destination with the canonical Service Account to compare byte counts and SHA-256 without saving binary residue. Re-read the source metadata afterward. A successful one-file copy/retrieval is pilot proof only; require a real replay-reuse check and queue/consumer/lineage validation before calling unattended operation active, and never schedule the static one-file pilot as production.

### Official sources to refresh

- Shared Drive ownership and pooled storage: https://developers.google.com/workspace/drive/api/guides/about-shareddrives
- Service Account storage limitations and quota errors: https://developers.google.com/workspace/drive/api/guides/handle-errors#storageQuotaExceeded
- Ownership-transfer constraints: https://support.google.com/drive/answer/2494892 and https://developers.google.com/workspace/drive/api/guides/transfer-file
- Extra Workspace storage eligibility, purchasing and commitment: https://support.google.com/a/answer/12284220
- Current edition capacity and public prices: https://workspace.google.com/pricing.html

## Operational error

```text
DESTINATION_BLOCKED_MY_DRIVE_SERVICE_ACCOUNT:
The selected folder is outside a Shared Drive and cannot receive automated file uploads with the canonical Service Account. Use MGS-AGENTS. Existing Sheets may be shared directly with the canonical Service Account.
```
