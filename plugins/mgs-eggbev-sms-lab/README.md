# SMS da Quiz — editor Eggbev

This plugin keeps the authenticated WordPress menu and page slug `mgs-eggbev-sms-lab` on the single-site `https://eggbev.com`. Release 2.1.0 adds a dispatch delay in minutes, displays the active sender and shows live send/click analytics. It does not receive leads or call SimpleTexting. Stored settings apply to new consented requests, without changing pre-existing queue jobs. `{link}` uses a same-domain tracking redirect to the fixed article. No simulator or recipient controls are exposed.

The editor requires `manage_options`, WordPress nonce and the current template revision. It writes the template atomically outside the webroot. The historical simulation options remain intact and unused. See [production transport and rollback](../mgs-eggbev-quiz-sms/README.md).
