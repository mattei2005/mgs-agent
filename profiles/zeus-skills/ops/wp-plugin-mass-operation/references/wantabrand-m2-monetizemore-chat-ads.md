# Wantabrand — MonetizeMore/M2 chat ads

Use this when operating or explaining MonetizeMore/PubGuru triggers for `wantabrand.com` chats or an explicitly authorized exact article URL. The chat behavior below does not automatically transfer to articles.

## Durable facts

- `wantabrand.com` is a MonetizeMore/M2 implementation, not the standard JBF/Ciro wrapper flow.
- For chat-plugin changes, limit writes to `/home/runcloud2/webapps/wantabrand/wp-content/plugins/mgs-chat-funnels/` unless explicitly authorized otherwise. For article work, use the separately approved exact URL; do not modify the chats, quiz, or vendor dashboard by inference.
- **Never replicate Wantabrand ad implementation to any other site by default.** Rodolfo confirmed Wantabrand is the only MGS site in the M2/MonetizeMore network with this plugin ad configuration. Any request to edit another site's chat/plugin must start from that site's own provider/config, not from Wantabrand's M2/PubGuru branch.
- If Rodolfo asks for a change to **all sites**, **all chat plugins**, **all funnels**, **mass rollout**, or any broad/multi-site plugin operation that could touch chat/ad behavior, pause and explicitly ask whether Wantabrand should be included or excluded. Do not assume broad wording includes Wantabrand, because he may ask "all" by mistake.
- The visual chat ad pattern must remain the same as the other MGS chats, but the implementation/provider is exclusive: standard chats use JBF/Ciro; Wantabrand uses M2/PubGuru.

## Correct Wantabrand/M2 user flow

Rodolfo confirmed the target flow:

1. User enters the chat.
2. User answers the first popup/gate questions.
3. The gate CTA triggers **Rewarded** via `.pg-rewarded`.
4. The user starts answering the in-chat questions.
5. The user reaches the in-chat question with value/amount answers (example: "até 500" plus the other two options).
6. **After the user answers that value/amount question**, the chat shows the inline ad known operationally as **Bloco do Topo**.
7. The Bloco do Topo is the same ad block used in REC articles, but the relevant rule here is that its **moment of appearance follows the same timing/pattern as the other chats**.
8. When the user clicks the final offer, the **Interstitial** block fires. That interstitial is installed/configured by M2 side and should not be reimplemented by MGS unless Rodolfo/M2 explicitly asks.

In short:

```text
Popup/gate → Rewarded
Answer in-chat value/amount question → Bloco do Topo inline ad appears after that answer
Final offer click → Interstitial
```

Important correction: the Bloco do Topo does **not** appear "on the value question". It appears **after the user answers** that question. Do not phrase or implement this as insertion before/inside the value options.

## Expected M2 config

```json
{
  "ad_provider": "m2",
  "ad_company": "monetizemore",
  "ad_domain": ""
}
```

## PubGuru loader

Chat routes with a `.pg-rewarded` trigger rendered in the initial HTML load PubGuru once with `defer`, so the DOM is parsed before the initial scan. On an article, read the existing loader before proposing a change; do not duplicate it or change the loader for unrelated routes.

```html
<script type="text/javascript" defer src="https://c.pubguru.net/pg.wantabrand.js"></script>
```

`gpt.js`/`securepubads` may appear at runtime as dependencies loaded by PubGuru. Do not treat that as MGS/JBF code if the source loader is PubGuru.

## Rewarded trigger requirements

The rendered chat source should include M2 rewarded trigger information:

```html
<!-- MGS Chat Funnels: MonetizeMore/M2 mode. Rewarded ads trigger from .pg-rewarded buttons. -->
```

```js
const rewardedButtonClass = "pg-rewarded";
```

Main gate CTA:

```html
<button id="aq-cta" class="pg-rewarded">TRANSFERIR PARA ESPECIALISTA →</button>
```

## Extending an M2 Rewarded unit to an exact article URL

1. **Verify the route and the live provider gate.** Walk the quiz to the exact article and record the WordPress post ID (for example, `body.postid-*` cross-checked with the public post REST link). On separate bare and no-cache campaign-tagged loads, verify one PubGuru loader and inspect only `window.pgDomain.rewarded` and `window.pgDomain.rewardedAllowedUrls`. The latter can be a JSON-encoded string; parse it and compare using the served wrapper's URL-matching semantics. A globally enabled Rewarded flag or a saved dashboard rule does not mean this article is eligible. If absent, give M2 the canonical article URL and ask for a published match that accepts campaign query parameters and the supported custom-button selector. Do not override the allowlist or Traffic Cop.
2. **Separate the modal from ad delivery.** A custom modal can be tested locally without ads while awaiting M2. For an authorized deployment through Ad Inserter, verify a genuinely unused block and restrict insertion to the exact article using **Lists → Post IDs → whitelist**. Verify the intended mobile/source behavior and that direct visits, desktop and adjacent posts stay unchanged. Use selectors verified against the target theme; keep live top/interstitial blocks, the quiz, and the existing PubGuru loader intact. Do not copy Smart Bidding's loader or `lazyAdTop`; ask M2 separately if exact prefetch timing or top-ad sequencing matters.
3. **Prove binding and behavior before declaring it live.** Render a single provider-confirmed `.pg-rewarded` opt-in CTA in the initial HTML so it exists when PubGuru scans; adding the button only when opening the modal can miss that scan. Read back `data-google-rewarded="true"` before a real opt-in test. If testing binding locally, preserve the actual loader and place the probe button in the initial markup; DOM presence proves nothing about binding. Verify the exact GPT Rewarded unit, request/ready timing and visible playback after the click separately; the request may precede opt-in when PubGuru preloads. Confirm decline/no fill leaves the article usable and preserves the existing ads. If the path or binding is missing, default to a gated QA preview and report the exact vendor-side action, unless the owner explicitly authorizes a live modal independently of M2 as described below. A visible modal does not imply that an ad is ready.

## Ad Inserter canary for a pending PubGuru activation

1. **Scope the preview.** Use a verified empty block for a new modal and reuse that exact block for revisions. In Ad Inserter set **Lists → Post IDs → whitelist** to the exact REC post ID. Use a separate mobile QA query flag alongside the original campaign UTM; the quiz should only carry those parameters to the REC. Keep the quiz, normal traffic, PubGuru loader and existing placements unchanged. When the CTA is unbound, explain the M2 pending state on click and leave the article usable.
2. **Persist only what needs to change.** On an insertion change via WP-CLI, read `ai_load_extract()` in the installed release to determine whether the current-version embedded extract or `ad_inserter_extract` actually wins; a saved `ad_inserter` block alone may never be inserted. Back up both values, compute with the installed `ai_generate_extract()`, and require that removing only the new block from `used_blocks` and the intended hook recovers the old index apart from its timestamp. Update only the effective extract; restore it first if rolling back the insertion. On a markup-only revision, compare the existing `<script>` byte for byte and require that block options, provider CTA class, dismissal handler, post-ID rule and effective index are unchanged. Do not rebuild that index or purge the whole site for a styling edit.
3. **Validate on the original QA link.** Follow `creative-output-design` for screenshot parity. Click both quiz paths and confirm each preserves the QA flag and UTM and opens exactly one modal on the REC. If the text dismissal is replaced with a close icon, retain its handler and accessible name, then physically click it and confirm the article remains open with no new Rewarded request. Check normal mobile traffic without the QA flag and at least one desktop or neighbouring route as controls. Report the QA link, exact block and vendor-side action separately; verify binding and playback only after M2 publishes eligibility.

## Live modal independent of M2 — explicitly authorized article

Keep modal visibility separate from ad eligibility. When Rodolfo explicitly authorizes an article modal on ordinary mobile Facebook traffic before M2 binding, use the existing scoped block; do not keep the QA query as a visibility dependency or wait for ad readiness to open it. For the SHEIN REC on Wantabrand, the scope is post `61943` and existing Ad Inserter block `6`: mobile/coarse pointer + `utm_source=facebook`, with or without the former QA flag. For a code-only revision, compare the rest of the option and the effective extract by digest; do not regenerate the insertion index. Preserve the original `.pg-rewarded` selector and single loader, and do not request or play ads from modal-open logic. An unbound CTA must dismiss to the same article. Verify Yes and No in a real mobile browser, desktop/direct/non-Facebook and an adjacent post as negatives, and confirm provider binding separately. SB/Yolo's visible modal before a click proves presentation order, not guaranteed ad fill or identical no-fill handling. This exact article decision does not authorize an equivalent production release on other routes.

## Bloco do Topo inside the chat

The inline ad shown between chat messages is **not** the rewarded trigger and **not** the final interstitial. It is the display/top placement called **Bloco do Topo**.

Clarification from Rodolfo: he did **not** mean the block follows the same pattern as REC articles. He meant this is the same block used in REC articles, while the **appearance timing in the chat** should follow the same pattern as the other chats.

For standard chats, the visual/timing pattern is:

1. The user answers the configured in-chat question.
2. The chat inserts an ad placeholder at the same point used by the other chats.
3. The code calls `window.onInfinitePostLoaded()`.
4. The ad provider detects/fills the new block.

For Wantabrand/M2:

- Keep the same timing and visual location as the other chats.
- Current M2 top-block placeholders confirmed by Rodolfo:

```html
<pubguru data-pg-ad="wantabrand_mob_top"></pubguru>
<pubguru data-pg-ad="wantabrand_desk_top"></pubguru>
```

- Insert one placeholder wrapped in a neutral chat container, e.g. `.pubguru-chat-ad.pubguru-chat-ad-top`, **after the value/amount question has been answered**, matching the other chats' timing. Choose `wantabrand_desk_top` for desktop viewport (`min-width: 768px`) and `wantabrand_mob_top` for mobile/tablet viewport.
- **Do not call `window.onInfinitePostLoaded()` for the M2/PubGuru top block.** Rodolfo confirmed this caused the interstitial to appear early before final offer click.
- After injecting the chosen `<pubguru data-pg-ad="...">`, register only that tag with PubGuru via `window.pga.adunitManager.defineObserveredNode(adSlot)` when available, with short retry if PubGuru is still loading. This is the safe dynamic-render path for the top block without firing the global infinite-post/interstitial hook. Register asynchronously (`setTimeout(..., 0)`) and wrap in `try/catch`; a PubGuru registration/render issue must never block the next chat question/buttons.
- Reserve vertical space for the top block before PubGuru fills it (`min-height: 420px` for `wantabrand_mob_top`, `300px` for `wantabrand_desk_top`, centered wrapper, `margin: 28px 0 28px`). PubGuru mobile native/display creatives can be taller than the initial placeholder; if the wrapper only reserves ~280px, the native ad title/CTA can paint over the next chat question/buttons. If PubGuru marks the slot `pg-disabled`, collapse the wrapper back to height/margin 0.
- Contain the top-block wrapper so PubGuru creative DOM cannot visually escape into chat bubbles/questions: `position: relative`, `overflow: hidden`, `isolation: isolate`, `width: 100%`, `flex-shrink: 0`; set the `<pubguru>` tag itself to `display:block; max-width:100%`. This is required on Chrome Android where PubGuru may inject positioned/full-width creative nodes after the chat continues.
- Mobile scroll fix: `#chat-box` must have `min-height: 0` inside the flex column, and bottom pinning must use both `chatBox.scrollTop = chatBox.scrollHeight` and `lastElementChild.scrollIntoView({block:'end'})` inside `requestAnimationFrame`. This prevents Chrome Android from visually jumping back above the newly rendered question/buttons when PubGuru expands the inline iframe.
- Keep JBF/JBFTag-specific wrapper calls out of the public source. If shared templates contain JBF logic for non-M2 sites, inject that logic conditionally server-side so rendered M2 public source has no `jbf`, `jbftag`, `showRewardedAds`, or `requestRewardAds` literals.
- Validation should include both source checks and a real browser flow: popup/gate → CTA → answer first in-chat question → answer value/amount question → assert exactly one top-block tag appears, using the expected viewport slot (`wantabrand_desk_top` on desktop, `wantabrand_mob_top` on mobile/tablet). Also assert the next chat question/buttons continue after the ad; a loaded ad that stalls the flow is a failure.
- Important desktop/mobile caveat: PubGuru config may mark a slot `pg-disabled` if that slot is not enabled for the current device/viewport. If a slot is present in DOM but height 0/`pg-disabled`, inspect `window.adUnits` and coordinate with M2 to publish/enable the matching slot. Do not try to force a mobile-only slot to render on desktop from MGS code.

## Final offer click / Interstitial

Do not assume final offer click is Rewarded.

For Wantabrand/M2, Rodolfo confirmed final offer click should fire the **Interstitial** configured by M2. MGS should preserve the outbound offer click and not replace it with a rewarded-only flow. If M2 intercepts final offer clicks via their script, let their script handle it.

## Must be absent in public source unless explicitly provided by M2

Validate these are zero/absent on `view-source:https://wantabrand.com/chat/car/br1` and `.../chat/emp/br1`:

- `jbf`
- `jbftag`
- `showRewardedAds`
- `requestRewardAds`
- `assets.jbfdigital.com.br`
- raw placeholders like `{{...}}`

For the M2 top-block branch, `window.onInfinitePostLoaded()` must not be called. It caused the interstitial to fire before final offer click. It may remain only in the non-M2/JBF branch, gated away from Wantabrand/M2.

## Validation checklist after M2 top block tag is added

- Compare the chat bubble/button aesthetics against a known-good legacy chat such as `eggbev.com/chat/car/br1` before reporting done. M2/PubGuru fixes must not change answer button layout: legacy `.button-container` has `margin-right:18px`, `max-width:75%`, `float:right`, `align-items:flex-end`; buttons use `width:100%` and do **not** use `width:fit-content`, `margin-left:auto`, `align-self:flex-end`, or `min-width:220px`.
- If Wantabrand/PubGuru global CSS changes the popup/gate width or capitalizes `Sim/Não`, fix only the gate scope (`#quiz-container > div { box-sizing: content-box !important; }` and `#quiz-container .aq-answer { text-transform: none !important; }`). Do not touch `.pubguru-chat-ad-top`, `showAd()`, `registerPubGuruTopBlock()`, scroll pinning, or top-block height/containment when doing this aesthetic gate fix.
- Public source has PubGuru loader.
- Gate CTA has `.pg-rewarded`.
- The M2-provided top-block div/class appears only at the intended in-chat insertion point.
- For M2/PubGuru, `window.onInfinitePostLoaded()` must not be called by the top-block branch; if it remains in shared JBF code, verify it is gated away from M2.
- Browser flow: popup/gate → rewarded trigger → in-chat value/amount question answered → top block appears after that answer → no interstitial before offer click → final offer click remains M2-controlled.
- No JBF/JBFTag wrapper calls are present.

## Reporting discipline

Do not paste raw `[REPORT-INFRA]` blocks in Rodolfo's operational task thread. Send infra records to `#alerts-infra` via the infra report script/webhook, and keep the task thread clean.
