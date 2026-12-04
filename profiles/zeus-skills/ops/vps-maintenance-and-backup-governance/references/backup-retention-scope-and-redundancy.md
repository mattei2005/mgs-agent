# Backup Retention Scope and Redundancy Audit

## Goal

Find all material backup/archive storage, explain what existing automation actually governs, and produce deletion candidates that are safe at an exact operational-set boundary.

## 1. Map storage classes without opening secret content

Inventory at first-level set granularity rather than dumping every child path. For each set capture:

- absolute path and type;
- file count and total bytes;
- oldest/newest mtime;
- symlink count and read/stat errors.

Include, when present:

- canonical backup roots and hidden secure backup roots;
- application update reports and profile tarballs;
- staging clones such as `repo`, `verify-repo`, `port`, clean-apply, and smoke checkouts;
- workdir backup folders and curator snapshots;
- report baseline/JSON backups;
- `/var/backups` as a separately protected OS-managed class;
- retired-agent or deactivated archives outside normal backup roots;
- offsite backup state separately from local disk usage.

For a size-only inventory, start with `df -B1` and `du -x -B1 -d 1 -- <backup roots>` in one invocation to locate dedicated local backup sets. Then scan the application workdirs and reports revealed by that census for standalone recovery payloads; prune already-counted roots, mounts, and symlinks. Classify generic names like `before.dump` using producer context and a format check: for PostgreSQL custom-format archives, compare exactly the first five bytes to `b'PGDMP'` without logging file contents. This identifies the format, not integrity or restore readiness. Build the additive total from one metadata ledger using `st_blocks * 512` and distinct `(st_dev, st_ino)` across both passes; count a root or its children, never both. Keep mixed or unclassified workspaces and offsite copies out of the confirmed local-backup total, and convert units only after summing exact bytes.

Define the counting unit before reporting an exhaustive backup inventory: distinguish complete VPS recovery points, operational recovery sets, individual backup files, empty containers and filename-only matches. Group the executive list by purpose while retaining every exact member in the detailed ledger; never present hundreds of small rollback entries as hundreds of complete VPS backups. Separate provider/offsite inventories from local disk usage because removing an off-host recovery point does not reclaim guest filesystem space.

Keep large metadata scans allocation-light: use `os.scandir`, one `os.lstat` per node, plain path strings and directory-boundary prefix checks in the hot loop; construct `Path` objects only for retained rows or selected candidates. Persist the metadata ledger before content hashing or remote probes so an expensive later phase can resume without rescanning the filesystem. After a timeout, check surviving processes and persisted phase artifacts before starting another scanner.

### Deep classification and bounded duplicate proof

Use this branch when substantial usage remains after a narrow cleanup or when directory totals mix test databases, dumps, inputs and evidence.

1. Refresh `df` block/inode usage and mount-bounded `du` for the largest roots. Descend into the dominant producer before recommending cache deletion or more storage; a completed cleanup receipt describes its exact lot, not the necessity of everything left.
2. Classify files without opening application data. Identify a complete PostgreSQL cluster only by `PG_VERSION` together with sibling `base/` and `global/`; prune nested database directories from cluster discovery so one cluster is not counted repeatedly. Separate cluster trees, database dumps/SQL, compressed and uncompressed archives, JSON/source material, dependencies and compact receipts. Resolve the production host independently before labeling local copies as tests; do not start old databases merely to classify disk usage.
3. Sum mutually exclusive classes with an inode-aware walk and retain per-set counts, allocated bytes, newest descendant time and errors. Keep a parent workflow's total as context only: its dumps and clusters are components, not extra savings to add to the parent.
   - Exercise the collector on a small scratch fixture before trusting a new accounting implementation: create a regular payload with `os.link` across two category roots, a second inode linked to a path outside the selected roots, and an outward `os.symlink`. Assert that cross-category blocks enter one shared bucket, the externally linked regular inode is not credited as releasable, and the symlink referent is never traversed. Apply hardlink-closure calculations to regular files, not directory `st_nlink`, whose count represents directory structure. Record fixture paths as analysis-created artifacts; a successful fixture proves the accounting algorithm, not consumer closure or deletion safety.
   - Do not infer that `candidate/private` or `stage/private` content was recursively copied merely from its location. Inspect the actual generator first: isolated tests may deliberately create new UUID PostgreSQL directories and recovery tar files there. Distinguish generated test state, copied evidence and byte-identical redundancy. If the owner is considering retirement of generated tests, preserve active consumers, explicit retained test families, source/fixtures and production; disclose loss of exact historical test state rather than calling it deduplication.
4. Find exact duplicates cheaply: select regular files under explicit candidate roots, record the size threshold and exclusions, group by logical size, and hash only size groups containing multiple distinct `(st_dev, st_ino)` identities. Pass paths as NUL-delimited input to `xargs -0 -r sha256sum --zero --` and parse its NUL-delimited output rather than splitting filenames on newlines. Before accepting each digest, compare its current device, inode, size, nanosecond mtime and ctime with the observation ledger; reading may change atime, which is not content drift. Group equal size/digest pairs by physical inode, retain the full private mapping and report actual files hashed separately from the much larger metadata scan. A thresholded result establishes duplicate potential only within that selection, not an exhaustive duplicate count for every scanned root.
5. Retain at least one eligible copy per digest group when estimating duplicate potential. Exclude blocks still held by external hardlinks; a conservative early estimate may credit only single-link candidate files. Split the potential by file class and state that it is already contained in the corresponding root/class totals. Recheck metadata stability and hashes when freezing the actual lot because an observation-time digest is not deletion-time validation.
6. Check process `cmdline`, `cwd`, `exe` and open descriptors against exact candidate roots. Distinguish a worker using an operational parent directory from a process consuming an isolated child database. Preserve parent state and live workers; absence of child references does not settle family/latest selectors, source inputs, immutable evidence coupling or recovery dependencies.
7. Treat byte identity as evidence of content duplication, not permission to remove a pathname. Choose retained copies by recovery and consumer requirements, not newest mtime alone; inspect importer/bootstrap code, checksum manifests and reconstruction helpers before selecting a duplicate for removal. Search the historical root and the loader symbols as well as the exact filename: a consumer may construct `root / relative_member` dynamically or verify every manifest member before reading its main input, so zero process hits or no literal full-path match does not establish independence. Preserve checksum-coupled members until the resident-layout dependency is resolved or a compatible recovery path is exercised; do not weaken the original manifest to manufacture eligibility. For unique old test state, separate an explicit retirement decision from a claim of proven deduplication and disclose what historical recovery is lost.
   - Resolve module roots inside copied `candidate`/`stage` trees before inheriting the enclosing run's ownership: a copied deployment helper can bind its own application root and another operation ID, not the outer run's dump. Classify its path composition and actual read/write role, retain the source/root-binding evidence, and fail closed on new or changed references rather than blanket-excluding clones. Match exact dump filenames with a token boundary; the substring `.dump` also matches `json.dump`/`json.dumps` and creates misleading consumer snippets.
   - Compare phase manifests and metadata sidecars independently even when all large payloads match another folder. Preserve nonidentical manifests and the parent directory; identical data exports do not prove duplicate audit state.
   - When recovery reads surviving primary files instead of a sealed archive, inventory every surviving path/digest as a mandatory recovery dependency and record the retired path's own metadata. Exercise reconstruction using only those survivors; a later cleanup must not retire the last copy without first validating a successor recovery set.
   - Classify literal path hits structurally before declaring a stage active or unused. Guardrail-test path fixtures and historical inventory `correction` fields can be provenance rather than filesystem consumers. Freeze the relevant fixture-function ASTs and field-role predicates, reject new/unclassified hits, and check process, import-selector, scheduler and inbound-link evidence independently. Do not suppress a match merely because the owning task is done; do not freeze an entire shared test file when unrelated added tests need not invalidate the classified functions.
8. Inspect the actual producers and cleanup policy alongside the dry-run. Verify whether name patterns and roots cover the dominant dumps, JSON, test clusters and archives. Distinguish installed prevention of recursive source copying from retirement of existing test state and recurring pre-import backups: one does not establish the other. Close with separate outcomes for classification, approved disposal and future accumulation prevention.

### Repeated pre-import database dumps

Use this bounded path for repeated local pre-import dumps or local copies individually mirrored at the production backup host:

1. Resolve the actual producer, its interpreter and remote backup helper from the live scheduler before importing its code; reuse that execution environment rather than guessing a Python environment or installing packages for the audit. Inspect the helper for side effects and invoke only its read-only transport operation.
   - Preserve the producer's canonical environment bootstrap when extracting only read-only transport functions. A helper's `secret()` can depend on a prior `load_env()` outside that function; verify the Service Account variable is present without printing it before the first CLI call. If resolution fails before SSH, retain completed local hashes/censuses, prove no transport executed, restore the same authorized bootstrap and resume only the missing remote phase. Do not rotate credentials, change vault permissions or replay business imports to repair an audit adapter.
   - Diagnose a failed remote read separately from SSH authentication: exercise a harmless transport canary, then bounded metadata inspection. If the original producer used `sudo -n` to read an exact private backup path owned by its database service user, reuse only that established read route; do not chmod/chown the backup, change credentials or permissions, or declare it absent merely because the ordinary SSH user cannot traverse its parent. Keep errors secret-safe but preserve exit status and a bounded error classification; a generic transport exception alone is insufficient diagnosis.
2. Test two independent redundancy routes. For duplicate local copies, group by size, compare SHA-256 within repeated-size groups and deduplicate inode identities. For individually mirrored local dumps, join each file to its own remote counterpart even when every local dump has a unique hash; zero local duplicate groups does not rule out remote redundancy. Keep both routes as candidates until consumer and retained-recovery checks pass.
3. Read the operation receipts to join each proposed local removal to its exact surviving local or remote file, size and digest. Through the canonical transport, recheck remote `sha256sum`/size and use the producer's `pg_restore --list` command to prove catalogue readability. Compare all selected counterparts, not a representative sample, and do not describe catalogue listing as a materialized restore.
4. Split completed imports from partial, blocked or pending recovery before selecting targets. Re-enumerate the producer's actual output family immediately before freezing the lot, then resolve the newest usable local fallback from its own successful receipt and retained counterpart—not lexical order or an old inventory alone. If a new file appeared after the reviewed census, record it separately as newly observed and preserved; do not silently change the original reviewed count or add it to the deletion set. Preserve ambiguous recovery cases until their own closure is proven; a generic success boolean can also describe a partial apply. For a completed import, require the producer's explicit full-applied status, successful apply and readback, no unresolved blockers, and matching cutoff and source digest across plan, result and readback. Resolve the latest local fallback from the producer's current successful-run pointer and verify it independently; leave it out of the candidate set. Preserve source attachments, import/idempotency state and compact immutable receipts. Confirm that future runs create new execution directories and do not reopen a selected historical local dump; check pending recovery jobs, exact executable references, processes and checksum-coupled evidence. A receipt's historical `local_copy` field is not a sufficient recovery route after removal: retain an explicit mapping to the surviving local or remote copy without rewriting the original receipt.
   - Run expensive retained-only recovery only after the local receipt, closure and consumer filters have selected exact candidates. For each remote counterpart, preserve the inspected native SSH flags, credential pipe and bootstrap; adapt only stdout decoding and bounded diagnostics. When capacity permits, recover the complete binary into an anonymous RAM file, verify external SHA-256 plus size/mode/owner/nanosecond mtime, then close the descriptor without creating a persistent payload copy. Catalogue readability and a reconstructed regular file are not a materialized PostgreSQL restore.
   - If a whole-file SSH read exceeds its window but the exact archive is readable, keep the approved SSH/auth route and read that same frozen file in bounded binary ranges, for example GNU `dd if=QUOTED_PATH bs=CHUNK_BYTES skip=INDEX count=1 iflag=fullblock status=none` through the inspected read-only transport. Cap concurrency and RAM, verify each index and expected length including the final short range, and hash the ranges in file order against the frozen full-file SHA-256. Recheck remote size and identity across the read; retry only missing ranges within that observation. Keep payloads in memory and put only proof metadata in receipts. Label a full transfer of one file as a transport canary, not as recovery of the lot or a running database restore.
   - Batch that reader into bounded groups and append/fsync one successful receipt per exact local-path → retained-provider binding. Before resuming, reconcile surviving processes and validate completed receipts against the frozen input ledger; reject duplicate, out-of-scope or mismatched entries and execute only missing members. Keep pre-removal and post-removal receipts separate: repeat recovery from retained inputs after approved removal rather than treating cached preflight success as post-action acceptance.
5. Freeze only the individual excess dump files, never their parent run directories. Build the retained validation set as a union keyed by exact pathname, reject conflicting expected metadata/digests for overlapping entries, and hash each unique retained payload once. Report cohort counts separately from that union: a fallback list can overlap the broader retained-file list and must not be added to it as distinct files. Apply the exact-manifest/validator/confirmation workflow; revalidate retained hashes and remote recovery before execution, then independently compare the unique journal paths/types/counts with the approved targets, confirm parent directories remain and measure the actual `df` delta.
6. Keep this one-time duplicate-copy removal separate from changing future import backup behavior or retention. Trace the actual call order from remote backup creation/reuse through local download/write, business apply, verification and exception/finally paths; a remote existence check can avoid a second `pg_dump` while still downloading the whole dump into each new local run. Compare the exact filename against the housekeeping regex and scan root rather than assuming a generic backup job covers it. Re-enumerate this producer family and label its current count separately from historical dumps in other workflows; a family-specific census does not replace the wider cohort.
7. When asked for accumulation prevention, specify a proposed eligibility policy before implementing automatic disposal. Identify the newest fully verified local fallback, preserve partial/blocked/ambiguous recovery cases, require successful new business readback plus current retained-provider proof before superseding an older complete copy, and preserve source attachments, idempotency state and immutable receipts. Treat an unreadable receipt or unavailable provider as preserve/unknown, not eligible. Choose the actual keep count and recovery classes from the approved scope; do not silently promote a recommended latest-one model to standing policy.
8. Validate a proposed policy in isolation before destructive activation. Use synthetic complete, partial, failed, missing-receipt and unavailable-provider cases; assert that only the intended complete predecessor becomes eligible and that no production file, scheduler, import or remote backup is changed. If an observation-only rollout is authorized, record would-delete paths and retained reasons without deleting. Report policy drafted, fixture-tested, observation deployed and destructive activation as separate outcomes; none certifies the others or authorizes deleting the historical stock. Preserve the exact-manifest confirmation for a one-time stock cleanup and the separate approval boundary for recurring destructive behavior.

## 2. Prove the policy scope

Read the housekeeping and safety scripts before interpreting their output. Record:

- scan roots;
- filename regex/glob;
- retention period;
- preserve-latest logic;
- special archive handling;
- empty-directory behavior;
- notification/reporting behavior.

Then run dry-run with a temporary log. A no-op means only that no object matched the implemented rules. Explicitly search for coverage gaps:

- legacy archive names not matching the current glob;
- whole backup directories rather than marked files;
- transaction backups without a retention rule;
- report/staging clones;
- safety archives governed by a different retention policy;
- system backups and protected archives.

Do not say “housekeeping is healthy” from cron presence or a successful no-op alone.

### 2.1 Dry-run confiável sob `set -euo pipefail`

O dry-run é um gate operacional e precisa terminar `rc=0` sem mutação. Dois padrões comuns produzem falso erro mesmo quando a classificação está correta:

- `producer | head -N | consumer` sob `pipefail`: `head` fecha cedo, o produtor recebe SIGPIPE e o script sai não-zero. Limite no próprio produtor (por exemplo, contador no `awk`) para que ele consuma a entrada inteira e encerre normalmente.
- `find "$OPTIONAL_ROOT" ... | wc -l` quando a raiz opcional não existe: com `pipefail`, o `find` retorna erro e aborta o wrapper. Teste `[[ -d "$OPTIONAL_ROOT" ]]` antes de contar ou remover.

Depois de corrigir, valide `bash -n`, execute com log temporário, confirme o resumo esperado e faça readback de que cada candidato ainda existe. Um wrapper mutante que retorna não-zero sempre exige readback antes de repetir, pois a falha pode ter ocorrido depois de algum efeito.

## 3. Use three deletion queues

### A. Eligible under current policy

Requirements:

- exact path or operational set identified;
- current policy clearly covers it, or it is a redundant legacy equivalent of a covered class;
- retained recovery artifacts validated;
- no active registered worktree/dependency;
- exact bytes calculated immediately before execution.

### B. Eligible only after policy change

Examples: shortening safety retention, changing keep-latest count, or introducing retention for DTR/report transaction directories. Keep these bytes out of the “safe now” total. A retention change is a separate script/config decision with its own authorization, fixtures, inventory, audit, and reporting.

#### Interpreting “keep only the latest backup”

Treat “latest” per independent recovery class unless the owner explicitly says otherwise. A profile/update archive and an operational safety snapshot protect different failure modes; one does not replace the other.

For a latest-one local policy:

1. Retain the newest validated profile/update archive and the newest validated safety archive—one per class.
2. Keep the active runtime rollback and offsite disaster-recovery retention separate; do not silently reduce either.
3. Resolve the retained recovery set from the latest validated activation receipt rather than selecting the newest directory by mtime. If it combines a control-plane tar archive with native per-profile snapshots, verify the archive's historical checksum and full listing, each snapshot manifest's recorded checksum and file sizes, and read-only SQLite integrity for every retained database. State exactly what this set covers; do not claim it preserves every file from an older full-profile archive. Validate a safety archive against its own manifest format: some manifests store `sha256=` and `size_bytes=` metadata plus an archive listing rather than `sha256sum -c` rows.
4. When a recurring retention change is explicitly in scope, change every producer and its operational description together. A common split is a housekeeping script for update archives and a separate safety-backup script for safety snapshots; updating only one leaves policy drift. For a one-time deletion request, freeze only the existing targets and report the remaining producer gap without silently installing future deletion behavior.
5. Put older archives and companion manifests in the same exact destructive manifest, with no parent/report-root overlap.
6. Report large `reports/` totals carefully: profile tarballs may dominate the root, so explain that deleting an old archive is not equivalent to deleting operational reports or logs.

The policy change and the immediate deletion remain Critical Subset operations and must be double-confirmed as one frozen operation set or as separately hashed sets.

### C. Protected or unique

Includes:

- latest/canonical archives;
- objects still inside rollback windows;
- singletons protected by preserve-latest rules;
- OS-managed backups;
- archives the user explicitly retained for future reference;
- snapshots containing unique databases, logs, state, or credentials metadata.

### Replacement preflight for local-backup consolidation

1. Build a coverage map by host and recovery class before choosing what to retire: short-term VM rollback, independently recoverable files and application state, remote production database, and any required historical restore point. Match the local set to the exact replacement that covers it; coverage of the current state does not preserve a unique earlier rollback point.
2. Read the provider backup/snapshot inventory through `hostinger-vps-operations`. Read `python3 scripts/mgs-offsite-backup.py status` for MGS offsite DR; project only full/quick status, generation, last attempt, restore result and health issues. Compare the restore receipt’s remote file ID with the candidate replacement’s ID. “Last backup uploaded” and “last restore passed” may refer to different generations; neither a healthy quick backup nor a listed provider recovery point proves that the latest full backup can replace local artifacts.
3. Before a new backup or restore drill, reconcile the active writer, lock and schedule; use free bytes on the actual staging mount and the canonical producer’s simultaneous component/container/ciphertext estimate plus reserve. Budget the restore workspace separately and allow an executor window that covers a previous real run. A small positive margin is not a promise of completion under concurrent disk writes. If a full run missed its historical point, preserve the original outcome; a later healthy full backup restores current protection, not the missed point.
4. Exercise isolated recovery of the exact retained generation at the layers the local set protects. Schedule an expiring provider snapshot near the actual change, using the approved control-plane route and verifying its timestamp and expiry. Then freeze one consolidated, non-overlapping local deletion manifest for the classes proven covered; leave other classes explicitly pending proof. Do not include provider/offsite objects in guest-space savings.

### 3.1 Freeze a destructive manifest for whole-VPS sweeps

A request to “scan the whole VPS and remove old/unimportant files” may include backups, caches, temporary test trees, staging clones, state snapshots, and package archives. Discovery authorization is not deletion authorization. Before the Critical Subset double-confirmation:

1. Scan metadata only across the whole filesystem while excluding virtual filesystems; do not open secret content. Classify backup-like objects separately from rebuildable caches, active runtime data, OS-managed state, and operational rollback sets.
2. Build an exact target list with no globs, broad name searches, parent/child overlap, symlink traversal, or mount crossing. Record each target's type, file count, logical bytes, allocated bytes, oldest/newest mtime, and any stat errors.
3. Use allocated bytes for the projected free-space result. Preserve logical bytes too, because sparse files, directory overhead, and concurrent writes can make the two figures differ. Treat a producer receipt’s `st_blocks` sum at exit as an observation, not the approval fingerprint: allocation can settle after the producer exits. Before confirmation, reconcile the same run identity, registered names, counts and current metadata/content, and freeze the fresh allocated bytes. After confirmation, require the frozen snapshot to match; keep any drift out of the execution path.
4. Record a protected/retained set explicitly: active runtime, frozen target, current rollback runtime, fresh activation backup, latest validated archives, audit/log/report evidence, Git repositories, live profile state, operational browser/model assets, and recent owner-domain backups outside the requested retention change.
5. Validate every archive that will remain and bind the offsite replacement proof to the exact retained remote generation: record its remote file ID, size and hashes, then require an isolated restore of that same object (or a later object that fully supersedes it). A healthy backup uploaded after the most recent restore test is not restore-proven merely because the older test remains inside SLA; keep the last local full archive protected until the exact replacement has passed restore.
6. Add execution preconditions: primary maintenance has already reached `activated_validated`; final REPORT-INFRA GET readback passed; no process uses a target path; all targets still match the confirmed set immediately before deletion; rollback artifacts named as retained still exist.
7. Canonicalize the exact path/action list and hash it. The confirmation must cite this target-set hash, entry/file counts, allocated bytes, current→projected disk use, retained set, and irreversible effect. Any path, size, or scope change— including a reduction—requires a newly frozen manifest and fresh confirmation.

A housekeeping dry-run that returns no candidates proves only that current filename/retention rules found nothing. It does not authorize an owner override such as “keep only the latest two” or deletion of unique snapshots; those remain Queue B/C until the exact manifest is double-confirmed.

If cleanup is sequenced after an update or cutover, do not delete first. Complete and independently validate the primary maintenance, preserve its minimum rollback route, and only then execute the already confirmed manifest.

### 3.2 Preflight the closure validator before deletion

Freeze and exercise the **same** validator that will close the cleanup before crossing the destructive boundary:

1. Give it a read-only/preflight mode that verifies current JSON keys, status enums, command syntax, service names, launcher/profile scope, retained paths, and evidence locations while skipping only the future `target absent` assertion.
2. Derive keys and accepted status values from the current canonical schema or a live bounded readback; never hardcode names or success literals from memory. Validate prerequisite coverage before writing expensive indexes or freezing a manifest: enumerate each evidence class and confirm that its paths, expected hashes and closure fields actually exist in the relevant index. Treat an absent prior digest as unindexed evidence, not content drift or a verified match; establish its real baseline from the canonical source when authorized. Preserve partial outputs under their original names if preparation fails, and use a separately named successor rather than overwriting them. A guessed schema can leave a correctly executed deletion stuck behind a validator that was never runnable.
   - Preflight the independent preservation validator as well as the frozen executor. Derive regular-file comparisons from the manifest's complete metadata key set instead of a handwritten subset: for an inspected schema whose keys map directly to `os.stat_result`, compare `{k: getattr(os.lstat(path), 'st_' + k) for k in expected}` with `expected`, rejecting unsupported keys explicitly. Include nanosecond ctime when frozen; omit atime from the original stability contract because reads can change it. Use each node type's own schema: stable directory identity/ownership fields must not inherit regular-file timestamp checks after approved child removal. A truncated projection can fail only after the irreversible action even though the retained files are intact.
3. Hash the validator beside the destructive manifest before confirmation. At execution, verify both hashes, run preflight again, write the audit-start boundary, delete each exact target once, and run the already-proven post-action mode.
4. Keep irreversible acceptance independent from ancillary governance parsing: first prove exact target absence, retained recovery paths, observed `df` delta, runtime/services and real profile smokes; then update inventory/checkpoints/reporting. If an ancillary parser fails after deletion, preserve the deletion result and classify **governance closure** as blocked—never retry `rm` or describe the filesystem action as uncertain.
5. Make profile scope explicit in smokes. A default/root probe and named production profiles are separate checks; environment inheritance must not let one profile masquerade as another.
6. Exercise every audit-boundary formatter with the actual approval schema before reserving execution or mutating sources, not only the read-only verifier. `dict(thread_id=..., **approval)` raises when the approval already contains `thread_id`, potentially leaving an execution marker with no audit event or source effects. Validate reserved-field consistency, construct the payload by an explicit mapping merge with canonical actor/thread/action fields, and test both the real approval-shaped positive and a conflicting-field negative. After such a failure, preserve the original marker/output and first prove exact target existence plus journal/result state; never replay the original executor blindly or claim that a start marker proves deletion. Keep frozen manifests and validation predicates unchanged when diagnosing ancillary serialization.

#### One-time canary in a finished test workspace

1. Start from a successful run receipt written after resources closed. Keep it outside the workspace, bind it by hash to the exact registered artifacts, and confirm no process or mount uses them. Freeze the workspace device/inode, the exact target children and their fingerprints. Reject any unexpected child; never remove the workspace itself or run a glob over neighboring executions.
2. Preflight the same write boundary used for execution. For a Linux workspace canary with Bubblewrap, use `--unshare-all --die-with-parent --ro-bind / / --dev /dev --proc /proc --tmpfs /run --bind "$run" "$run" --cap-drop ALL --chdir "$run" --clearenv` with an absolute interpreter. Only the approved workspace is writable on the host filesystem. Open a known target with `O_WRONLY|O_NOFOLLOW` without truncating, creating, or writing; require that the same probe against the retained receipt and a protected file outside the workspace is denied. Read hashes and target fingerprints back unchanged. This proves the mount boundary, not that anything was deleted.
3. After exact owner confirmation, recheck the manifest, receipt and executor hashes, then execute once under a lock and a create-only start marker. Anchor removal to an opened `O_DIRECTORY|O_NOFOLLOW` descriptor for the verified workspace. For Python, require `shutil.rmtree.avoids_symlink_attacks` before `shutil.rmtree(name, dir_fd=fd)` for a tree; use `os.unlink(name, dir_fd=fd)` for a regular file. Recheck the exact children before mutation and reject replay before any removal.
4. Read back exact target absence, preserved workspace identity, and the unchanged receipt hash from outside the sandbox. Measure available bytes immediately before and after the actual removal. Record the result as a one-time canary; recurring activation has a separate scope and gate.

#### Protected-baseline drift after approval

Use this branch when the frozen preflight fails on a retained file rather than a deletion target. This is a revalidation procedure, not evidence that deletion succeeded.

1. Read execution-start markers, the per-target journal and exact target existence before retrying; a failed wrapper may have written already. If no destructive boundary was crossed, record the native approval as received but execution not started.
2. Compare every protected digest and return only mismatched paths and old/current hashes. Separately verify the complete deletion path/action list, counts and target fingerprint, so a changed protected configuration is not mislabeled as a new cleanup target.
3. Attribute the changed file through audit, inventory, the exact REPORT-INFRA embed and Git, then session history only if still needed. For structured configuration, parse both versions and report changed key paths and live/mirror typed equality, not their values. Do not redact a raw diff by splitting each line at a colon: multiline YAML scalars can expose whole prompts before that separator and swamp the diagnostic output. Preserve byte hashes separately because semantically equal YAML can serialize differently.
4. Preserve the authorized live change. Never restore an older protected configuration, omit its hash check, substitute an in-memory relaxed manifest or patch the frozen verifier merely to make the approved deletion pass. Unattributed or conflicting changes remain blocked; attribution does not itself satisfy the frozen predicate.
5. If the hard-bound baseline must change, retain the old manifest, checksum, verifier and approval unchanged; prepare a separately versioned successor with an explicit predecessor link. Refresh only proven baseline/continuity fields, programmatically compare the rest against the original, and rerun the real read-only preflight, retained-only recovery, scope/count/fingerprint negatives and missing-new-approval rejection. Do not copy the old approval into the successor or count these tests as destructive acceptance.
6. Update the specific lot checkpoint, parent checkpoint and inventory to the same successor and gate; supersede obsolete pending pointers so another resumption cannot execute the old plan. Explain the blocker once in plain language: approval received, nothing deleted, exact authorized concurrent change identified, same targets or actual target changes, tests passed and the precise renewed confirmation required. Keep estimated savings distinct from observed savings, which remain zero before execution.

## 4. Validate what remains

### Interrupted encrypted restore: verified input reuse and isolated replay

Use this sequence for a large remote encrypted backup whose isolated drill is interrupted by transport or execution limits. Treat recovery of the drill and eventual disposal of its workspace as separate outcomes.

1. **Bind the exact remote generation.** Freeze its file ID, size, native hashes and managed metadata. For an ownership/location migration, also capture the first independently verified post-move timestamp, owner/ACL, destination ancestry and preserved source staging. Check the current parser before invocation: `python3 scripts/mgs-offsite-backup.py restore-test --help`; the basic drill is `python3 scripts/mgs-offsite-backup.py restore-test --remote-id EXACT_ID`. Do not add flags copied from another CLI.
2. **Budget the complete workspace lifecycle.** Measure free space and use manifests/archive headers to estimate ciphertext, decrypted outer container, extracted component archives, profile/application imports and database work separately. Include retained interrupted trees and any new replay destination. If expansion is unknown, inspect the decrypted archive headers before extraction rather than assuming its compressed size bounds the restore. Keep the work under the active profile scratch with private permissions; plaintext recovery data and imported keyrings are sensitive even when the remote backup is encrypted.
3. **Select execution before the long stage.** Compare previous drill duration with the actual transport window. When the drill can outlive it, use a silent tracked process, keep output in a bounded/private log and consume its final result manually before delivery. A larger requested timeout is not evidence that the surrounding transport will honor it. A wait-window expiry while the process remains running is not a restore failure and must not trigger a second writer.
4. **Reconcile interruption before retry.** Inspect the exact process tree, restore-state timestamps, workspace contents, import markers and current free space. Do not promote the previous PASS, assume the process died, or start another complete download. Preserve partially completed outputs and distinguish the stages proven by control flow from checks that still need a new result.
5. **Prove that preserved inputs are reusable.** Recompute the ciphertext's full size/MD5/SHA-256 against the frozen remote object. To reuse a decrypted bundle without replacing it, decrypt the same ciphertext to a hash stream through the existing protected test keyring and compare that digest with the preserved bundle's SHA-256; require successful decryption as well as digest equality. For example, use a pipeline with `set -o pipefail`, `gpg --homedir "$TEST_GNUPGHOME" --batch --decrypt "$CIPHER"` and `sha256sum`, keeping diagnostics private. Compare every preserved extracted component to its corresponding archive member, then apply the canonical component size/hash checks. File presence or archive listing alone is not content equivalence.
6. **Reuse validators, not an invented success receipt.** Keep the canonical restore checks as the source of acceptance. A bounded resume adapter may replace only proven-complete acquisition/extraction steps; bind it to the current script hash, require each replacement anchor to match exactly once, preserve both versions and fail closed on code drift. Do not patch production code merely to skip failed checks. If completed import results were lost, run fresh isolated imports into a separately budgeted destination rather than fabricating their results from marker presence or overwriting the failed evidence. Set each child import's isolated `HERMES_HOME` and remove conflicting inherited profile selection only in that child execution environment.
7. **Read back a new acceptance result.** Require all canonical checks to return actual results, verify the exact remote ID/hash again, and record the resume mode and reused-input evidence. For a move pilot, require the new PASS to be later than its first post-move verification. Separate PostgreSQL dump listing from actual database materialization; an unrequested materialized database or production restore is not part of the drill. Retain the compact receipt outside the temporary workspace.
8. **Close execution, then classify disposal.** Consume the process exit and ensure no restore writer remains. Stop only the test-owned helper daemon after its final use. Account for original and replay workspaces together, label them as artifacts created by the operation, and apply the existing exact-target cleanup/confirmation workflow rather than deleting preserved failure evidence implicitly. Keep encrypted originals, production profiles, source staging and compact validation evidence outside the deletion scope. A recovered drill does not itself prove automatic archive recurrence or authorize retention changes.

For large cleanup inventories, build the detailed per-file ledger outside the auto-versioned tree first. Keep a compact canonical index with target/counts/allocated bytes, semantic target fingerprint, compressed-ledger path and both compressed/expanded content hashes. Verify decompression reproduces the exact original ledger before superseding a bulky JSON representation; compression must not change the target set or discard rollback evidence.

### Bounded application-test trees: code recovery is not database recovery

For a fixed list of application test/staging directories, use one result row per exact target and finish with the same target count as the input manifest:

1. Collect metadata without following symlinks or crossing devices. Classify database clusters and dumps separately from source clones, reports and configuration; extension counts alone miss PostgreSQL cluster files with numeric names.
2. Resolve the review-window start from the validated release/task closure in audit or inventory, using the target's own authority/release identity. Never use a loose substring match against another release or substitute descendant mtime for closure; otherwise a newer related release can reset the wrong target's age.
3. Check process `cwd`/`exe`/`fd`, resolved service commands, schedulers, active control-plane sources and inbound symlinks. Report zero matches as `no references detected in the checked sources`, not as proof that the tree contains no unique state.
4. Verify retained code versions against the publication manifest with shell-generated `sha256sum`. Search current canonical files, then `git log --format=%H -- <path>` and `git show <commit>:<path>`, then retained release-journal backups outside the target. Match the journal's recorded hash and hash the actual backup; a retained `.before` file from a later release can preserve the exact earlier published version missing from the current checkout. Record source path/commit and unmatched versions without emitting financial values.
5. Verify that original inputs, schema, stage driver and compact test/publication evidence remain outside the deletion target. Keep this as **code/input recovery evidence** only: matching source hashes and retained input files do not certify the full state of an old test database.
   - Resolve finite dynamic path selectors from their allowed inputs: a retained helper opening `stage-` plus a phase in `baseline/candidate` consumes both exact roots even if neither full leaf occurs literally. Inspect the source without importing or executing the application. Distinguish that reader from timestamp/UUID factories creating fresh roots, and require each historical root's own acceptance binding before promoting a family-level PASS to exact-run provenance or state recovery. Save the selector/allowed-value evidence; zero literal hits alone does not close this predicate.
6. Establish database-state redundancy separately through existing exact restore/reconstruction or comparison evidence. If further isolated validation is needed and authorized, validate the exact retained inputs and version in isolation; never boot the old cluster against production or expose financial rows merely to justify cleanup. If that proof is outside the approved review scope or remains absent, preserve the database tree and state the unproven predicate explicitly.
7. Aggregate classification and bytes programmatically. If the approved review permits preservation and no target passes every disposal predicate, close with all targets preserved, zero eligible reclaim, zero deletion and no destructive confirmation pending. Update checkpoints and the active result pointer so earlier metadata-only manifests remain historical rather than an apparently open cleanup request.

### Partial file-only retirement from mixed staging trees

Use this branch when only some historical code/cache files have exact retained recovery; do not require or imply eligibility of their enclosing directories.

1. **Map each covered file to a retained provider.** Record original metadata and SHA-256, plus either a surviving file outside every candidate tree or an exact retained Git repository/commit/member/blob binding. Require the pinned commits to remain reachable from the retained ref and read every required blob; register both provider classes as mandatory recovery dependencies. Preserve uncovered bytecode as well as uncovered source—an extension or a newer working installation does not prove recovery of the historical bytes.
2. **Exercise the combined retained-only reader.** Feed surviving-file bytes and pinned Git-blob bytes through the same bounded materialized-RAM checks described above. Assert that no provider belongs to the target set, compare reconstructed size/digest/mode/ownership/nanosecond mtime, and report source-payload reads separately. Repeat both the frozen gate's recovery and the independently bound reader after target absence; file recovery is not a runnable historical-environment test.
3. **Freeze the complement before unlinking.** Enumerate all non-target files and directories under the reviewed roots. Hash and fingerprint surviving regular files; record directory path, device, inode, mode and ownership. Compare those stable directory fields after execution, not directory mtime/ctime, because removing an approved child legitimately changes parent timestamps. This proves preservation of the mixed tree without silently authorizing empty-directory removal.
4. **Measure the destructive interval, not the whole validator.** Finish expensive read-only recovery and consumer checks first, then capture free bytes immediately before the first unlink and again immediately after the last unlink, before post-recovery, profile smokes or reporting writes. Keep this global filesystem delta separate from inode-aware projected reclaim and a fresh delivery-time disk reading; concurrent writes still prevent attributing the entire delta to the lot.
5. **Close exact paths and retained dependencies separately.** Require journal length and its unique path set to equal the approved manifest, every target absent, and the frozen complement unchanged. For versioned targets, obtain one remote tree listing with `git ls-tree -rz --name-only REV`, parse NUL-delimited paths and intersect it with the approved relative-path set instead of issuing a Git process per retired file. Preserve the recovery map and provider registrations after removal, and supersede proposal-only checkpoint pointers without modifying the frozen historical manifest.
   - Verify replay protection without risking a second mutation: inspect the real entrypoint first and require its existing-start-marker rejection to precede every source write/unlink. Only with that ordering proven, hash the journal, start marker, filesystem result, manifest and executor, invoke the already-completed gate, require its specific replay-blocked result and unchanged hashes, and recheck target absence. If the ordering is not proven, exercise replay rejection with mocked destructive operations instead; a generic nonzero exit does not prove idempotency.

### Conditional dashboard-safe cleanup: tests and imported-report material

Use this sequence when the owner permits local cleanup provided the live dashboard and its saved data remain intact:

1. **Resolve the real workloads and protection boundary.** Identify the live application/database host, data directory, service commands and scheduler consumers before bulk hashing. Resolve profile, memory/session and browser roots independently. A different production host is strong isolation evidence, not proof that local source or recovery files are unused. Compare resolved paths in both directions: reject a target inside a protected root or an ancestor that would contain that root.
2. **Trace the generator, then enumerate its output.** Search the actual test sources for creation and reuse paths, for example `randomUUID`, `openDatabase` and `dumpDataDir`. Establish whether a run creates a fresh isolated directory and test-only archive or reopens existing state. Enumerate complete clusters by `PG_VERSION` with sibling `base/` and `global/`, pruning their descendants; accept filename/UUID families only after proving their producer. Select exact cluster/archive children, not the enclosing `candidate/private` tree, so code, fixtures and receipts remain.
3. **Resolve reuse and retained families.** Check processes, executable references, schedulers, pending recovery and prefix/latest selectors. Recover explicitly retained test roots from the latest applicable validated receipt; do not reconstruct the keep set from memory or a fixed count. Keep evidence-linked or still-consumed families outside the lot. Reconcile the owning task's closure without waiting for the entire product initiative to end when that is not its retention requirement.
4. **Choose the correct disposal argument.** For deduplication, record identical/different/missing comparisons against actual retained sources. A missing source is not proof of globally unique content, and identical template files do not prove whole-cluster redundancy. If the decision is instead retirement of old generated test state, stop trying to prove every old cluster identical: preserve production, source/fixtures, required family state and compact provenance, then explicitly disclose that the exact historical test state will be lost. Current tests can generate new databases without reconstructing the old state.
5. **Keep source-import authority separate.** Permission to discard imported e-mail material covers the named local attachments and pre-import dumps, not SQL deletion of imported facts or mailbox deletion. Preserve import/idempotency state, source lineage and surviving recovery mappings. Keep a one-time test retirement separate from future test cleanup, backup cadence or retention; leaving the producer unchanged can recreate the residue.
6. **Freeze and exercise the exact gate.** Build one non-overlapping manifest with target-root counts, descendant file counts, per-class allocated bytes, retained paths, source-generator hashes and the same verifier used for execution. Apply the full inventory reference's hardlink, mount, symlink and metadata rules. Exercise read-only success, scope/count drift, metadata drift and missing-approval rejection without deleting real targets; verify their fingerprints remain unchanged. Show projected reclaim and disk usage as projections, bind the new owner confirmation to this lot, and never reuse approval of an earlier duplicate-copy lot.
7. **Capture preservation evidence immediately before deletion.** Fingerprint retained test roots and source inputs. For agent-memory/profile reassurance, hash selected non-secret static control files such as SOUL, config and memory text, and record that no target intersects live state or browser roots. Do not demand byte identity of an actively written session database merely because normal conversation or smoke activity updates it. For the financial application, use a bounded read-only transaction on an explicitly selected set of protected production tables; save only row counts and deterministic aggregate digests, not financial rows or credentials. For PostgreSQL, a per-table expression such as `count(*)` plus `md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' ORDER BY md5(to_jsonb(t)::text)), ''))` can provide an order-independent fingerprint; run it inside `BEGIN READ ONLY` with a statement timeout and a size-appropriate table allowlist. This proves only the checked tables, not every UI behavior.
8. **Execute once and validate independently.** After native owner-confirmation readback, rerun the frozen preflight and record the audit-start boundary. Delete only its exact targets, journal partial effects and never replay a destructive command to repair a failed post-check. Measure the immediate filesystem delta; verify all targets absent, retained roots/input/control hashes unchanged, protected production fingerprints unchanged, services active and gateway PIDs preserved. Run profile-scoped config and bounded no-tool availability smokes. Reconcile unexpected mutable-state or table differences against authorized concurrent writers before attributing damage or retrying anything.
9. **Close the lot, not the whole reorganization.** Complete inventory/checkpoint/report readback and scoped Git synchronization using the full inventory reference. Seal the result checksum only after transport fields and final status are recorded. Report the observed savings and a fresh delivery-time disk/free-space reading, with a short preservation verdict. Keep other candidate classes and future producer retention explicitly separate.

### Mixed maintenance roots and streamed historical-archive comparison

Use this branch when an old maintenance root mixes package rollback, expanded verification trees, profile archives and compact evidence.

1. Partition one same-device, no-symlink-following metadata ledger into mutually exclusive classes before estimating reclaim. Count root directories separately from pointer files and other entries; a maintenance directory is not a whole-VPS recovery point. Reconcile the class sum to inode-unique occupancy, including directory blocks and a separate shared-hardlink bucket.
2. Persist that ledger before expensive checks. Hash regular files with a NUL-safe shell pipeline such as `xargs -0 sha256sum --zero`; retain hashes privately, then repeat payload and metadata checks after inspection. Exclude access time from the stability comparison because reading can legitimately update it.
3. Resolve retained archives and their expected hashes from the applicable recovery receipt before comparing contents. Check the actual compression format: use `gzip -t` plus complete `tar -tzf` for gzip, or `xz -t` plus complete `tar -tJf` for xz, and check each exit code. Bind the archive, source manifest and recovery reader by their recorded hashes; integrity success alone does not establish redundancy.
4. Build a `(logical size, SHA-256)` lookup from regular-file rows of a fully verified retained manifest when one exists; directory rows need no payload digest. Join candidate hashes to this index before widening discovery or repeatedly decompressing historical archives. Verify the identified archive member's actual size/digest through `tarfile.open(path, 'r|gz')` or `'r|xz'` and bounded `extractfile(member)` reads. Without a verified manifest, stream each retained source once and persist its digest index. Reuse an index only while the archive/manifest/reader hashes still match the verification receipt; a filename or stale PASS is not that binding. Keep cheap scope/count rejection before expensive archive replay in negative tests. Repeat retained-only replay after source deletion rather than presenting the cached pre-deletion result as recovery proof. Save member counts, matched/unmatched payload counts and logical bytes; do not add overlapping snapshots' differences as distinct historical facts or open SQLite merely for byte-level coverage.
5. Treat a digest-set match as payload coverage only. Before claiming path-preserving reconstruction, map every original member to a retained source and verify pathname, multiplicity, member type, symlink target and required metadata. Report nonmatches as not covered by the compared sources, not globally unique or lost from live history; classify their contents only as specifically as the available evidence permits.
6. Close classification separately from retirement. Preserve unresolved historical members and checksum-coupled evidence, keep occupied bytes distinct from frozen eligible reclaim, and describe preservation/repacking as a proposal until exercised. Retain a separately requested broad cleanup as pending rather than silently converting unproven replacement into permanent retention; distinguish the preservation decision from later exact deletion confirmation.
7. For authorized consolidation of a mixed historical root, preserve original archive bytes as well as loose files, pathnames, ownership, modes, nanosecond mtimes and symlink targets in a private self-contained set. Validate a separate portable recovery reader against every real member and materialize only a small synthetic metadata/hardlink/xattr fixture when a full real-layout restore is not needed; report streamed byte recovery separately from a materialized real restore. Protect the archive, manifest and recovery utility with shell-generated checksums and negative tests for corruption, overwrite and scope drift. GNU tar `-xO` emits regular payload members but does not repeat hardlink payloads: construct its expected concatenation in archive payload order and verify every logical hardlink separately, using a fixture before the real run.
8. Measure net consolidation benefit before requesting deletion: already-compressed package/profile archives can dominate a mixed root and compress only marginally. Distinguish source-root occupied bytes, new retained-set occupancy, gross space freed by a later source retirement and net reduction versus the pre-preservation baseline. Never present deletion of roughly a gigabyte of originals as a gigabyte of net savings when the new recovery set retains most of it; do not count operation-created fixture/evidence residue as pre-existing reclaim.

### Expanded backup copies inside a retained recovery set

A mixed local backup root can contain compressed recovery, expanded preparation/plugin copies, native snapshots and compact evidence. Review it in this order:

1. **Resolve the object and closure.** Prove that the candidate is a historical local copy, not the live installation, webroot, profile or database. A historical manifest's completed/deleted status explains the original task; it is not a fresh check of the remote site's current state. Preserve current restore consumers and any snapshot families with unresolved state.
2. **Locate retained coverage.** Use the verified manifest/member-index procedure above to find an existing replacement. Match each selected regular payload by streamed size/SHA-256 and each link by target without following it. Extra retained members are permitted: describe directional subsumption rather than claiming identical trees. A Git blob-existence hit remains only a candidate until retained reachability/readability is proven or the bytes are independently preserved.
3. **Compact only when justified by the authorized preservation scope.** If no replacement covers the expanded copy, preserve its complete required historical bytes and metadata before proposing retirement. For a file-only historical backup, a private GNU pax archive can be made with `tar --format=pax --acls --xattrs --xattrs-include='*' --numeric-owner -cJf "$ARCHIVE" -C "$PARENT" "$BASENAME"`, paired with a per-node manifest and independent reader. Keep credentials/private contents out of outputs. Route live databases and profile snapshots to their coherent-snapshot procedures instead of blindly applying this tar recipe. Count the new archive, manifests and probes as analysis-created occupancy, not pre-existing reclaim.
4. **Exercise the retained-only recovery layer.** Check every required member's bytes, pathname, type, ownership, mode, nanosecond timestamp and link mapping against the source manifest; compare source metadata again after inspection. Verify archive integrity/full listing and coherent DB integrity where applicable. State whether acceptance was streamed reconstruction, a materialized isolated layout, or a real application restore; one does not prove the others.
5. **Freeze the smallest independent lot.** Select only the covered expanded child or individual duplicate file, leaving parent directories, historical manifests, compact evidence, native latest snapshots, patches, other backup families and live symlink referents intact. Store an explicit original-path → retained archive/member/metadata recovery map without rewriting an old manifest to imply its expanded path still exists. Register both new and pre-existing archive dependencies so later cleanup cannot remove the recovery base. Recovery of an old workflow may now require reconstructing the expanded path first.
6. **Revalidate consumers and execute only after the exact gate.** Check processes, scripts, schedulers, dynamic selectors and inbound links. If active recovery still requires resident expanded paths, or an immutable evidence contract remains unsatisfied, preserve the candidate until that dependency is resolved. Exercise scope/count/fingerprint/missing-approval rejection without deleting real targets, then request the frozen confirmation. After deletion, repeat retained-only replay and preservation checks. Never add older differing snapshots to this reclaim amount without their own subsumption or explicit-retirement gate.

### File-only preserved captures: bounded materialized RAM recovery

For a small, frozen list of large historical regular files, validate real retained-only recovery without manufacturing another persistent full-size copy:

1. Bind the exact source list, external SHA-256 values and metadata to the native preservation approval. Reject source symlinks, mounts, unclassified xattrs or source drift. Keep the private bundle outside the watched repository with a path/metadata manifest, portable reader and external checksums; retain every original until its separate destructive confirmation. Capacity-gate archive worst-case occupancy and a reserve before creation.
2. Use a path-preserving GNU pax archive and verify compression integrity, complete listing and native `tar -dJf ARCHIVE -C ORIGINAL_PARENT` comparison independently from the portable reader. Verify every regular member's size, digest, mode, owner/group and nanosecond mtime. Record ctime, device and inode as provenance, not metadata that can be recreated by an ordinary restore. Do not drop unsupported ACL/xattrs to make validation pass.
3. When RAM headroom is sufficient, materialize one actual retained archive member at a time into `os.memfd_create`, write and flush all bytes, apply/verify `fchown`, `fchmod` and `os.utime(fd, ns=...)`, then hash the materialized descriptor through external `sha256sum /proc/self/fd/<fd>` with `pass_fds=(fd,)`. Recheck capacity before each file and close the anonymous descriptor after verification. Read only retained bundle inputs, never source payloads, during this recovery test. This proves real regular-file recovery in RAM and avoids a disk-sized validation residue; it is not a SQLite connection recipe, PostgreSQL restore or application recovery.
4. Exercise the same portable reader with a small synthetic filesystem fixture and negatives for corruption, reduced scope, unsafe/duplicate members and overwrite before trusting it for real inputs. Keep fixture and real acceptance receipts separate. Repeat all original hashes/metadata afterward and report the actual demonstrated layers: streamed bytes, materialized RAM files, synthetic disk layout, or a full real disk/application restore.
5. Account separately for the original occupied bytes, newly retained archive/reader/manifests, analysis-created fixtures and potential later net reclaim. A preservation-only approval frees zero original bytes. Prepare any subsequent deletion verifier independently, preserve old evidence/manifests and state that historical replay may first require reconstruction of the old pathnames.

### Live-profile rollback archive before a runtime cutover

Do not blindly compress every live profile subtree when the runtime update changes only the Hermes code and control plane. Browser profiles, work/artifact trees, state-snapshot stores, caches, LSP environments and open sockets can turn a small rollback archive into a multi-gigabyte moving target; interruption may leave a large file that exists but ends in gzip/tar EOF.

1. Place the archive under the protected backup root with directory mode `0700` and archive/manifest mode `0600`; never print `.env`, auth or credential content.
2. Build an explicit control-plane allowlist for each active profile: `.env`, `auth.json`, `config.yaml`, `SOUL.md`, profile/Honcho/channel metadata, `cron`, `skills`, `memories`, `state`, `gateway`, `platforms`, `scripts`, `hooks` and profile plugins when present. Preserve bulky browser/model/work/session assets in place or through their own recovery class unless the planned mutation touches them.
3. Enumerate SQLite files recursively inside the control-plane allowlist before archiving, not only top-level `state.db`: cron execution/delivery/notepad ledgers can be nested. Snapshot each live database through SQLite's backup API, require snapshot `PRAGMA integrity_check=ok`, exclude live WAL/SHM companions from tar, and record preserved zero-byte noncanonical files separately. If a valid first archive omitted a nested ledger, preserve it and create a separately validated supplemental archive; freeze both as one recovery set rather than silently claiming complete coverage or rewriting historical checksum evidence.
4. Use `tar --warning=no-file-changed --ignore-failed-read` over the explicit existing paths so live socket entries are skipped without widening the archive; a warning is not success by itself.
5. Require all four gates before cutover: `gzip -t`, a full `tar -tzf`, shell-generated `sha256sum`, and `sha256sum -c` readback. Archive presence or a plausible byte size proves nothing.
6. If any integrity gate reports truncated gzip or tar EOF, classify the object as an invalid partial, preserve it until a separately confirmed exact deletion manifest, and create a new validated successor. Never use the partial as rollback evidence and never delete it incidentally while retrying the backup.

Before deleting an old tar archive, validate every archive that will remain:

```bash
tar -tzf /exact/retained/archive.tar.gz >/dev/null
```

Match the validation criterion to the retained artifact's purpose. A **pre-repair rollback snapshot may intentionally preserve the defect being repaired**; do not require it to pass the post-repair integrity gate. Instead:

1. read its manifest/purpose and expected pre-repair signature;
2. verify every recorded file hash and byte count;
3. verify unaffected invariants such as foreign keys or schema readability;
4. confirm that the known defect signature is exactly the expected one, with no additional corruption;
5. validate the repaired live database separately with the full post-repair integrity gate.

If an over-strict precondition aborts before deletion, confirm from audit and filesystem readback that no side effect occurred, correct only the validation model, then rerun the exact frozen target. Never interpret an expected pre-repair defect as evidence that the rollback artifact is unusable, and never retry a destructive wrapper without first checking whether the target already changed.

Preserve compact evidence—patches, hashes, manifests, final reports, and logs—when only bulky source clones or node_modules-like staging are redundant.

For update evidence directories that contain nested `verify-checkout*` trees, target only those nested trees rather than the parent evidence directory. Before classifying them as removable:

1. prove no process, service, cron or script resolves into the tree;
2. prove the tree is not a registered worktree;
3. hash the patch/result reproduced there and require an identical canonical copy outside the target;
4. retain the parent verification text, patch checksum, logs and final result;
5. compute inode-aware reclaim for the exact nested trees, not the apparent size of the parent.

### Reconstruct modified code copies before retiring them

Use this branch for obsolete nested code reproductions inside an update-evidence root, not for live runtimes or historical profile databases. A dirty checkout need not be discarded blindly or preserved in full when its exact code can be recovered compactly.

1. Inventory each copy with `git rev-parse HEAD`, `git diff --name-only HEAD -z`, `git ls-files --others --exclude-standard -z` and `git ls-files --others --ignored --exclude-standard -z`. Count modified, untracked and ignored files separately; porcelain status-line count is not the modified-file count. Inspect ignored paths by class because ignored test measurements or fingerprints can carry evidence even when bytecode/cache files are reproducible.
2. Preserve `git diff --binary HEAD` outside every deletion target. Archive every non-ignored untracked file with relative paths and no symlink traversal; preserve meaningful ignored evidence separately. Record the base commit and externally computed SHA-256 values for the patch, archive and preserved evidence. Keep parent reports and activation/checksum evidence outside the lot.
3. Prove Git recovery from repositories that will remain. Enumerate `git for-each-ref --format=%(objectname)` plus detached HEAD, verify required commits in retained repositories, and exercise `git -C RETAINED archive --format=tar BASE_COMMIT` with output discarded and exit status checked. `git cat-file -e COMMIT^{commit}` alone proves only the commit object, not readable trees and file blobs.
4. Reconstruct the changed paths in a capacity-gated scratch tree from the base commit. Run `git apply --check`, apply the saved binary patch, restore the untracked archive and compare every reconstructed file with the candidate using external SHA-256. Record checked counts and mismatches without printing source contents. Do not label code replay as database-state recovery.
5. Complete process, service, scheduler, executable-consumer, inbound-alternate and worktree checks before freezing the lot. Resolve active managed dependency generations independently from checkout directories and inspect retained editable-import selectors such as `site-packages/*.pth`, alongside legacy in-tree venvs, for references to candidate roots. A current launcher or readable Git object store does not prove that an optional retained interpreter has no import-time path dependency. Treat `direct_url.json` provenance separately from executable selectors; do not classify a historical URL mention as a live importer. Preserve any ambiguous dependency. Run all Git probes before the final metadata freeze because status/worktree inspection can refresh Git metadata.
6. Freeze the exact nested trees in two sorted, relative-path-keyed metadata passes. Compute reclaim across the complete lot with inode-aware hardlink closure, seal the replay proofs and the same non-mutating verifier used for execution, and request the existing Critical confirmation for that exact lot. Stop before deletion if reconstruction, dependency or fingerprint checks fail.
7. Store full ref maps, file hashes, schemas and per-path comparisons in evidence artifacts. Return only per-copy counts, preservation booleans, unmatched counts, bytes and the next gate; hundreds of ref-to-repository mappings or repeated full SQLite schemas obscure the disposal decision.
8. Before treating an obsolete virtualenv as rebuildable, save its actual distribution graph and verify hashed payloads against every installed `.dist-info/RECORD`. Preserve mismatches and non-RECORD local files outside generated bytecode/cache in a small private override archive; do not infer an unmodified SDK merely from a lockfile. Distinguish verified source-code replay, preserved environment metadata and an actually rebuilt runnable old environment. Keep the active environment and rollback outside the lot.
   - For a migration-compatibility probe, resolve the running gateway's MainPID/executable and the checkout's read-only `pm.environments.project_python()` / `selected_venv()` before launching Python. Modern managed installs may keep dependencies under the owning home's `installs/<key>/environments/<generation>/venv`, with no in-tree `.venv` or `venv`; do not guess alternative layouts after a missing interpreter. Use the selected interpreter with an isolated scratch home and bytecode disabled. Exercise real imports and `inspect.signature(...).bind(...)` without calling the computer-use handler, `activate_dependencies`, recovery/publication helpers or PC1 preflight. Annotation-only signature changes do not prove incompatibility, and import/binding success does not certify live desktop behavior or authorize resuming a blocked business batch.
   - Verify inactive-run protection separately from import compatibility: inspect module-level and entrypoint side effects first, then load the helper in a disposable process with `runpy.run_path(path, run_name='audit_only')`. Replace its subprocess dispatch with a tripwire that raises before any lease acquisition or external call; preserve and restore `sys.argv` when invoking its real entrypoint. Select only a real checkpoint whose inspected branch must return before dispatch, assert the exact blocked/completed result and unchanged checkpoint hashes, and save the observed result. Do not invoke a desktop `--preflight` as a substitute: it can navigate or acquire a shared device even when no business mutation is intended.
   - For a narrowly authorized helper-runtime migration, preserve both scripts first, prove the exact intended AST delta in staging, and rerun the same assertion-bearing suite against deployed files. Resolve the managed interpreter read-only from the canonical launcher rather than pinning a disposable dependency generation; keep business scopes, defaults, time gates, legacy routes and timeouts unchanged. Native cron `jobs.json` is an active execution ledger: preserve its original hash as an observation, but freeze job-definition keys separately from documented runtime fields (`next_run_at`, execution/delivery status, claims and dispatch/failure markers). Reconcile a ledger refresh against the native writer and observed run markers before retrying; never restore an old ledger, pause jobs, or compare volatile timestamps as if they were a scheduler configuration change. Verify exact business checkpoints and static cron files independently.
   - Treat installed Node trees separately from Python RECORD coverage. If pinned package archives cannot prove every installed payload, preserve every top-level and nested `node_modules` tree in a private path-preserving archive rather than guessing that all local package edits are rebuildable. Prune nested discovery inside each selected tree, verify every regular payload plus symlink/hardlink mapping with a streamed reader, and account for the new capsule, ledgers and evidence when reporting net savings. Byte-preserving Node recovery is not proof that the historical application was run; Python RECORD coverage/local overrides likewise does not equal a recreated runnable Python environment.
9. Classify a nested source reproduction without `.git` as a plain code copy, not a broken repository. Stream its recorded base from a retained Git repository, compare every regular payload, preserve different/extra files and record absent base paths. Reconcile relative-path historical checksum manifests against the complete base-plus-overlay reconstruction before proposing removal; keep the parent reports, seal and manifests unchanged. For a dirty old checkout, verify refs plus unreachable-object availability in retained repositories, preserve Git administration separately, and register the concrete object-store dependencies so a future cleanup cannot remove its recovery bases by implication.

For complete old Git-object preservation, enumerate `git cat-file --batch-all-objects --batch-check=%(objectname)` in each candidate, including alternate stores, and batch-check those IDs in the explicitly retained repository. Refs and a readable HEAD archive alone can miss unreachable local objects. Pack only missing IDs with `git pack-objects --stdout`, index that pack in a new private bare store, and require every missing object to be readable there without writing the source repositories. Retain the object-coverage ledger, Git administration and exact reconstruction-base map; do not prune shared object stores as a side effect.

For Git staging paths:

```bash
git -C /path/to/repo worktree list --porcelain
git -C /path/to/repo worktree prune --dry-run --verbose
```

A registered worktree must be removed through `git worktree remove`; stale metadata may be pruned; an unregistered directory still requires explicit deletion scope. Treat quarantined virtualenvs separately from ordinary archives: package managers may hardlink most files to a shared cache, so a gigabyte-looking tree can release only a small fraction. Group files by `(st_dev, st_ino)` and credit blocks only when every `st_nlink` entry is inside the confirmed target set.

## 5. Retired-agent archives: integrity is not redundancy

First validate the canonical archive manifest from the archive root:

```bash
sha256sum -c manifests/final-files.sha256
```

Reduce output to counts: expected lines, `OK`, failures, and return code. Do not publish filenames containing sensitive context unless needed.

Then compare the candidate snapshot's file-content hashes against the canonical manifest hash set. Report:

- matched files and bytes;
- unmatched files and bytes;
- high-level unmatched classes such as state DB, logs, config, or manifests.

If unmatched content exists, do not call the snapshot fully redundant. Either preserve it, or—under separate authorization—promote required unique content into the frozen archive, regenerate the manifest, verify every entry, and only then delete the old snapshot.

### 5.1 Explicit retirement override

The owner may explicitly decide that a retired agent's unique state is no longer required. Treat that as an override of the protection classification, not as proof of redundancy:

1. disclose unmatched content by high-level class and exact bytes;
2. define the deletion scope at dedicated archive/backup-root boundaries;
3. explicitly state that mixed/shared backups, Git history, audit logs, and shared references remain outside scope;
4. request the Critical Subset double-confirmation with exact roots, target/file counts, bytes, expected disk result, and irreversible loss;
5. immediately before execution, verify all targets still exist under allowed roots, are not symlinks or mounts, and still match the confirmed totals;
6. use an exact target list—never a broad name search or wildcard—and write an audit start boundary before the first removal plus a completion/partial-failure boundary afterward.

Do not surgically remove retired-agent filenames from mixed backup sets merely because their names match the agent. That can corrupt backup-set consistency and silently widen the user's scope.

## 6. Calculate and verify disk impact

Before action:

- sum only Queue A for the immediate reclaim number;
- calculate projected filesystem usage from exact byte totals;
- show Queue B separately as optional policy savings.

After authorized action:

- verify every target is absent;
- verify retained archives still exist and re-run their integrity checks;
- verify the successor service/agent is active, failed units are zero, and no new critical log boundary appeared;
- re-run disk measurement;
- report logical file bytes removed separately from the filesystem free-space delta, because allocation overhead and concurrent writes can make them differ;
- update the infrastructure inventory with authorization IDs, exact scope, validation readback, and status;
- append audit closure and publish one canonical REPORT-INFRA embed;
- report any partial failure.

## 7. Forecast capacity from real growth, not free space alone

A whole-VPS audit must prove its coverage before saying “the VPS inteira was scanned”:

1. Enumerate mounts with `findmnt`/`df` and scan each persistent filesystem separately. Use same-device traversal for `/`; scan `/boot` and EFI independently when mounted; exclude `/proc`, `/sys`, `/dev`, `/run`, tmpfs, sockets, and foreign mounts by design. Report file/directory counts, stat errors, and every technical exclusion.
2. Count archive-like extensions across the filesystem, but split system/runtime compressed dependencies from actual backup/evidence sets. A large filename count is meaningless unless allocated bytes and the largest operational archives are reported separately.
3. Check suspected temporary environments or staging trees against live process `cwd`/`exe`/open-file references and exact script, cron, and systemd references. “Old mtime” alone does not prove unused.

For disk-life estimates:

1. Recover historical free/used observations from the live monitor’s durable source. If the state file overwrites its previous sample, use retained monitor reports/Discord embeds or audit evidence; do not derive a growth rate from the current `df` alone.
2. Prefer two rates:
   - **raw upper bound** between comparable post-clean baselines;
   - **adjusted recurring rate** after subtracting named one-time artifacts such as a new runtime checkout or full recovery archive.
3. Inspect the producer policy itself. Compute the future retention plateau as roughly `retention window / creation interval × current snapshot size`; a cleanup that leaves two backups can still recreate the disk problem when the policy allows ten.
4. Report days to the warning threshold, critical threshold, and full disk as ranges, not false precision. Show the result both under current retention and under the proposed policy. If there is no real historical series, use explicit rate scenarios and label them as scenarios.
5. Separate **immediate reclaim**, **reclaim after burn-in/retention**, and **future accumulation prevented**. Prevented future bytes are not bytes already freed.

## 8. Reporting format

### Owner-requested consolidated closure

When Rodolfo asks to stop the serial small-lot back-and-forth, finish and validate the already-confirmed unchanged lot first, then present every remaining in-scope review family together from the current canonical ledger. Supersede the prior one-family-at-a-time interaction mode for this initiative: continue authorized read-only classification without asking for `continue` per family and prepare one consolidated decision with exact eligible targets, per-family subtotals, preserved reasons, recovery dependencies, net reclaim and explicit exceptions. Do not conflate this planning request with approval to delete undisclosed targets or alter recurring retention. Keep caches or other owner-paused classes excluded. Ask again only for the final frozen destructive set or an actual independent Critical/decision blocker; a pending review is not a validated deletion candidate. Record the consolidated plan and its owner/checkpoint so a later resumption does not revive the serial proposal loop.

Select the report by the current question, not by the breadth of the investigation:

- **What can be deleted now:** name only the validated lot, file class/count, approximate reclaim, retained recovery and exact pending confirmation. If other categories are unproven, say that once without presenting their occupied totals as removable space.
- **Requested full audit:** show root/set occupancy, independently validated Queue A reclaim, Queue B policy-dependent potential, Queue C preservation reasons and the producer coverage gap. Keep these quantities distinct and non-additive when roots overlap.
- **Requested plan:** number the actual disposal steps and clearly separate ready lots from further investigation, archiving prerequisites and future retention. Do not bury the immediately actionable answer in a general roadmap.
- **Completed deletion:** lead with verified files removed and observed `df` savings, then current disk/free space and retained-recovery/service checks. State unchanged or unexecuted scope briefly; a completed lot does not close a broader reorganization.

Keep the complete exact path/action list and hashes in the frozen manifest. Present individual paths inline only when needed to identify the user's decision, not thousands of child names. Preserve the exact approval binding and Critical gates without making technical metadata dominate the executive explanation. Never attach a filename dump unless Rodolfo explicitly requests an artifact.
