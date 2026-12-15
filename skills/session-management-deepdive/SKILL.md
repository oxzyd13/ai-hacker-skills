---
name: session-management-deepdive
description: "Session security deepdive: token entropy, fixation, invalidation, rotation, cookies"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, sessions, cookies, tokens, jwt]
    related_skills: [auth-bypass, api-hacking, web-exploitation, bug-bounty-reporting]
---

# Session Management Deepdive

Full-lifecycle session analysis going past auth-bypass's session section: token generation strength, fixation vs inheritance, server-side invalidation, concurrent sessions, rotation on privilege change, cookie scope, opaque-token side channels, refresh-token families. Goal: one CONFIRMED flaw per class, evidence as raw cookie + request pairs.

## When to Use
- App issues session cookies, opaque tokens, or refresh tokens and auth-bypass's session step is done — now enumerate the whole session lifecycle for the report.
- Account-takeover hunting where JWT tampering is dead-ended and the session layer is the remaining surface.

## Procedure

1. **Harvest tokens and measure entropy.** Collect 20–30 fresh session tokens (register/login per new incognito session). Decode base64 and inspect structure: embedded timestamps, user IDs, counters; constant substrings across tokens = static salt/server fingerprint; padding = short seed. Check PRNG structure: consecutive-token Hamming distance and same-second prefix sharing.
   *Check:* table of N tokens → bit-length, distinguishing constant substrings, and at least one structural decode (e.g. `dXNlcjE...` base64 of `user1|<unix_ts>`). Predictability only counts if you can produce the NEXT token before the server does.

2. **Timestamp and sequential-ID encoding.** For tokens with visible time components: verify whether the timestamp field is seconds vs ms vs epoch offset; if a token = `userID|timestamp|MAC` with guessable/absent MAC, rebuild a token for an adjacent user ID. For sequential IDs: request M registrations, diff tokens bytewise, try generating token N+1 from N's increment pattern.
   *Check:* a locally reconstructed token accepted by a live endpoint (200 on an authenticated route) — raw request quoted.

3. **Fixation vs inheritance.** Fixation = pre-login token still valid AFTER login (planted via subdomain cookie injection, open redirect, or shared link; victim logs in; attacker replays the planted value). Inheritance = post-login session carries pre-auth state that should be regenerated (cart/user-id fields, pre-auth CSRF token, same ID upgraded in place). Test: capture `Set-Cookie` unauthenticated, log in, compare the authenticated cookie byte-for-byte.
   *Check:* identical token value before and after auth, and a privileged action succeeding from a separate client replaying that value.

4. **Invalidation matrix — logout, password change, email change.** Server-side invalidation is the only thing that matters. Matrix: for each of logout / password change / email change / MFA disable / OAuth unlink, capture the cookie BEFORE the event, replay it AFTER via curl, record accept/reject. Logout that only clears the cookie client-side, password change keeping old sessions alive, and email change not killing sessions are all common and all ATO-relevant (stolen session survives victim's remediation).
   *Check:* matrix with one raw `curl -H "Cookie: ..." <authed-endpoint>` response per cell; every 200 on a pre-event cookie is a finding.

5. **Concurrency, lifetime, and rotation on privilege change.** Concurrent session caps: log in from 3+ independent curl sessions — no limit means stolen cookies are harder to evict; if a cap exists, verify the OLDEST session is killed, not the newest. Lifetime: absolute vs sliding expiry (`exp` vs last-activity refresh), server-side idle timeout (replay a week-old cookie). Rotation on privilege change: after sudo-mode / step-up auth / role change, the session ID MUST rotate — replay the pre-escalation cookie against a post-escalation privileged endpoint.
   *Check:* pre-privilege-change cookie still authorized on the elevated endpoint (raw response), or concurrent-session count response showing no eviction.

6. **Cookie attributes, opaque-token side channels, refresh-token families.** Attributes: HttpOnly (absent → XSS session-theft chain), Secure, SameSite (None without Secure is a finding), Path/Domain scope — `Domain=.example.com` lets ANY subdomain (attacker-registered or XSS-able) read the session cookie; note whether a `__Host-` prefix would prevent it. Opaque tokens: diff `/api/session/info`-style responses echoing per-token metadata (`created_at`, `last_ip`, `user_agent`) — a server-side store infoleak side channel. Refresh tokens: replay a USED refresh token after rotation — acceptance (no token-family detection) is a rotation gap; also test whether refresh leaks the new access token before invalidating the old one (race window).
   *Check:* `Set-Cookie` headers quoted per cookie; one reused-refresh-token request pair showing accept/reject.
## Pitfalls
- Entropy weakness without server acceptance is noise: a locally predicted token must be accepted by a live endpoint or it's REJECTED.
- Remember-me / persistent cookies are a separate token class — test their logout behavior separately.
- Sliding expiration makes idle-timeout findings flaky; replay the stale cookie twice, 60s apart.
- `Domain=.example.com` findings need an actual subdomain cookie-set vector (XSS, subdomain takeover) — otherwise it's a hardening note, not a vuln.
- Refresh-token reuse may kill the family on the SECOND replay — replay 2–3 times before concluding, record which family survives.

## Verification (MANDATORY)
1. Fresh reproduce from zero: new browser profile, new login, re-harvest tokens, re-run the entropy/fixation/invalidation checks — the flaw must appear in the fresh run's raw output, not earlier captures.
2. Negative control: replay with the CURRENT valid cookie must succeed; replay with an unrelated user's cookie must fail — proves the check separates the flaw from normal operation.
3. Artifact check: re-run the key replay after 60s — caches, sticky sessions, and grace periods fake invalidation success; the 60s result must match the immediate one.
4. Classify every finding CONFIRMED (raw request/response + cookie values quoted) or REJECTED (reason quoted); delete REJECTED items from the report draft.

## Handoff
- Predictable tokens / weak MACs / crackable signing secrets → `skills/password-attacks`.
- Session theft via XSS or subdomain takeover → `skills/web-exploitation`.
- Impact enumeration on session-bearing APIs → `skills/api-hacking`; fixation/invalidation context → `skills/auth-bypass`.
- Report with severity ranking → `skills/bug-bounty-reporting`.