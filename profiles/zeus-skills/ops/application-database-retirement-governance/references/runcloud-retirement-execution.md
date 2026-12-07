# RunCloud retirement execution

Use this recipe only after read-only mapping classifies the application/database set as inactive or orphaned and identifies every control-plane and runtime object separately.

## 1. Split the authorization gates

1. Complete owner confirmation, dependency mapping, activity checks, and impact measurement.
2. Obtain approval for the reversible protection phase: logical export, isolated restore, validation, and retention.
3. Execute and read back that phase without deleting any original target.
4. Freeze a destructive manifest from the post-restore live state and hash it with the shell (`sha256sum`).
5. Request the final Critical Subset confirmation bound to that hash.
6. Delete only after the user confirms the post-evidence manifest. A modified target list, order, default-app decision, or retention condition requires a new hash and confirmation.

Dropping a restore-test schema is deletion. If its exact name was not already covered by valid final confirmation, preserve it with no new explicit grants and no application connections, and include it in the final manifest. Record pre-existing global access separately; same-instance restores are not permission-isolated merely because no schema-specific grant was created.

Keep existing protection approvals and the final destructive gate distinct. Reconcile the owner's latest reply against the exact stage already proposed instead of repeating generic permission questions, but never infer authorization to export meaningful or personal data solely from a broad deletion request. After authorized protection succeeds, ask one concise final confirmation naming the original schemas, exact user/host pairs, restore-test schemas, retained backup/date and manifest hash. Do not turn technical substeps into repeated approvals.

Maintain a per-target approval ledger across partial execution: record requested retirement, protection authorization/result, manifest scope, final confirmation, verified deletion and retained backup. Resolve owner references such as numbered items against the last published list before acting. If a narrowed subset was completed, reconcile every originally requested object against the receipts and present the remainder as pending execution, not a fresh business decision. Name only its actual missing gate; never reuse the subset's confirmation or recovery artifacts for another schema. Carry protected/no-change and explanation-only targets into the new manifest's explicit exclusions.

## 2. Prove the source is quiescent

Before export, require all of these:

- exact application/config search finds no consumer;
- MySQL accounts and schema/global grants are fully inventoried, and no consumer or writer has been identified for the exact targets; an orphan account can still exist with privileges and must not be removed merely to make the backup preflight pass;
- several process-list samples show no connection to the schema;
- enabled events are absent, or `event_scheduler` is off;
- cron/service searches find no exact reference;
- current control-plane objects still match their IDs/names;
- backup storage has enough headroom for compressed dump, restored allocation, and safety margin.

For mixed InnoDB/MyISAM schemas, `--single-transaction` alone does not make MyISAM consistent. Use a non-locking dump only after independent no-writer/event evidence is green, and require the same schema-independent source descriptor and exact per-table row counts before and after the dump and restore; otherwise obtain a controlled lock window or stop. Equal counts and definitions prove those predicates, not byte-for-byte equality of every row.

## PostgreSQL protection batches (no retirement implied)

- Before testing whether a protected recovery artifact is versioned, resolve Git ownership from its actual directory/ancestors. Do not pass profile-local absolute paths outside the institutional repository to `git ls-files` and interpret its pathspec failure as an empty index. Verify the expected non-repository result explicitly or query the actual owning repository; preserve the failed preflight and retry only the corrected read-only check.
- Bind the approved source name/OID set, new restore names, private paths and allocation caps. Preserve the frozen proposal and store approval separately; its historical `approval_received:false` is not a reason to rewrite the approved hash. Use a single executor with per-unit/per-phase receipts and a real canary before the remaining cohort. Materialized restores are retained, not disposable without a subsequent exact deletion confirmation.
- Resolve the existing PostgreSQL binary prefix and libpq environment. Run `pg_dump --format=custom` against only the approved auxiliary source, never implicitly against production. Keep the containing directory0700 and dump0600 from creation. Pass an administrative-owned dump through stdin to `pg_restore` under the existing PostgreSQL OS identity; that identity may correctly be unable to traverse the protected backup directory. Do not weaken ownership/mode merely to let it open a filename.
- Create only the approved absent database name, bind its OID to a durable create-intent receipt, and use `pg_restore --single-transaction --exit-on-error --no-owner --no-privileges` without `--clean`, `--create`, grants or users. Record the resulting owner, explicit database ACL and pre-existing HBA/global administrative access. Data isolation in the same service is not resource isolation. Compare encoding, collation, ctype and locale provider with the source/template as well as the application schema.
- Fingerprint source before export, after export and after restore, and compare the restored state. Include normalized relation/column/default/index/constraint/function/trigger definitions, extensions, views and actual sequence `last_value/is_called`. For data, hash each complete row/document first, sort the short hashes deterministically (C collation), then stream them into a bounded digest while counting every row. Never aggregate complete financial JSON documents. Declare deliberate ownership/ACL differences rather than treating them as data loss or copying source privileges implicitly.
- Enforce source-and-restore quiescence without terminating another backend. A single busy sample should trigger bounded backoff and sanitized PID/database/backend-type/state snapshots; proceed only when the same zero-connection predicate passes. Retain unresolved waits as a stop. If the original failing guard omitted the backend details and later samples are empty, report a transient connection with unproven origin—not autovacuum or a human write as fact. Preserve completed exports/crypto receipts and resume only the missing phase after readback.
- On interruption, reconcile create-intent, database existence, committed content and phase receipts before retry. A successful complete restore can be recognized by full fingerprints; a failed single-transaction restore may leave the approved empty database. Never infer rollback from a timeout alone or issue DROP/force/recreate to repair a partial state. Preserve failed outputs and require a separate gate if repair would be destructive.
- Use the existing DR key and credential-safe 1Password helper; import private recovery material through stdin instead of printing it or adding a plaintext key file. Validate ciphertext by actual decryption into the exact protected recovery output and equality with the original dump hash. Rehash remote/plaintext/ciphertext/decrypted copies independently and check modes/links. Ciphertext size/hash or `pg_restore --list` alone is not a materialized recovery proof. Keep the private key home and all outputs inside the inventoried private recovery root until their separately authorized cleanup; never upload plaintext incidentally.
- Hold shared finance-release admission only for a bounded unit, releasing it between units. Disable automatic recovery of an unrelated pending release in this protection harness. Monitor service PIDs, OOM counters, pressure and non-reclaimable memory (including shmem), not host RAM alone; do not treat reclaimable file cache as an OOM by itself. Keep one database workload at a time and stop at approved disk-reserve/allocation limits without raising service limits, dropping caches or deleting recovery files.
- In Discord, run a long cohort silently and consume its tracked process result before reporting completion. Persist every phase and aggregate the exact requested count from files; a wait-window timeout while a process is progressing is not an operation failure. Keep a recovered historical error separate from unresolved failures in the monitor. Final independent readback must reconcile every original/restore identity, full retained-file hashes, exact table counts and the full-content proof receipts; describe each predicate at its actual strength.

## PostgreSQL retirement after exact confirmation

- Preserve the frozen manifest and bind the new native approval separately. Recheck all name/OIDs, full business schema/row hashes/sequence states, executable dependencies, protected backups and file fingerprints before the first destructive action. Use ordered per-action intents and completion receipts; verify the canary and every absence. Drop without FORCE or backend termination, and unlink only exact approved plaintext paths after every database absence and both retained-copy checks. Keep directories, recovery-key material and proofs. A completed journal prefix is resumed only at its missing action, never replayed.
- Diagnose aggregate PostgreSQL DML-counter changes before treating them as business writes. Autoanalyze of shared catalogs can update the local database's `pg_catalog.pg_statistic`, causing `pg_stat_database.tup_inserted/tup_updated` to advance even when all application rows are unchanged. Corroborate with `pg_stat_all_tables` joined to `pg_class.relisshared`, matching fresh `last_autoanalyze` and full business fingerprints; never assume the cause from the database name or aggregate counts alone. A narrow reconciliation may accept only the exact attributable statistics delta with unchanged OID/stats-reset, no non-statistics DML and unchanged schema/rows/sequences. Persist the observation and proof; fail closed on user-table writes, unexplained differences, nonzero baselines without a prior comparison, or reset. Never reset counters or disable autovacuum to pass a guard.
- Record the failing phase and sanitized traceback frame names/line numbers for admission or transport timeouts, without arguments, environment or credential values. Before retry, inspect intents, journals and live target existence; do not infer the blocker owner from a later lock sample. Retain the failed receipt, wait safely for shared admission and retry only the missing stage. A recovered timeout without captured provenance must retain that diagnostic limitation in the report.
- Keep measured filesystem free-space deltas separate from logical database sizes and allocated file bytes. Live workloads can grow or reclaim space during the operation; report the net observed change per host, not a claim that every freed byte was caused by the cleanup. Close with an independent exact-target/retained-hash readback and preserve the broader initiative's unfinished cohorts and automation gate.

## 3. Create a protected, schema-neutral backup

- Bind each existing or newly created dump to the exact source schema through its receipt and restore proof before counting it as protection. A similarly named schema's dump is not coverage; filename substring matches are discovery candidates only.
- Create one operation root under `/var/backups` with mode `0700`.
- Write the dump as root-owned `0600`.
- Dump a single schema without `--databases` so the SQL does not recreate/use the original name during the restore test.
- Use `mariadb-dump` when available, otherwise `mysqldump`, with a streaming pipeline such as:

  ```bash
  mariadb-dump --single-transaction --quick --routines --triggers --events \
    --hex-blob --default-character-set=utf8mb4 --skip-lock-tables "$DB" \
    | gzip -1 > "$BACKUP"
  ```

- Capture both pipeline exit codes; a zero exit from only the last process is insufficient.
- Validate `gzip -t`, compute SHA-256 with the shell, record byte size/mode/owner, and preserve bounded stderr.
- Never place database credentials in argv, logs, manifests, or reports.

Also archive the web root and exact Nginx/Apache route directories before application retirement. Validate the archive by listing it, extracting it into a temporary directory, and comparing a normalized inventory/hash; do not treat archive creation alone as a restore test.

## 4. Restore into an isolated schema

1. Create a clearly named temporary schema with the source charset/collation.
2. Do not create a user or grant for it.
3. Stream the compressed dump into that schema.
4. Compare source and restore using schema-independent digests of:
   - table names, types, and engines;
   - ordered columns and definitions;
   - ordered indexes;
   - triggers, routines, and events;
   - exact per-table row counts and the exact total.
5. Require both the source and restore to remain present, with zero non-audit connections. Require zero newly created explicit grants on the restore; preserve and record the source account/grants until final confirmation. Independently inspect global privilege rows because schema-specific grant absence does not constrain an already globally privileged account.
6. Perform an independent readback of the backup hash/mode/gzip integrity and both schema states before preparing deletion.

Estimated `information_schema.TABLES.TABLE_ROWS` is not restore proof. Use exact `COUNT(*)` per table for the final data comparison, allowing a long foreground or silently managed bounded process when the schema is large.

## 5. Freeze the destructive manifest

The JSON manifest must contain:

- operation identity and server ID;
- exact database, database-user, webapp, domain, root, and restore-schema targets;
- validated backup paths, bytes, modes, hashes, retention date, and restore result;
- current existence, connections, grants, relationships, and default-app state;
- ordered destructive actions and stop conditions;
- required postconditions;
- explicit exclusions and unrelated systems that must remain unchanged;
- irreversible effect and practical recovery boundary.

Hash the complete file with `sha256sum` and quote the hash in the final confirmation request.

## 6. Apply RunCloud deletion fail-closed

### Web application

RunCloud deletes a webapp with:

```text
DELETE /servers/{serverId}/webapps/{webappId}
```

Deletion can remove its files and linked database. Prove the database relationship first and archive the app/routes. When the target is the sole default app:

- state that unmatched IP/domain traffic will lose that fallback;
- never select or create another default implicitly;
- if no replacement was explicitly authorized, attempt only the confirmed deletion and stop before database deletion if RunCloud refuses it because of default-app constraints.

Putting the webapp step first preserves the fail-closed boundary: a default-app refusal leaves the original database untouched.

### Database and database-user metadata

RunCloud deletes a database with an explicit body:

```text
DELETE /servers/{serverId}/databases/{databaseId}
{"deleteUser": true|false}
```

Set `deleteUser` explicitly. Use `true` only after proving every associated database-user object is stale and unshared. Otherwise revoke only the confirmed relationship with:

```text
DELETE /servers/{serverId}/databases/{databaseId}/grant
{"id": databaseUserId}
```

Then delete an independently confirmed stale user, if required:

```text
DELETE /servers/{serverId}/databaseusers/{databaseUserId}
```

After each call, read back the exact object before continuing. A successful DELETE response is not completion.

### Guardrail: `deleteUser=true` can create a runtime residue

Never assume that a control-plane user 404 means the MySQL account is absent. After `DELETE .../databases/{databaseId}` with `{"deleteUser": true}`, independently query `mysql.user`, runtime privilege tables, and active connections for the exact account. A drifted control plane can materialize a previously metadata-only user during deletion, including with global privileges.

If that happens, fail post-validation, prove the account did not exist in the preflight, confirm the exact user/host is inside the frozen manifest, require zero connections, classify privileges without persisting raw `SHOW GRANTS`, and remove only that exact residue before rerunning the full closure validation. Never print or store raw `SHOW GRANTS`: MariaDB may include an authentication hash in the statement.

## 7. Validate closure

Build the protected-consumer baseline from the current paginated application catalog and each application's exact `rootPath`, not a single assumed hosting-user directory. Enumerate every configured consumer, authenticate with `mysql --no-defaults` and secret values confined to the child environment, and retain only account/schema identity and status. Record public HTTP controls, service states, unaffected schemas/accounts and the protected application IDs before deletion. Afterward, compare canonical ID-keyed sets and repeat every configured-consumer and HTTP check; preserve already-inactive service states instead of mistaking unchanged historical inactivity for a new incident. Require enumerated counts to match the protected scope.

Require all postconditions independently:

- deleted RunCloud webapp/database/user GETs return 404 and list endpoints omit them;
- original and restore schemas are absent from MySQL;
- real MySQL user/grant rows are absent;
- retired root and virtual-host routes are absent;
- retained backup files still match size, mode, owner, SHA-256, and `gzip -t`/archive extraction tests;
- explicitly protected webapps, databases, crons, PHP runtime, and HTTP routes remain healthy;
- no unapproved default-app reassignment occurred;
- the control plane and guest runtime agree.

If any stage fails, stop the later destructive actions, preserve all recovery artifacts, name the exact partial state, and retry only after readback proves the next action is safe. Backup deletion after the retention date is a separate destructive manifest and confirmation.
