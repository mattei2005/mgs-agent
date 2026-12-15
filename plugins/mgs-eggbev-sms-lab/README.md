# SMS da Quiz — editor Eggbev

This plugin keeps the authenticated WordPress menu and page slug `mgs-eggbev-sms-lab` on the single-site `https://eggbev.com`. Release 2.0.0 replaces the simulator UI and POST actions with the live message editor. It does not receive leads or call SimpleTexting. Saving a template affects messages subsequently claimed by the separate sender. `{link}` maps to the existing Eggbev article. No simulated counters, delay setting, or contact fields are exposed.

The editor requires `manage_options`, WordPress nonce and the current template revision. It writes the template atomically outside the webroot. The historical simulation options remain intact and unused. See [production transport and rollback](../mgs-eggbev-quiz-sms/README.md).
