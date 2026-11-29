# New-domain DNS and onboarding preflight

## 1. Resolve the target account and assigned nameservers

For a nameserver question during domain purchase, query `GET /zones?name=<exact-domain>&per_page=5` with the approved account credential. Reduce output to the zone identity, account identity, zone status and `name_servers`. Read the returned account identity rather than treating the token title as proof of ownership.

If the target is not visible through that credential, report that limit. Do not replace the missing target result with another domain's nameserver pair, or infer that the domain is absent from every account.

## 2. Diagnose registrar-first delegation

When nameservers were changed before zone creation, query NS and A through two resolvers:

- `https://dns.google/resolve?name=<exact-domain>&type=NS`
- `https://cloudflare-dns.com/dns-query?name=<exact-domain>&type=NS`, with `Accept: application/dns-json`

Repeat with `type=A` as needed. Inspect the DNS JSON `Status`, answers and diagnostic comments; HTTP success alone is not DNS success. `SERVFAIL` accompanied by `Not Authoritative` or `No Reachable Authority` can be consistent with delegation to servers not yet serving the zone. Report that as a supported possibility, not completed propagation or a uniquely proven cause. Do not describe waiting alone as a fix for an unconfigured authoritative zone.

## 3. Bind the proposed change before provisioning

Present the exact domain, Cloudflare account, plan, origin IP, proxy flag and SSL mode under the confirmation required by current policy. Keep unrelated server discovery out of a nameserver-only lookup. Treat approved new-zone work separately from ownership changes, billing changes or token permission changes.

After authorized zone creation, persist its returned ID and independently read the same zone before any retry. Read back its assigned nameservers and DNS records; request a registrar adjustment only if the target's assigned pair differs from the registrar configuration. This is an onboarding acceptance sequence, not evidence that any particular deployment has already completed.

## 4. Validate each stage separately

Track these as distinct states:

1. Domain registered.
2. Registrar nameservers set.
3. Cloudflare target zone active and delegation verified.
4. DNS records point to the approved origin through the intended proxy mode.
5. Origin application and certificate ready.
6. Public HTTPS and the requested application routes validated.

A purchased domain, visible zone or successful A-record write does not establish that the landing pages exist. Return the concrete missing stage and its evidence rather than claiming end-to-end completion.
