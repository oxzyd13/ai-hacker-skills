---
name: account-recovery-abuse
description: "Account recovery abuse: security questions, OTP flaws, reset races."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, bug-bounty, auth, osint, otp, web]
    related_skills: [auth-bypass, osint-deepdive, bug-bounty-reporting]
---

# Account Recovery Abuse

Test account recovery flows (password reset via security questions, email/SMS OTP, recovery codes, support-assisted recovery) for logic flaws: answerable questions, weak OTP design, races between email/phone changes, and pre-auth endpoint exposure.

## When to Use
- A target exposes self-service account recovery: "forgot password", security-question challenge, OTP/email verification step, "lost my recovery codes", or a support chat/agent-assisted identity-verification form.
- Chain naturally with OSINT (public info answers security questions), auth-bypass (recovery endpoints as pre-auth surface), and password-reset poisoning (Host-header/link tampering in the recovery mail).

## Procedure
1. **Map the recovery surface.** Enumerate every recovery path: forgot-password form, OTP challenge UI, recovery-code entry, security-question fallback, support/agent identity-verification flow. Note which endpoints are pre-auth (accessible while logged out) and which are post-auth (e.g. "add backup email"). Instrument with a proxy; capture full request/response for each step, including step number and state fields (tokens, user IDs, `step` params).
   *Check: write-up lists every recovery endpoint with its auth requirement and full request/response pair.*
2. **Score security questions against OSINT.** Collect the challenge questions, then answer them from public data: social profiles (birth date, pet names, first school, city history — see osint-deepdive), breach corpora (old passwords, phones), domain WHOIS, résumés. Brute-forceable questions (e.g. US states, months, "favorite color" with tiny enumerations) score highest. Test whether wrong answers change the response (error text, latency, step counter) — a distinguishable response enables unlimited enumeration.
   *Check: each question has a confidence score (public-info source cited), candidate answers, and a response-distinguishability note.*
3. **Probe OTP logic flaws.** For the OTP/verification step: (a) reuse a valid code for a second attempt or different flow; (b) test expiry (wait out the window, then replay); (c) check sequential/predictable codes (collect several codes, diff them); (d) inspect responses for code leakage (code echoed in JSON, `verify=0` vs `verify=1` flags, response diffing to brute-force char-by-char); (e) brute-force codes without lockout/rate-limit (send 000000–999999 for 6-digit codes if the endpoint allows it); (f) change the account email/phone, then request recovery — check whether the OTP still goes to the OLD address/number (stale destination race).
   *Check: matrix of each flaw tested with raw request/response evidence; any code replay, leak, or unthrottled brute is flagged.*
4. **Assess recovery codes.** When codes are issued: measure length/charset (entropy: 8 hex chars = 32 bits vs 16 alphanumeric = 95 bits); test single-use enforcement (redeem, then redeem again); test whether codes are issued on registration without user notice, delivered in plaintext email, or predictable. Low-entropy codes go to the brute-force path from step 3e.
   *Check: entropy estimate in bits recorded; reuse attempt evidence captured.*
5. **Test change-then-recover races and identity re-verification gaps.** Trigger a sensitive change (email change, password change), then immediately use the recovery flow: does recovery bypass re-verification of the NEW credential, or accept the old one? Sequence: change email → recover via old email still in session/state; recover → change email → old reset link still valid. Also check identity re-verification on the support path: what documents/data does the agent-assisted flow accept, and can self-attested data (which OSINT supplies) satisfy it? Document the social vector: what an agent reads off a forged/farmed identity proof.
   *Check: timeline of each race with timestamps showing old credential accepted after change; support-flow data requirements inventoried.*
6. **Classify and stage the chain.** Rank findings by impact: pre-auth account takeover (security question + OSINT, OTP brute) > stale-destination recovery (old email/phone) > code reuse > answerable-but-rate-limited. Note what each unlocks next (session tokens, PII, secondary accounts via the same email).

## Pitfalls
- OTP requests to a changed destination may be asynchronous — wait for the actual email/SMS before declaring the old-destination flaw; some systems send to BOTH destinations (verify which code is accepted).
- Rate limits often apply per-IP or per-attempt-window but not per-account-per-window: brute from the exact lockout model you observed, not an assumed one.
- Recovery endpoints frequently skip CSRF/logging middleware — a working exploit there may not transfer to post-auth endpoints; verify each endpoint independently.
- A "wrong answer" response difference may exist only on the FIRST step (user existence), not the question itself — don't conflate user enumeration with answer enumeration.
- Recovery codes generated client-side or seeded from timestamps are replayable across resets — capture a full code-issuance cycle before judging.

## Verification (MANDATORY)
1. **Fresh reproduce:** from a clean session/proxy run, re-execute each flagged exploit end-to-end and quote the raw request/response proving account access or verification bypass. A remembered result or UI summary is not evidence.
2. **Negative control:** run the same flow with a known-secure configuration (expired OTP, already-used code, wrong security answer) and confirm it FAILS — proves your detection keys on the flaw, not on the endpoint.
3. **60s artifact check:** tokens, verified state, and redemption flags expire or invalidate — wait 60 seconds, re-run the exploit, and re-login to confirm the takeover still holds. Replay success that dies after 60s or on re-login is REJECTED.
4. **Classify:** mark each finding CONFIRMED (evidence quoted: request, response, timestamps) or REJECTED (reason: rate-limited, code expired, destination updated). Delete every REJECTED item from the report draft before handoff.

## Handoff
- Recovery endpoints as pre-auth surface → `auth-bypass`
- Reset-link tampering / Host-header injection in the recovery mail → `password-reset-poisoning`
- Security-question answer sourcing, breach data → `osint-deepdive`
- Report write-up and severity → `bug-bounty-reporting`
