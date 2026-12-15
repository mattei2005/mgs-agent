# Redirect Split + UTM Preservation

## Goal

Redirect the visitor to the configured REC/sales page while preserving the acquisition query. The trigger depends on the quiz branch.

## Required Behavior

- **Lead capture:** Do not redirect before the server returns `ok:true`. Support weighted splitting only when the quiz is configured with multiple destinations.
- **Direct traffic, no lead capture:** Intermediate choices stay on the quiz; only final controls navigate. Keep the REC URL fixed by configuration, never supplied by an incoming query parameter.
- **Quiz → REC:** Preserve campaign keys (`utm_*`, `fbclid`, `gclid`) and custom keys according to the configured model. For MGS Direct Quiz parity, exclude `page_id`, `p`, `mgs_dq_country`, and `mgs_dq_slug`, because they can select a different WordPress route. Iterate `new URLSearchParams(location.search)` and append a key to the same `new URL(configuredRec)` only if it is not excluded and the destination does not yet have it. A value preset on the REC wins; otherwise the first incoming value wins. Do not concatenate raw query strings when merging into a destination that may already have parameters.

## Operator UI

Use business-facing rows, not raw JSON:

- Section title: `URLs de redirecionamento (split de tráfego)`
- Button: `+ Adicionar URL`
- Row fields: URL + weight
- Remove action for extra rows
- Helper text: show computed distribution

Examples:

- One row: URL + `100` → 100% to that URL.
- Two rows: URL A `50`, URL B `50` → even split.
- Three rows: 70/20/10 → weighted split.

## Validation

1. Prepare a synthetic query with UTMs, `fbclid`, `gclid`, a custom encoded value such as `custom=a%2Bb%26c`, a duplicate key such as `tag=first&tag=second`, `empty=`, and any routing keys that should be excluded. Also check a bare quiz URL and, when configured, a key already present on the REC URL.
2. For lead capture, submit a test lead and verify that simulated SMS failure prevents navigation when require-success is enabled. For direct traffic, enumerate visible choices from the DOM and start each test from a fresh entry. Click each intermediate option at least once; assert the URL stays put, the previous step hides, and the next question is visible and focused. If intermediate choices actually branch, traverse every distinct branch instead of rendering only the first path. Exercise every final button through actual browser navigation with synthetic parameters, not just `href` inspection.
3. Test mobile and desktop, including a short mobile viewport when a new question adds options. Use viewport width to confirm the breakpoint, then compare `documentElement.scrollWidth` and `body.scrollWidth` with `documentElement.clientWidth` for overflow; desktop `innerWidth` includes classic scrollbar space. Scroll each tested control into view before a real click and verify the next question appears on-screen after changing steps.
4. Parse the resulting URL with `URL.searchParams` or `urllib.parse.parse_qsl(..., keep_blank_values=True)`; compare the exact destination and decoded values against expectations. Verify that the landed URL retains the expected query and renders the intended article. Checking an `href` alone misses redirects that strip parameters.

## Static quiz edits and cache verification

1. Before staging, fetch the same bare URL with `curl --compressed -D public.headers "$url" -o public.html` and with `curl --compressed --resolve "$host:443:$origin" -D origin.headers "$url" -o origin.html`. Compare both with the last approved snapshot using `sha256sum` and `diff -u`. Check cache status, age and last-modified when they differ; confirm whether the diff is edge formatting or actual source copy. A cache hit can hide a newer origin edit, and purging can publish that edit. Reconcile material differences before any write or purge. With unresolved consent drift, stage off-site, preserve both versions and ask which consent text is authorized; never overwrite the origin with a stale public body or purge to see what happens.
2. Apply only the intended text, answer markup, or CSS diff to the reconciled source; preserve routing and assets. Back up the exact origin pre-state outside the webroot and stage on the same filesystem. Compare the origin file hash again under the deployment lock before atomic replacement. After installing, confirm the expected origin bytes first, purge only the authorized URL(s) if needed, and repeat the default-cache bare GETs and real browser clicks. A cache-busted or `no-store` fetch is not evidence of what a normal visitor receives.
3. When a visual effect is requested only for mouse hover, use `(hover: hover) and (pointer: fine)`, not a desktop-width breakpoint or an unconditional `:hover`; keep a separate visible keyboard focus. First confirm the test browser reports a fine hover-capable pointer. If headless reports `(hover: none)` and no pointer, use headed Chromium/Xvfb, then separately run a touch-enabled context and verify the idle/hover/unhover states, no navigation on hover, and real clicks/taps.

4. For a screenshot-marked copy correction, transcribe the full marked region first and map separately what to remove, what to move, and the exact target line. If new copy must read as a continuation, verify it is immediately below the requested line with the same computed typography on mobile and desktop, except for properties the user explicitly changes. Style only the named line or control when its neighbor must stay unchanged. Keep unmarked legal pages/footer and redirect behavior outside the edit; removing preview notices never enables data capture or SMS.

## Static form-only previews

1. Fingerprint the original HTML and local assets with `sha256sum`; compare origin, public bytes and the inventory when available. Confirm the separate route is unoccupied both on disk and via a plain public GET. Stage outside the webroot on the same filesystem and promote without overwriting an unexpected target (e.g. `mv -n -T`, then verify the staging directory moved and the destination hashes match). Update only the clone's canonical URL. Do not forward the original to the preview. If public sharing is authorized, use `noindex` and keep the URL out of campaigns; `noindex` is not access control.
2. Insert the requested inputs and legal control at the final step without rewriting the existing question or changing CTA styling. Scope tracking propagation to final CTA anchors (e.g. `.options .cta`), not all anchors in the step: a new legal link would otherwise be treated as a REC CTA. Keep the empty/skip path available for an optional form; if someone starts filling it, validate the entered name, phone and unchecked-by-default terms control before continuing. Use `type=tel`, `inputmode=tel` and current region-specific numbering metadata for the stated market. A `+1` prefix and ten digits alone don't distinguish US numbers from other NANP countries; acceptance in a preview is format validation, not proof of ownership.
3. Make the preview browser-only: do not serialize input values, use storage or attach a submission endpoint. Prevent implicit Enter submission, omit form-control names that could be serialized, and block form submissions and script-driven network connections on the isolated preview (`form-action 'none'; connect-src 'none'` in its CSP, with no analytics or third-party scripts). Clear entered values on successful navigation and on restored history. Tell visitors the form is optional and entries are not saved or sent; do not use this as a substitute for SMS consent in a live funnel.
4. Run the real browser matrix on short mobile and desktop. Use synthetic inputs for valid, wrong-region, unchecked terms, Enter/implicit submit and empty skip paths. If the preview includes optional SMS consent, verify both boxes start unchecked and a valid visitor reaches the same article with SMS consent checked or unchecked. Click the final CTA and inspect the actual landed REC URL, including preserved tracking and omitted routing keys. Verify that legal links point to the verified brand URLs and do not receive tracking or form values. Record outgoing requests before and during navigation; assert no form POST, PII in any request, or provider request, even with the SMS box checked. Recheck original HTML/assets and preview origin/public bytes before reporting.

5. For a phone-mask request, verify the requested placeholder and the live formatting independently. Test sequential typing, deletion and paste with a country prefix on mobile and desktop. Keep the existing region validator independent of the mask: a correctly formatted number may still be outside the requested market. Never turn a visual mask into storage, submission or consent.

## Live SMS consent and verification

- Keep legal links and the REC CTA intact. Check every combination of the existing article checkbox and any new optional preference in the browser on mobile and desktop. Intercept the exact intake POST and assert its payload: the article checkbox controls only the existing article request, additional unchecked-by-default controls do not implicitly grant that consent, and an unconnected preference does not change the current payload or trigger a request on its own. Verify actual navigation and tracking for every combination; compare layout, text and default state independently. Submit only the normalized phone and explicit consent for the authorized message, not names, tracking or unrelated preferences.
- Before opening a paid SMS transport to visitors, exercise the exact PHP-FPM runtime, not PHP CLI alone: PHP-FPM ACLs and `open_basedir` can differ. Keep its encrypted spool outside the webroot in a directory already allowed by that runtime, without widening PHP-FPM or editing system settings. Keep the API credential in the consuming process through 1Password, never on the intake host. Verify a producer heartbeat gate, one durable worker, atomic claim, opt-out handling, and no replay after ambiguous provider results.
- For a US NANP no-send canary, require the worker to short-circuit the fiction-only `555-0100`–`555-0199` range before any provider request. Submit a valid reserved number through the exact public form and inspect its local receipt, consent, and deduplication; use an isolated transport double to verify the real provider payload/status branches separately. Never describe this as a real SMS or as delivery proof. If changing the slug, cut over the endpoint, canonical HTML, and old-link forward together, then purge/read back both exact URLs.

- When converting a simulator into a live editor, unregister simulated actions as well as hiding the UI, and leave historical simulation data untouched. Start from the currently sent live text, not the simulator's stored template. Connect the saved value to the real sender and verify native WordPress authorization, nonce, save/readback, stale-write rejection and provider length/opt-out constraints. In an isolated fixture save a different message, then assert the exact provider payload after link substitution using a send double; verify the live service sees the saved revision with a no-send canary. Do not modify the live text merely to prove the test.
- If an operator reports no handset SMS after the quiz redirects, correlate the intake receipt with the provider's exact message ID without printing recipient data. HTTP 201 (and later GET 200 of the message object) proves creation, not delivery. If the response lacks delivery status, use a verified delivery report/dashboard; do not infer carrier failure from the absence of a status or resend an accepted message blindly.

## Static quiz slug cutover

1. Read the old route and its asset hashes at origin; confirm the literal new path is free both on disk and in public routing. Record the rollback target. For a standalone quiz, stage the existing HTML and local assets outside the webroot on the same filesystem. Change the canonical entry URL, not the REC or the redirect script. Promote without replacing an unexpected destination, then confirm the new HTML and asset hashes at origin before touching the old route.
2. Keep one live quiz. If old links were shared and retirement was not requested, replace the old quiz with an exact-route forward to the fixed new URL; keep the previous files outside the webroot for rollback. Use an existing scoped HTTP redirect facility if available; for an isolated static route that must not touch global config, use `location.replace(newUrl + location.search + location.hash)` with a fixed new URL that has neither query nor fragment, plus a visible fallback link. This hop preserves the original query and fragment; duplicate handling and routing-key exclusions belong to the later quiz → REC hop. Report a browser forward as such, not as an HTTP 301/302.
3. Apply the cache verification above to both changed URLs. Open the new URL directly and the old URL with synthetic parameters in a browser. Verify that the new URL is canonical, that the old hop preserves the query and fragment, and that the live quiz still leads to the unchanged REC. Record hashes, both route roles, and rollback in the deployment receipt.
