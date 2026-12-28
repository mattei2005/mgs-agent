---
name: wp-quiz-lead-funnel
description: "Use when building, migrating, operating, or diagnosing WordPress-based quiz lead funnels with SMS Funnel routing, UTM-preserving redirects, lead reports, CSV export, and per-site/vertical references."
version: 1.0.0
author: MGS Digital Corp / Zeus
license: Internal MGS
metadata:
  hermes:
    tags: [wordpress, quiz, lead-funnel, sms-funnel, redirect, utm, reports, cutover]
    related_skills: [wp-plugin-mass-operation]
---

# WordPress Quiz Lead Funnel

## Overview

Use this skill for first-party MGS quizzes: WordPress lead funnels with SMS Funnel, reporting and CSV export, and no-lead direct-traffic pages, whether plugin-generated or explicitly standalone. Choose the branch before applying a build or QA checklist.

The first reference implementation is the BR/CAR quiz on `creditoparaveiculo.com`.

## When to Use

Use when Rodolfo asks to:

- migrate a quiz/funnel from Lovable, Supabase, iframe, static folders, or another external app into WordPress;
- create, duplicate, edit, or cut over a quiz variant;
- configure SMS Funnel list URLs by gestor/UTM;
- assess or add an external SMS provider to a dedicated phone-capture variant;
- debug leads not appearing in SMS Funnel;
- validate frontend form submit versus direct REST/API submit;
- improve quiz admin/report UI;
- export or import quiz leads/configs;
- preserve UTMs, `fbclid`, `gclid`, or campaign params through final redirect.

Do not use this for normal editorial WordPress posting, REC/P1 publication, or generic plugin updates that do not involve quiz lead funnels.

## Always-on scope and handoff

- Apply only the requested quiz copy, control, link, or setting. Do not add public warnings, explanatory status notes, extra fields, or rewrites on your own. Keep the original quiz, existing text, CTA and tracking intact unless the request names them. Removing copy does not change runtime behavior.
- When Rodolfo pivots from a proposed line to asking for wording, propose the short line before publishing it. On approval, use his latest exact wording. If he asks to apply it to all pages and attaches a WordPress page list, bind the batch to the listed pages plus any separately named quiz; do not substitute a theme-wide footer edit. Resolve each listed page to a published ID and canonical URL before writing.
- Keep provider-policy decisions and support correspondence with Rodolfo or the designated account owner. Separate an edit to an existing flow from a new send program: do not reopen provider review for a text-only or layout-only edit, and do not treat that edit as authorization for more data collection or sending. A number-linking or activation notice documents sender setup, not approval for a messaging program; verify actual availability separately when it matters. If the owner reports approval but the attachment does not name the program, record the report as owner-reported, ask only for the provider excerpt that confirms the scope, and do not activate or expand the flow on that basis. If a technical discrepancy changes what would go live, state the mismatch and the exact decision needed rather than rewriting the page or speaking to support for the owner.
- State what changed, link the actual page or admin screen, and report only what you verified. Distinguish public availability, a simulation, provider acceptance, and handset delivery; a checkbox or a working redirect does not prove a message was sent. When asked to check an SMS test already submitted, lead with the verdict from a read-only match of that test’s intake receipt and provider message, not a new submission or the most recent worker status. Follow [live SMS verification](references/redirect-split-utm.md#verify-an-existing-sms-test-without-sending-another).

## Standalone SHEIN entry domains

For a separate LP domain using the existing `mgs-direct-quiz` models and original editorial REC, load `references/standalone-shein-domain-provisioning.md`. It covers per-zone Cloudflare nameservers, isolated RunCloud/1Password provisioning, native static publication, origin-versus-public validation, and human DNS blockers.

## Architecture Pattern

Identify the actual renderer and publishing owner before editing. For **lead capture**, use the REST/SMS workflow. For **plugin-managed direct traffic**, edit through WordPress and verify the generated `index.html`; changing public HTML alone can be overwritten. For an **existing, explicitly standalone quiz**, edit its inventoried static source and deploy the exact route, not a WordPress post. Do not add forms, SMS or global hooks as incidental changes to an isolated no-lead route. If the user explicitly wants a form on a separate variant, follow the preview/capture branch below and leave the original intact.

Preferred lead-capture architecture:

1. Public quiz URL served by WordPress/plugin rewrite, not a physical static folder.
2. Frontend quiz submits lead to WordPress REST endpoint.
3. WordPress saves lead locally first.
4. WordPress forwards only required payload to SMS Funnel, normally `{ name, phone }`.
5. WordPress stores SMS Funnel status/response in the lead row.
6. Frontend redirects only after server returns `ok:true`.
7. Redirect preserves all query params: `utm_*`, `fbclid`, `gclid`, and custom params.
8. Admin dashboard provides edit, duplicate, reports, CSV export, filters, and pagination.

## Skill/Reference Organization

Do not create one skill per quiz variant. Variants such as G001/G002/G003 are runtime configuration, not procedural knowledge.

Recommended split:

- Skill: type of system — `wp-quiz-lead-funnel`.
- Reference: country/vertical/site — e.g. `references/br-car-creditoparaveiculo.md`.
- Reference: integration — e.g. `references/sms-funnel-routing.md`.
- Reference: balance monitoring and manual-recharge alerts — `references/sms-funnel-balance-monitor.md`.
- Template/checklist: repeatable execution — e.g. `templates/sms-funnel-test-matrix.md`.

## Direct-traffic LP discovery and URL delivery

1. For “which URLs did we create?”, consult the institutional registry/checkpoint and the pointed-to acquisition source before broad history or repository searches. Recover the exact entry domain, route pattern, visual models, active gestor variants, public language and CTA destination; the entry domain may differ from the editorial REC domain.
2. State the full gestor/model scope before showing an example. When Rodolfo asks for **all links**, expand only the verified active combinations in code, verify uniqueness and the count against the source manifest, and deliver clickable URLs grouped by gestor with V1/V2/V3 labels. Do not substitute one gestor's examples for the complete request or infer that all combinations exist from a naming convention alone.
3. Separate historical deployment evidence from current availability. A stored successful validation establishes what was deployed then; claim that a link works now only after a current public check. Generated URLs that are not yet deployed must be labeled proposed, not published.
4. For a new LP entry domain, preserve the original editorial installation and destination REC. Inventory the source's active model-by-gestor matrix before copying: requesting parity across all gestores can require completing missing variants on the **new** domain without activating them on the origin. Keep public language explicit; `/us/` identifies country and does not imply English.
5. Check the public model, language, mobile layout and final navigation using [Redirect Split + UTM Preservation](references/redirect-split-utm.md). For a slug-only change, preserve copy, assets, REC and tracking logic; use that reference to cut over to one canonical quiz without breaking shared links. For nameserver and new-zone preflight, load `cloudflare-operations`.

## Direct-traffic quizzes from a reference

1. Separate layout, copy, and REC references. For a translation request, walk the live quiz and record the question and visible choices in order; test alternative prior answers when they can change a later step. For layout parity, inspect mobile rendering and verify the target site's logo and legal links. Link `Disclaimer` to the in-page notice if no standalone page exists; verify the MGS 8 px disclaimer in computed CSS.
2. Separate translation from localization and both from permission to publish. Preserve the source meaning and units in a translation; label any change of currency, range boundaries, or credit concept as an adaptation. When Rodolfo asks for a grammar correction, give the corrected phrase first without recasting a direct question as a judgment. Distinguish an adverse credit-report entry from a low credit score; retain the natural, approved wording instead of silently substituting one concept or tone for another. If the same message combines proposed copy with an explicit visual edit, apply only the visual edit unless the copy is also approved for publication.
3. Keep intermediate answers in place and navigate only from the final controls. Use one fixed destination/merge rule when every answer leads to the same REC. For a no-lead variant, do not add forms, SMS, or answer storage; an explicitly requested form follows the preview/capture branch below. If retaining an eligibility badge without a real check, disclose that in the notice. Use a local preview when build is requested without publication; deploy approved live edits through the renderer that owns the route.
4. Verify focus, overflow, the persistent footer, every changed choice, and actual final clicks using [Redirect Split + UTM Preservation](references/redirect-split-utm.md). Measure requested font sizes with `getComputedStyle(element).fontSize` on the live element at mobile and desktop widths, on each affected step. In the reply, give the exact public-language copy, distinguish preview from live, and state what stayed unchanged.

## Optional phone capture with an external SMS provider

**Route the request before adding a form.** If Rodolfo asks to duplicate an existing direct-traffic quiz and show it so he can test with his own number, deliver a separate, clickable **form-only preview** when sharing a test URL is authorized. Keep the original quiz, questions, CTA labels, destination and tracking unchanged. Add only the requested form; mirror the reference site's legal-control pattern, but use the receiving brand's verified Terms and Privacy links rather than passing another site's terms off as its own. Keep the checkbox unchecked. A terms checkbox is not permission for SMS. The preview must not save or transmit entries, call the provider, or be connected to campaigns. Treat a request to test the form as distinct from authorization to enroll contacts or send real SMS. Follow [Static form-only previews](references/redirect-split-utm.md#static-form-only-previews) and deliver the clickable URL with what was tested and what is disabled.

**For an admin-only SMS simulator:** keep it in a separate, capability-gated WordPress plugin with no public intake, real-recipient field, provider client, credentials or unlock switch. Let admins edit the message, article link and delay, then use synthetic consent/delivery/failure/STOP and tracked-click scenarios. Label all delivery metrics simulated. Snapshot the message/link with each run so editing the template cannot change queued history. Validate native admin/nonces, durable test state, the due boundary and deduplicated clicks, then roll back QA records; a simulation is never proof of provider delivery.

**For a live message editor:** Start with the requested controls in the existing WordPress panel. If Rodolfo asks for text only, keep the editor, save button and optional read-only preview; do not retain a simulator or add analytics, sender rotation, delay, or URL controls by default. If he asks for those features later, extend the same panel: keep a single configured sender until rotation is requested, count delay from an authorized submit (`0` = no added delay), and keep the editable SMS destination separate from the public CTA. When URL editing is authorized, expose the actual current destination in a populated URL field rather than showing only a placeholder in the preview. Keep unspecified settings at their current values. A save applies to new requests, not existing scheduled messages, and never sends an SMS. Validate that the saved value reaches the real worker as described in [live SMS verification](references/redirect-split-utm.md#live-sms-consent-and-verification).

**For live capture or sending:**

1. Review the exact vendor API first when requested (`mgs-deep-research` → Full public API review). Verify four things separately: operator authorization, API access, exact sender membership in the provider account, and current approval for the intended program. Compare current provider and carrier policies against the actual message, landing page and who receives the lead. Read the provider's number list without writes; compare only the requested number in normalized international format and do not expose other numbers. Set the sender explicitly in the future delivery configuration; never fall back to the account default. Historical inbox traffic, especially under another brand or domain, and an active or reactivated plan do not prove approval for the new program. If eligibility is unclear, require written provider confirmation or an approved registration that demonstrably covers the exact sender, brand, country, purpose, message and destination before real capture, uploads or sends. Keep an authorized preview and simulator usable while that gate is pending. If the SimpleTexting API v2 message body needs a technical preflight, use the documented `/api/messages/evaluate` operation only, with the message body and no recipient, and report the returned format, estimated credits and validation errors. Evaluation is not a send and does not establish current sender/program approval. Report which gate passed and precisely what evidence still blocks sending.
2. Keep the existing direct-traffic quiz unchanged when asked for another variant. For an optional SMS step, let visitors skip straight to the same REC with tracking intact; do not make access depend on SMS delivery. Treat approved quiz copy and button labels as frozen: a general request to connect SMS, resume work or test does not approve publication of a proposed rewrite or new disclosure. Flag copy/consent differences separately and change only fields expressly approved; use an admin-only pilot design when the quiz must stay unchanged. Verify the form copy, CTA, SMS template and actual landing page agree on what the visitor receives. For public capture, use unchecked, optional consent that names the exact SMS purpose. Reuse an approved existing checkbox if its label becomes explicit SMS consent; keep the Terms and Privacy links without treating generic legal acceptance as consent. Keep preferences for other message types independent: adding a checkbox does not authorize collecting that preference, enrolling contacts, or activating a new program. If it is display-only, tell the owner explicitly and verify it sends no data; do not claim it works as a subscription or add unrequested copy to the page. Retain proof of affirmative action, timestamp, source and the exact copy/version for real sends. Do not transplant consent settings from a different country or funnel.
3. Define the server-side contract before implementation: keep the token out of browser code, send only the fields needed for the dedicated list, and keep phone numbers and quiz answers out of redirect URLs and analytics. Check create/update defaults; set append semantics explicitly when adding to a list so other memberships are not overwritten. Separate contact enrollment, SMS submission, delivery and opt-out; do not infer delivery from an API acceptance or that enrolling a contact starts an automation. Define STOP handling and duplicate protection before enabling sends. For signed webhooks, verify the exact raw body per provider docs and deduplicate the provider's event ID.
4. After implementation is authorized and provider eligibility is verified, run a pilot with one explicitly authorized recipient and public intake still disabled. For a single owner-only diagnostic, bind the existing site admin identity, use the actual form or a private rendering from its pinned HTML, collect explicit consent for that one SMS, and enforce an expiring atomic claim before touching the provider. Keep the approved public quiz and any administrator simulator byte-for-byte unchanged. Keep the API key in 1Password and resolve it in the bounded worker only after a claim. If the provider response is ambiguous, do not resend; persist only an operational receipt and reconcile in the provider. A current provider support response permitting continuation plus same-brand sender history can support a tightly scoped diagnostic when the owner has taken responsibility; it is not proof of carrier registration or permission for a public launch. Verify that skip/no consent causes no vendor write, that opt-in reaches only the intended recipient or exact list without affecting existing memberships, and that both paths preserve REC tracking. Verify duplicate handling, delivery/failure and STOP suppression before releasing the public flow. Report simulation, provider acceptance, handset delivery and public activation as separate results.

## Delegating a live SMS panel

1. Bind the exact WordPress home, login, numeric ID, and existing user capabilities. For **only SMS**, confirm removing the Editor role rather than merely hiding its menus. Snapshot the target role/capabilities and live plugin outside the webroot; freeze the prior file hash and compare unrelated roles and user assignments before/after.
2. Give the target a dedicated narrow role, not `manage_options` or a capability on the shared Editor role. Apply the same authorization to menu registration, rendering, and the nonce-protected save handler. Block direct unrelated admin routes for the scoped operator as well as hiding their menu entries; preserve normal administrator access, the operator's own account-security/profile paths, and the existing 2FA policy. Validate the new policy in a private canary before deploying and assigning the role.
3. Run a fresh native WordPress check (`wp --path=<webroot> --context=admin --user=<authorized-admin> eval-file <check.php>`; on RunCloud match the CLI PHP to the live FPM). Check the target operator, an administrator, and a different editor. Verify the unique operator menu, server-side route denial, absence of post/page editing and admin capabilities, and both render and save denial for the other editor. Test the save with a valid nonce and a deliberately stale revision, and assert settings remain unchanged: it proves access to the handler without saving or sending. Read back the live assignment and confirm other accounts, roles and 2FA were not changed. Native identity checks are not a fresh browser login.
4. If Rodolfo asks for login access first, handle that decision before redesign. A role change does not authorize a 2FA exception. Distinguish enrollment from an actual challenge and route that separate request to `wp-plugin-mass-operation` → `references/wp2fa-mass-enforcement-rollout.md` → **Triagem de acesso para uma única conta**.

## Operational Workflow

The lead-capture workflow below applies to the established WordPress/SMS Funnel branch. For an optional external SMS step on a new variant, use the separate workflow above; for static no-lead pages, use the direct-LP rules.

### 1. Preflight

- Confirm target domain, vertical, country, and official quiz URLs.
- Confirm all gestor codes and SMS Funnel list URLs.
- Confirm final redirect URL(s).
- Confirm whether historical leads should be imported into WP reporting.
- Validate admin access and WP-CLI/REST access before mutation.
- Back up plugin directory and database before deployment/import/UI changes.

### 2. Cutover

Cutover means the production URL stops using the old stack and starts using the WordPress plugin.

For quiz funnels, cutover is not complete until:

- public URLs return the plugin-rendered quiz;
- no public page HTML references old Lovable/Supabase/static app assets;
- physical static folders no longer shadow WordPress rewrites;
- lead submit saves in WP;
- SMS Funnel response is stored;
- redirect preserves UTMs;
- rollback path exists.

### 3. SMS Funnel Routing

- Prefer one explicit SMS Funnel URL per gestor.
- Use fallback URL only as a safety net when no gestor/UTM-specific URL matches.
- Keep fallback blank if every gestor has its own URL and blank fallback is intentional.
- Store status as `ok:G001`, `ok:G002`, `fail:500`, `error`, `skipped`, or `historical_import`.
- Never resend historical imports to SMS Funnel.
- Treat SMS Funnel as a downstream destination unless vendor docs prove otherwise. The `add-lead` style integration may create/trigger leads but not provide reliable delete/query/sync semantics.
- Do not assume SMS Funnel dashboard visibility is real-time. If WP records `ok:G00X` and the vendor response is success, distinguish API delivery success from dashboard indexing/filter/deduplication.

### 4. Tracking Boundaries: Quiz UTMs vs SMS UTMs

Keep the two attribution paths separate:

1. **Facebook → Quiz → REC:** the WordPress quiz must preserve all incoming query params from the quiz URL into the final REC redirect. This includes `utm_*`, `fbclid`, `gclid`, and custom params. This path measures the original paid click.
2. **SMS Funnel → shortened link → REC:** SMS Funnel automations may define their own fixed `Meu Link` and generate a short URL such as `gosite.cc/...`. Those links should use SMS-specific UTMs such as `utm_source=sms`; they do not need to preserve the original Facebook UTMs.

Operational rule: for normal quiz submit, send SMS Funnel only the fields required by that integration, usually `name` and `phone`. Do not add `customized_url` just to preserve Facebook UTMs when the SMS automation already owns its own link and tracking.

Validate the values on the landed URL, not just the generated link: use [Redirect Split + UTM Preservation](references/redirect-split-utm.md) for quiz → REC and [SMS Funnel automation links](references/sms-funnel-automation-links.md) for SMS.

### 4.1 Static Chat Wrapper Contract

When migrating static chat/quiz pages that depend on a third-party ad wrapper, preserve the wrapper contract instead of productizing ad internals. Do not invent plugin fields for auctions, rewarded timeout, interstitial strategy, bids, or fallback behavior unless the wrapper owner explicitly requires them. The plugin/page should load `window.tags`, GPT, and the wrapper in the same effective order as the source HTML, then trigger only the same ad hooks at the same chat steps.

For Ciro/JBF-style chat pages, see `references/static-chat-wrapper-contract.md` before changing ad behavior. Treat wrapper logic as outside the plugin boundary; the plugin may route/render/generate the page, but the wrapper owns monetization behavior.

When investigating a suspicious wrapper suffix or source/country variant such as `_facebook_br.builder.js`, use the read-only diagnostic sequence in `references/static-chat-wrapper-diagnostics.md`: compare live HTML, request-context variations, CDN variant existence, and accessible plugin/theme/snippet code before concluding whether the variant is actively served.

### 5. Redirect Split

Business-facing UI should avoid raw JSON where possible.

Preferred UI:

- section title: `URLs de redirecionamento (split de tráfego)`;
- `+ Adicionar URL` button;
- each row has URL + numeric weight + remove action;
- one URL at `100` = 100%;
- two URLs at `50/50` = even split;
- preserve all incoming params automatically.

### 5. Lead Reports

Reports should be useful to operators, not just technical tables.

Minimum dashboard:

- total leads;
- unique phones;
- average/day;
- date range filters;
- when improving date-range UX, prefer one business-facing **Período** control backed by hidden canonical `from`/`to` inputs rather than two exposed native date inputs. Preserve the existing query contract and default dates. The picker should show two adjacent months on desktop and one month on mobile, support start/end range highlighting, month navigation, `Cancelar`/`Aplicar`, and shortcuts such as Hoje, Ontem, Últimos 7 dias, Últimos 30 dias, Este mês, Mês anterior, and Personalizado. Do not add unrelated comparison or maximum-range features merely because the visual reference contains them;
- validate date-filter changes in order: lint the changed PHP (`php -l`) and run the interval regression against the candidate; exercise the actual selector and **Aplicar** on mobile and desktop using WordPress-rendered fixtures; after deployment, repeat the native WordPress render and compare the resulting aggregate with an independent read-only query for the same bounds. Require an explicit smoke-test result, not just a successful WP-CLI exit. Update assertions tied to markup if visible inputs become hidden canonical fields;
- gestor filter;
- parcela filter;
- search by name/phone/campaign;
- leads by day, default 5 days visible;
- per-page selector for more days;
- chart block pagination/filtering independent via AJAX when possible, so clicking chart controls does not reload the entire report page;
- table default 5 leads visible;
- table pagination independent via AJAX when possible, so table next/previous controls do not reload the report page;
- per-page selector for more leads;
- responsive report layout: cards must align in a coherent grid, use full available width, collapse cleanly below tablet widths, and avoid awkward empty gaps; explicitly override WordPress admin `.card { max-width: 520px; }` when using custom report cards;
- wide report tables with horizontal overflow when needed, never one-character vertical wrapping;
- CSV export respecting filters.

For Smart Bidding SMS revenue backfill/sync, dashboard metric semantics, BRL centavo storage, API boundary deduplication, and report-scope limits, load `references/smartbidding-sms-revenue-backfill.md`.

### Human-readable SMS panels

- When asked how to improve an existing panel, compare it with the MGS Crédito Para Veículo report as a usability reference, not as a source for SMS provider events or billing. Inspect the live metrics before proposing UI, and distinguish a recommendation from a deployed change.
- Separate **Configuração** from **Relatórios**. Put the message, destination and delay next to a phone-style preview that updates locally; keep the save action explicit. Keep the admin UI in Portuguese without translating the approved customer-facing SMS. Reuse a single **Período** control for the report. Lead with provider acceptance, unique clicks and click rate; put pending/failed/blocked statuses in a secondary diagnostic area. Add a daily chart only when timestamped data supports it; define the date basis, time zone and retention range and use the same filters in the cards and chart.
- Label provider acceptance as **Aceitos pelo provedor**, not **Entregues**. Show the click numerator and the tracked, provider-accepted denominator next to the rate, particularly for tiny samples. Show **Sem base** with a zero denominator; keep unavailable data distinct from measured zero. Reuse the click rules in [Idempotency and click measurement](references/redirect-split-utm.md#idempotency-and-click-measurement).
- When the provider Inbox shows activity but the WordPress report is empty, reconcile the original request date and the worker's acceptance receipt with the exact provider message; provider-display timestamps are not a substitute for local receipt timestamps. An empty queue and clean report can hide attempts rejected before enqueueing: count exact-route POST statuses from a single access-log layer (avoid double-counting proxies), check the origin error log, and test PHP-FPM's actual read access with `getfacl` and `sudo -u <pool-user> test -r`. A proxy's `Server` header or a `0644` mode alone does not identify the rejecting layer. Test with no consent or recipient, and never replay missed sends.
- Keep visual/report-only work out of the sender, queue, message, consent and redirect paths. Check desktop/mobile readability and the empty, small-sample and populated states. For an authorized implementation, exercise the period controls and editor preview in the browser; reconcile rendered values against a read-only snapshot for the same period without collecting recipient data or sending an SMS.
- In SMS reports, when Rodolfo asks to open on the current date, select **Hoje** and load that day's metrics on entry without requiring **Aplicar**. When adding **Ontem**, put it directly below **Hoje** in the existing **Período** selector; keep **Hoje** as the opening default and preserve the other options and the site's reporting timezone. Resolve both presets on the server: **Ontem** is the previous calendar day, from its midnight up to (but not including) today's midnight, not the rolling last 24 hours or a range that includes today. Test an unfiltered opening, selecting **Ontem** and clicking **Aplicar**, then reopening the tab without a period. Assert the selected option, rendered date and aggregate agree; cover midnight rollover, including a year boundary, and pin the interval in historical reconciliation tests rather than inheriting the default.
- For SQLite-backed SMS reporting, use a read-only connection and one aggregate over half-open day bounds in the chosen timezone; test a DST boundary and keep later clicks with their original request when calculating a cohort rate. Do not read recipient-level columns. For browser QA without a real login session, render with native WordPress identities and move only the panel HTML and exact asset handles into a local, network-isolated harness; strip nonces and capture/filter admin hook output privately before printing any evidence. Distinguish that harness from a logged-in browser session.

## Historical HTTP 502 versus site outage

- Correlate `/wp-json/mgs-quiz/v1/lead` access-log failures with aggregate `sms_funnel_status` and the live REST handler before attributing 502 to Nginx or a site-wide outage. The handler can save a local lead, time out forwarding to SMS Funnel, then intentionally return 502 when `require_sms_success` is enabled.
- Classify stored transport errors in memory without exposing lead PII, integration URLs or raw vendor responses. `cURL error 28` proves a request timeout, not its network/vendor root cause or rejection by the recipient. Successful later submissions establish subsequent delivery, not recovery of the timed-out records.
- Do not automatically resend a timed-out lead: the downstream operation may already have succeeded. Require recipient-side reconciliation or a verified idempotency mechanism before any authorized replay; preserve local records and distinguish historical failures from current availability.

## Diagnostic Playbook: SMS Funnel Not Showing Leads

If Rodolfo says a lead is not appearing in SMS Funnel:

1. First distinguish test type:
   - Direct endpoint test only proves WP backend → SMS Funnel.
   - Browser/frontend test proves the actual user flow.
2. Run a real frontend submit through the public quiz page.
3. Query WP lead table for the exact test campaign/name/phone.
4. Check `sms_funnel_status` and stored response.
5. Verify response includes `success:true` and the expected `list_id`.
6. If WP shows `ok:G00X` and SMS response has correct `list_id`, likely issue is SMS Funnel dashboard delay/cache/indexing/filter/deduplication.
7. If WP shows `fail:*`, `error`, or no row, debug WordPress/backend/frontend accordingly.

## Validation Checklist

Before reporting success:

- [ ] PHP lint passes on all plugin PHP files.
- [ ] Plugin active version is correct.
- Public routes return 200.
- Public routes inherit normal WordPress global hooks unless Rodolfo explicitly requested an isolated/static page: WPCode/GTM/Yoast/pixels/head/footer changes should appear on quiz URLs like they do on posts/pages. See `wp-plugin-mass-operation/references/wp-custom-plugin-public-routes-global-hooks.md`.
- For an explicitly isolated route, preserve the approved asset allowlist. If tracking or ad delivery is in scope, verify the configured requests (for example, an actual GA4 `page_view`, not just GTM markup) and check that unrelated WordPress assets do not load. Do not add tracking or ads during a copy or slug change. See `references/static-chat-wrapper-contract.md` for wrapper-dependent routes.
- Public HTML has no old external stack references.

- [ ] WP lead row created with expected slug/UTM/gestor.
- [ ] SMS status is stored and interpretable.
- [ ] Redirect URL preserves query params.
- [ ] Admin edit screen renders.
- [ ] Reports render with filters/pagination/export.
- [ ] Backup path is recorded.

## Common Pitfalls

1. **Only testing the backend endpoint.** This misses frontend JS, button, timestamp, mask, hidden fields, and browser redirect behavior. Always test at least one real browser submit; test all variants when SMS routing is under suspicion.

2. **Physical folders shadowing WordPress rewrites.** Old static folders such as `/quiz-car-parcelas-g003/index.html` can prevent plugin routes from loading. Rename/backup folders instead of deleting.

3. **Dashboard delay mistaken for backend failure.** SMS Funnel API may return `success:true` with the correct `list_id` while the dashboard still shows zero due to delay/cache/indexing/deduplication.

4. **Copying leads during duplication.** Duplicating a quiz must copy configuration only, never leads/history.

5. **SMS Funnel config must be single-choice per quiz.** Keep the operator UI simple: when creating/duplicating a quiz, the operator chooses the one SMS Funnel link that this quiz uses. That chosen link wins for every lead from that quiz, regardless of UTMs/campaign/adgroup or whether the visitor returns later with a clean URL. UI may show existing gestor/link rows for convenience, but the primary control must be a single radio/select labeled like `Link SMS desta quiz` / `Usar este link`; avoid routing conditions in the normal UI. Raw JSON may exist only behind a hidden/advanced “Ver JSON técnico” view, never as the primary editing surface.

6. **Historical imports sent to SMS Funnel.** Imports are for WP reporting only; mark rows as `historical_import` and do not POST to external vendors.

7. **Overengineering third-party ad wrappers.** If a static chat page loads a wrapper owned by another tech team, do not convert observed wrapper calls into admin settings. A loop in source HTML is not automatically a configurable `auctions` feature. Preserve the source contract and ask/verify before changing monetization semantics.

8. **Declaring ads working from load checks only.** Seeing `gpt.js`, the wrapper script, or `window.jbftag` only proves the stack loaded. Validate the same user path as the original HTML and compare the generated HTML/JS contract: `window.tags`, script order, ad insertion hooks, CTA rewarded call, and absence of unrelated WordPress/theme pollution when static parity is required.

9. **Quiz routes should not be isolated from the WordPress site by default.** MGS quiz URLs are part of the site. If Rodolfo adds or changes global head/footer/tracking/SEO behavior in WordPress, quiz public routes should inherit it like posts/pages. Audit for `wp_head()`, `wp_body_open()`, and `wp_footer()` when validating plugin renderers; only keep a fully isolated standalone output when explicitly requested or technically required.

10. **Dropping a previously requested follow-on phase.** When Rodolfo requests a multi-phase result (for example, historical backfill plus a daily sync) and later says “faz o 1”, treat that as sequencing the first phase—not as cancelling phase 2—unless he explicitly cancels it. Preserve the remaining phase as an open requirement, verify the original thread/session before claiming it was never requested, and close the task only after each requested phase is either implemented or explicitly deferred by Rodolfo. A compacted summary saying “sem cron” is secondary to the original actionable message.

11. **Reporting template scope as if it were per-quiz scope—or vice versa.** Separate every frontend change into: (a) template-level code/CSS, which affects all quizzes using that `layout_template`; and (b) runtime configuration such as `car_image_url`, which affects only the edited quiz unless configs are deliberately migrated in bulk. Before deployment, query how many active quizzes use the template. In the final report, state both scopes explicitly, including which other visual models were untouched. For transparent-image work, do not imply that adding one asset changes arbitrary configured images; validate the exact quiz config by readback.

12. **Misreading the SMS Funnel dashboard as the integration source of truth.** For a read-only vendor audit, reconcile four separate surfaces: dashboard credits/sends, list counts, selected automation settings, and the WordPress-side `ok:G00X`/`list_id` evidence. An empty SMS Funnel `Integrações` screen does not disprove direct `add-lead` ingestion. On each automation detail screen, read the selected list text, `Enviar apenas para novos leads` versus all leads, active/action toggles, delay, template, ActiveCampaign flag, and quiet-window flag; `innerText` alone is insufficient for selected form values. Timestamp capacity counters, take a second snapshot to detect live consumption, and distinguish confirmed dashboard state from architectural inference. For the secure browser procedure, use `local-browser-automation/references/credentialed-dashboard-readonly-audit.md`.

13. **Server-rendered anti-spam timestamp inside page cache.** If a public quiz embeds `ts` in PHP/HTML and the REST endpoint rejects values older than six hours, page cache can serve a timestamp that is already expired even to a new mobile visitor. Diagnose by extracting the hidden `ts` from the bare URL and comparing it with a cache-busted fetch; `cf-cache-status: DYNAMIC` does not rule out WordPress page cache such as WP Fastest Cache. The durable fix is to reset the hidden timestamp with `Date.now()` when the public JavaScript initializes and again on persisted `pageshow`, while preserving the backend minimum-fill and maximum-age checks. Bump the asset version, purge page cache, then validate every affected bare URL in a real mobile browser: HTTP/JS 200, expected asset version, fresh DOM timestamp, visible form, no horizontal overflow, and no error. A stale-timestamp POST and a fresh-but-invalid POST may verify the two backend branches without creating a lead; confirm the lead-row count is unchanged.

14. **Treat “igual à referência” as measured visual and copy parity, not thematic similarity.** Capture the reference and production at the same viewport, extract computed geometry/CSS for the card, header, hero, list, CTA, proof row, trust row, disclaimer and footer, then reproduce those dimensions, relative positions and every text block the user explicitly marks as different. Apply only the explicitly requested structural differences (for example, removing the secondary email button); do not silently replace marked copy with a safer rewrite after the user has required literal parity. When marked promotional copy contains a fixed number, record its user/reference provenance and never report it internally as measured telemetry. Finish with a side-by-side image review plus DOM checks for overflow, clipping, exact copy and removed elements; a page with merely similar colors or hierarchy is not complete.

15. **Do not use a client-side random timer when the requested counter must follow real page views.** Implement a same-origin server endpoint backed by an atomic daily database row keyed to an explicit business timezone. For a base-plus-views display, define whether the first view shows the base (for example, `base + views_today - 1`), increment once per page load, share or partition the row exactly as requested, disable caching on the POST response, and retain the base as frontend fallback. Validate sequential increments, cross-variant sharing, a new-date fixture reset, concurrent increments with no lost updates, cleanup of fixture rows, and the absence of the retired `Math.random`/`setTimeout` path before reporting success.
