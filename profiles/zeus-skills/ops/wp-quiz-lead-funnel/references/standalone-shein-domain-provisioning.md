# Standalone SHEIN LP domain provisioning

Use for a new entry domain that copies existing `mgs-direct-quiz` models and keeps the editorial REC on the original site. This is not a full WordPress clone and does not migrate content, leads, campaign settings, budgets, or source credentials.

## Authorization and preflight

- Obtain the exact domain, Cloudflare account, origin server, manager/model matrix, language, CTA target, SSL mode and permission for exclusive new credentials. Apply the current AGENT/Cloudflare confirmation gates before provisioning.
- Verify the original human message and identity. Establish one executor, a stable checkpoint and a durable work directory; persist object IDs immediately after creates and reconcile ambiguous writes by exact domain/name/ID before retry.
- Read the existing source site's `home`, plugin version and `mgs_direct_quiz_landings` option. Snapshot its configuration and plugin archive; access the source read-only. For managers missing one requested model, derive the new config from that same model's approved source variant, changing only new-installation IDs/manager/name/slug and local asset URLs.

## Cloudflare nameservers are per zone

- Never give another domain's nameservers as the authoritative pair for a not-yet-created zone, even in the same Cloudflare account. Present a historical pair only with explicit provenance and the requirement to use the pair assigned to the new zone.
- Create/reconcile the exact free `type=full` zone using the confirmed account ID, then GET that same zone and read its `name_servers`. Compare with delegation and notify the human immediately if registrar changes are needed. A zone in `pending` and SERVFAIL are not completed propagation.
- Keep apex A/proxy and SSL mode within the confirmed diff. Do not silently add www, mail, integrations, paid plans or global settings. A human nameserver blocker can leave origin preparation running, but never mark the domain live before public DNS/TLS checks pass.

## Provision a separate control plane

- Prefer the documented RunCloud API v3 WordPress app create path when available: `/servers/{serverId}/webapps/wordpress`. Use the canonical User-Agent and full server pagination from `meta.pagination.total_pages`; `perPage=40` can still return only20 rows. Persist the complete preexisting app ID set and reconcile exact target before POST.
- Set new app name/domain/user, Native NGINX, PHP version, stack mode, publicPath, explicit DB name/user/prefix, admin identity, email, proxy flag and WP-Cron policy. Do not enable a paid option or server-managed cron by default.
- Generate exclusive admin/DB secrets in memory, create and read back the exact 1Password Login item first, then send the API payload in memory. Never log request payloads, raw API app objects (pull keys), op item JSON, or credential-bearing WP-CLI stdout. A successful item creation is not proof of application authentication; compare the stored DB configuration and `wp_check_password` result separately from an actual HTTP admin login.
- Preserve host-key checks for SSH. Back up the new installation's DB and webroot to a private nonpublic directory before publishing the custom plugin/configuration. Never clone the original wp-config, users, DB or credentials.

## Publish using native plugin behavior

- Copy the exact approved plugin archive and only referenced logo/category images into the new installation. Validate tar members against the expected root, path traversal and symlinks; permit the exact top-level directory entry as well as its descendants.
- Set `home`/`siteurl` to the approved HTTPS origin; store the requested matrix in `mgs_direct_quiz_landings` and activate/sync through `MGS_Direct_Quiz::sync_static_pages()`. Preserve timestamps/config payloads on resume rather than rebuilding with new timestamps and mistaking the difference for drift.
- Count actual unique managers/models/slugs and generated index files in code. Do not invent an arbitrary minimum HTML byte size as a validity gate: small V1/V2 pages are legitimate when CSS/JS are external. Use native static markers, expected HTML/DOM contracts and disk-versus-HTTP hashes instead.
- Keep public requests on physical `index.html` files; WordPress remains the create/edit/duplicate control plane. Preserve CTA/UTM logic and exact CSS/JS hashes from source. The original V1 can intentionally omit a visible logo; compare source markup before calling a visual review observation a regression or changing approved design.

## Validation and human blockers

- Validate every requested bare route, manager code, model, explicit language, CTA target(s), local assets, static marker, no theme pollution, and disk/HTTP hashes. Check PHP lint, source option equality, private backup existence and 1Password/application identity match.
- Before DNS/TLS are ready, a real browser can test a clearly labeled **origin-backed fixture** by fulfilling domain requests with bytes fetched from the real origin using an explicit Host header. Test all routes at the target viewport, broken images, horizontal overflow, JS errors and parameter propagation. Capture actual CTA navigation then abort before the REC request if it is only a fixture test. Such results prove origin-rendered page behavior, not public DNS, TLS, edge, live REC loading or authenticated HTTP admin access.
- After the registrar update, re-read the same zone and authoritative/public DNS. Install a real origin certificate through the documented Basic/Advanced SSL path after checking the app's SSL method. Avoid issuance retries while delegation is known wrong. Re-read asynchronous issuance and verify origin certificate hostname/chain/expiry plus public HTTPS independently.
- Normalize the SSL readback by its actual shape: Basic SSL can return the certificate object directly, whereas Advanced SSL can return a `data` list of domains with nested `ssl`. Do not treat an absent `data` key as pending issuance when the direct object already has `id` and `validUntil`; persist the returned ID before polling and never repeat POST just because the verifier chose the wrong response shape. Basic deployment is documented at `https://runcloud.io/docs/api/v3/api-8813615`; use explicit provider, authorization method, environment, HTTP/HSTS and protocol fields.
- Treat zone activation, origin issuance and Universal SSL edge issuance as separate asynchronous gates. Request a same-zone activation recheck when the registrar change is confirmed; wait/read back the existing Universal SSL pack until active without toggling or recreating it. A `backup_issued` pack does not replace an actual public TLS handshake check.
- Compare public HTML to disk while accounting only for identified edge transformations: a Cloudflare Web Analytics beacon can make the full-byte hash differ even with exact origin parity. Establish the actual diff first, narrowly remove that one verified script for the comparison and preserve exact hashes for all other bytes and assets; never weaken the origin disk hash check or change Cloudflare settings to make QA pass. If a generic HTTP client gets403 while the real browser passes, record the client-specific observation and use the verified browser/compatible User-Agent; do not call the whole site down or infer the blocking rule without evidence.
- Finish only after all public routes/mobile checks, real CTA/UTM navigation and authenticated admin list/edit controls pass. If a human DNS update is still required, report prepared origin versus unverified public state, preserve exact IDs and remaining gates, and ask only for the registrar change. A human-blocked checkpoint is not an automatic execution queue.
- Persist the selected domain and implementation status in acquisition context, registry/checkpoint, infrastructure inventory and audit; emit one canonical REPORT-INFRA embed and GET its exact message. Preserve task code/evidence outside auto-pruned scratch when follow-up remains.
