# Lockout-safe SSH hardening

Use when investigating suspicious SSH activity or reducing public SSH exposure without breaking administrative or automation access.

## 1. Classify the real dependency surface

Before recommending a firewall change, inspect metadata only:

- effective `sshd -T` values and listening addresses;
- login-capable users and authorized-key entry counts, without reading or displaying key material;
- active inbound SSH sessions and retained successful-login metadata;
- provider/cloud firewall ownership and local firewall state;
- provider or emergency-console availability;
- known jobs and agents that use SSH.

Separate **inbound-to-this-host** from **outbound-from-this-host**. Blocking public inbound `22/tcp` normally does not affect local gateways, outbound APIs, Discord connections, or SSH initiated from the VPS toward another server. It can break administrators, bastions, CI, backup systems, or other automation that logs into the VPS, so reconcile those consumers first.

### Verify authentication evidence before containment

1. Freeze one absolute UTC start/end for all hosts. Read the actual SSH unit's journal with `journalctl -u <ssh-unit> --since "$START_UTC" --until "$END_UTC" -o json --no-pager`. Filter on the host and count failed attempts, accepted authentications by method, opened sessions, and distinct source IPs separately; a capped tail or a retry with a moving window is not a comparable count.
2. Check actual retention before ranking hosts. A successful uncapped `journalctl` query can still cover only part of the requested window. Read current and rotated/compressed `auth.log*` under the same bounds; resolve legacy timestamps using the host timezone and the window year, and reconcile copies by host, `sshd` PID, source IP, source port and timestamp (allow only demonstrated sub-two-second clock/serialization differences). Count accepted logins separately from PAM session opens; correlate the latter within five seconds by PID in either source. Report per-source coverage and leave unmatched evidence explicit. For journal entries, corroborate trusted process metadata (`_EXE`, `_UID`, `_SYSTEMD_UNIT`) as well. No `last`/wtmp row does not disprove a noninteractive SSH session; an opened session does not establish the operator, authorization, or commands run.
3. Reconcile source addresses and timing with the approved bastions, operator egress, and job owners. Keep raw source and session evidence private, publish counts by host and window, and label unrecognized sources as unattributed pending corroboration—not as proven intrusions. Distinguish a successful connection from the auditor from unrestricted public exposure because the auditor may be allowlisted.
4. When real privileged sessions remain unattributed, preserve logs before routine updates or reboot and escalate the highest-risk host first. Name what the owner can confirm without credentials, and test the alternate access path before proposing exact containment.

## 2. Never remove the only working access path

If no validated SSH key exists, do not disable password authentication, root login, or public port access. A safe sequence is:

1. verify the provider/emergency console in practice;
2. create or select a dedicated administrator and install only the public key;
3. keep the current session open and prove two fresh key-authenticated sessions;
4. arm a time-bounded rollback before changing authentication or firewall state;
5. disable SSH password authentication while public port access remains available;
6. validate private WireGuard/Tailscale or a stable bastion path;
7. restrict public `22/tcp` in runtime first, run positive and negative tests, then make the rule persistent;
8. mirror the final policy in the provider and host firewalls and cancel rollback only after both agree.

For dynamic residential IPs, prefer WireGuard/Tailscale or a stable bastion. Do not whitelist a broad ISP range. A provider-firewall `/32` is suitable only for a proven stable egress address.

## 3. Validation and rollback

Keep authentication hardening and network closure as separate gates. For each gate record:

- exact before/after state;
- active and fresh-session readback;
- provider-console test;
- rollback timer and cancellation evidence;
- provider firewall, host firewall, nftables and Fail2Ban agreement;
- authorized source success and unauthorized/public-path failure.

Firewall, `sshd_config`, production keys, and access-policy changes remain Critical Subset operations. Discovery or design approval does not authorize mutation.

### RunCloud-managed non-SSH port closure

Treat the RunCloud firewall list as a staged policy, not the live packet filter. For an unnecessary globally open port:

1. Freeze the exact API rule ID plus `type`, `port`, `protocol`, `ipAddress`, and `firewallAction`; require the complete global-rule baseline to match before mutation.
2. Prove the service dependency independently. For inbound SMTP, read the live MX records and server/webapp inventory; external MX delivery means closing inbound `25/tcp` does not require stopping Postfix or changing outbound mail.
3. Delete only the exact rule, GET/list until it is absent, then call the firewall **deploy** endpoint. Rule deletion without deploy is control-plane drift, not closure.
4. Poll the target port externally until closed, while positively rechecking the preserved web/admin ports and public application health.
5. On any failure after deletion, recreate the semantic rule with the exact payload, deploy again, and require exactly one matching rule plus restored external reachability. Do not require the recreated rule to reuse the deleted numeric ID; provider-generated IDs can change.
6. Preserve provider-agent routes that are managed outside the displayed global-rule list. An externally reachable management-agent port is not automatically an unauthorized firewall rule when the control plane owns it separately.

Freeze deletion and recreation/deploy in one rollback-capable manifest and request one exact Critical confirmation after all dependency discovery is complete.

## 4. Executive reporting

Answer the owner's lockout concern directly:

- say whether changing the port/firewall **now** is safe;
- name the current replacement access path, or state that none is validated;
- distinguish which MGS workloads are outbound and therefore unaffected;
- identify any unknown inbound consumer as a residual risk;
- recommend the next reversible phase rather than proposing an all-at-once lockdown.
