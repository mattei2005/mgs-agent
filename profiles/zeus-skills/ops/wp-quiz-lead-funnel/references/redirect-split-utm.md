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
2. For lead capture, submit a test lead and verify there is no redirect on simulated SMS failure when require-success is enabled. For direct traffic, click every final control and verify that no intermediate choice leaves the quiz. For a two-step Yes/No flow, check all four combinations locally and exercise both final controls through actual browser navigation using synthetic parameters.
3. Parse the resulting URL with `URL.searchParams` or `urllib.parse.parse_qsl(..., keep_blank_values=True)`; compare the exact destination and decoded values against expectations. Verify the actual final destination still contains the expected query and renders the intended article. Checking an `href` alone misses redirects that strip parameters.

## Static quiz slug cutover

1. Read the old route and its asset hashes at origin; confirm the literal new path is free both on disk and in public routing. Record the rollback target. For a standalone quiz, stage the existing HTML and local assets outside the webroot on the same filesystem. Change the canonical entry URL, not the REC or the redirect script. Promote without replacing an unexpected destination, then confirm the new HTML and asset hashes at origin before touching the old route.
2. Keep one live quiz. If old links were shared and retirement was not requested, replace the old quiz with an exact-route forward to the fixed new URL; keep the previous files outside the webroot for rollback. Use an existing scoped HTTP redirect facility if available; for an isolated static route that must not touch global config, use `location.replace(newUrl + location.search + location.hash)` with a fixed new URL that has neither query nor fragment, plus a visible fallback link. This hop preserves the original query and fragment; duplicate handling and routing-key exclusions belong to the later quiz → REC hop. Report a browser forward as such, not as an HTTP 301/302.
3. After a slug or copy change behind Cloudflare APO, compare origin bytes and `curl --compressed` GETs of the bare public URLs. A cache-busted request or `no-store` fetch can show new content while the public cache still serves the old response. If needed under the authorized deployment, purge only the exact changed URLs and repeat the same default-cache GETs. Then open the new URL directly and the old URL with synthetic parameters in a browser, verify the new canonical URL and that the old hop preserves the query and fragment, and click through to the unchanged REC. Record hashes, both route roles and rollback in the deployment receipt.
