---
name: password-reset-poisoning
description: "Reset link poisoning: host header matrix, token capture, entropy, binding"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, auth, reset, host-header]
    related_skills: [auth-bypass, host-header-attacks, api-hacking, bug-bounty-reporting]
---

# Password Reset Poisoning

Full playbook for password-reset flow attacks: absolute-URL generation from client-controlled headers, reset-token capture and replay, token entropy math, token-to-user binding flaws, reset-of-reset chaining, mass reset methodology, and dual-part (text/plain + HTML) email analysis. Deeper than the reset step in `skills/auth-bypass` — go here when the reset flow is the target itself.

## When to Use
- The app sends password-reset / magic-link / email-verification / invite emails with absolute links, or exposes a reset endpoint accepting `email`/`token` params. Any email delivery where the link host could come from a request header.

## Procedure

1. **Capture baseline flow.** Request a reset for a test account you own; save the raw POST (all params) and the email it produces — BOTH MIME parts. diff text/plain vs text/html: apps often poison the HTML `<a href>` but leave plain-text safe (or vice versa); the plain part is where users' mail clients show the raw URL for free.
   *Check:* baseline table: endpoint → params → link URL per MIME part → link host derived from (config vs header).

2. **Header injection matrix on the reset request.** Resend with each header set to your capture domain (`attacker.tld`), one variable at a time, recording which email part changes: `Host: attacker.tld`, `X-Forwarded-Host: attacker.tld`, `X-Forwarded-Proto: https` (fix scheme), `Origin: https://attacker.tld`, `Referer: https://attacker.tld`, `X-Original-URL`/`X-Rewrite-URL: /attacker` (proxy-rewrite style), plus combined `X-Forwarded-Host` + `X-Forwarded-Port: 8080` (port lands in link). Also try the path variant: `Host: attacker.tld` + `X-Original-URL: /reset?token=CAPTURED` if links embed full paths. Many frameworks only trust one — the matrix IS the finding. Keep a per-header hit/miss table per MIME part.
   *Check:* poisoned email received with attacker.tld in at least one part — screenshot/quote the raw email source (headers + body), not the rendered view.

3. **Token capture via attacker-hosted link.** Point your capture domain at a listener logging full path+query+fragment (`python3 -m http.server` behind a reverse log, or a webhook service); cloudflared quick tunnel works for labs. Click/fetch the poisoned link as the victim would: the reset token arrives as `?token=...`. If the app uses `#fragment`, note that fragments never reach servers — use a JS-beacon page (`location.search+location.hash` sent via image src) to capture both. Also test path-based tokens (`/reset/TOKEN`) — log them too.
   *Check:* listener log shows the victim-shaped request with the token, within the token's lifetime window.

4. **Token entropy analysis.** From N observed tokens (request ~10 resets, vary nothing else), estimate the charset and length. Expected space = charset^length: 6 digits = 10^6 ≈ 1M (brute-forceable against a no-rate-limit reset endpoint with the token-param request replayed at ~200 rps ≈ 80 min for one account); 8 hex = 4.3e9 (marginal); 32+ hex/base64url = 2^128+ (dead end). Sequential/gap-prone values (UUID v1 time-ordered, millisecond timestamps ± jitter) shrink the real space to the timestamp window — compute the window from two tokens' distance. Document: charset, length, real space, observed attempts-per-second the endpoint tolerated, expected crack time.
   *Check:* entropy table quoted with the two-token sample that derives the charset/length claim.

5. **Token lifecycle + binding flaws.** Test each: (a) no expiry — use a token >24h old; (b) reuse after successful reset — reset again with the SAME token; (c) not single-use — two resets with one token; (d) token-vs-user binding — request reset for account A, then submit A's token to the reset-confirm endpoint with B's email/user_id in the body or URL — if B's password changes, tokens are unbound; (e) reset-of-reset — if a confirmation response contains a new link or the "email updated" flow re-sends with the same poisoning vector, poison the reset confirmation itself so a victim's legit reset leaks its token mid-flow; (f) response-body token leak — check the reset-request and reset-confirm API responses for the token (`{"reset_token":...}`, HTML debug comment, X- header); (g) reset request reveals enumeration (different responses/timing for existing vs nonexistent email) — pair with (a)–(c) for unauthenticated ATO of any known email.
   *Check:* per-flaw evidence row: raw request/response pair. For (d), quote A's token changing B's password and B logging in with the new password.

6. **Mass reset methodology.** Once one vector works (header poison, unbound token, or leaked token), script the reset-request across the target's user list (from enumeration or IDOR'd user IDs per `skills/api-hacking`), rate-limited to the observed tolerance, logging: email → poisoned-link status → token received → reset confirmed. Verify takeover end-to-end on 2–3 accounts you control before claiming scale; cap the run at the number you can verify.
   *Check:* script log with per-account outcomes and ≥2 verified takeovers on test accounts owned by the tester.

## Pitfalls
- Poisoned link in the email ≠ vulnerability: some mail providers rewrite/sandbox links, and some apps validate the token's issuance origin server-side — the proof is the token actually being accepted after capture.
- A poisoned link you generate yourself proves generation; a link the VICTIM flow generates proves impact — re-run the poisoned request as the real victim flow (same endpoint, same params) before claiming the user would receive it.
- Rate limiting may key on the reset-request endpoint but not the token-submit endpoint (or vice versa) — the brute-force viable endpoint is whichever one lacks it; test both separately.
- Cached CDN responses can echo a poisoned Host for OTHER users' requests — check if the poison persists for a request you did NOT send (cache poisoning overlap; see `skills/host-header-attacks`).
- Token accepted with wrong email in body may just be ignored (email read from token server-side) — confirm by reading the actual changed account's login, not the response message.
- 60s matters: many tokens expire in 10–15 min but mail delays can eat that — timestamp capture vs use.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: new reset request → new poisoned email → new token captured → reset completed and the NEW password logs in on the target account. Tool-UI summaries don't count; quote the email source and the login response.
2. Negative control: the same flow with clean headers and a legit email must produce a link pointing at the legitimate domain and the token must NOT work outside its owner/binding — proves the check detects the flaw, not normal delivery.
3. Artifact check after 60s: re-verify the account state with an independent login (not the reset response), confirm the poisoned URL was not cached/served to other users unintentionally, and confirm token expiry/reuse behavior claims by re-testing.
4. Classify every finding CONFIRMED (quoted email source + request/response pair) or REJECTED (reason) and delete rejected items from the report draft.

## Handoff
- Host header trust issues broader than reset (cache poisoning, SSRF via Host) → `skills/host-header-attacks`.
- Reset endpoint accepts IDOR'd user IDs / token params through the API surface → `skills/api-hacking`.
- General auth-flow chaining (post-takeover session, OAuth overlap) → `skills/auth-bypass`.
- Takeover report with entropy + impact math → `skills/bug-bounty-reporting`.
