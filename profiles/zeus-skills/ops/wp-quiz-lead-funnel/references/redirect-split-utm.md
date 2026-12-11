# Redirect Split + UTM Preservation

## Goal

Redirect the visitor to the configured REC/sales page while preserving the acquisition query. The trigger depends on the quiz branch.

## Required Behavior

- **Lead capture:** Do not redirect before the server returns `ok:true`. Support weighted splitting only when the quiz is configured with multiple destinations.
- **Direct traffic, no lead capture:** Intermediate choices stay on the quiz; only final controls navigate. Keep the REC URL fixed by configuration, never supplied by an incoming query parameter.
- Preserve incoming URL keys unless the destination already defines that key. Include UTMs, `fbclid`, `gclid`, and custom keys. When matching an existing model, probe duplicate-key behavior with `?tag=first&tag=second`; do not infer that preserving parameters means preserving duplicates. For the SHEIN V2 model, keep the destination's value if set; otherwise keep the first incoming value. In JavaScript, iterate `new URLSearchParams(location.search)` and set each key only if `new URL(configuredRec).searchParams` does not already have it, reusing the same destination `URL` through the loop. Do not concatenate raw query strings, which can alter escaped values or duplicate keys.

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

1. Prepare a synthetic query with UTMs, `fbclid`, `gclid`, a custom encoded value such as `custom=a%2Bb%26c`, a duplicate key such as `tag=first&tag=second`, and `empty=`. Also check a bare quiz URL and, when configured, a key already present on the REC URL.
2. For lead capture, submit a test lead and verify there is no redirect on simulated SMS failure when require-success is enabled. For direct traffic, click every final control and verify that no intermediate choice leaves the quiz. For a two-step Yes/No flow, check all four combinations locally and exercise both final controls through actual browser navigation using synthetic parameters.
3. Parse the resulting URL with `URL.searchParams` or `urllib.parse.parse_qsl(..., keep_blank_values=True)`; compare the exact destination and decoded values against expectations. Verify the actual final destination still contains the expected query and renders the intended article. Checking an `href` alone misses redirects that strip parameters.
