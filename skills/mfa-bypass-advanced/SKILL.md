---
name: mfa-bypass-advanced
description: Deep MFA bypass testing: backup codes, push fatigue, state tampering, recovery flaws
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [web, api, mobile-api]
tags: [mfa, otp, totp, 2fa, backup-codes, push-fatigue, remember-device, recovery, step-up]
related_skills: [auth-bypass, api-hacking, bug-bounty-reporting]
---

# MFA Bypass — Advanced

Goes past the shallow auth-bypass MFA checklist (backup-code brute + skip param) into the full MFA state machine: code-space math, server-side state tampering, device-trust hijack, push fatigue, replay windows, and recovery-flow resets.

## When to Use

- Auth-bypass recon found MFA as a second factor and the naive `skip`/`mfa=0` param failed.
- Testing a fresh account where you control both credentials and the enrolled factor.
- APIs with `remember_device`, `trusted_device`, or `mfa_state` fields in responses.
- Flows with recovery codes, "trust this browser", push/number-matching approval, or step-up MFA on privileged actions.

## Procedure

### 1. Map the MFA state machine first
Intercept every request in enroll → challenge → verify → post-auth. For each hop record: what state token (session flag, signed JWT claim, cookie, hidden field, `flow_id`) carries "MFA done", and whether it's validated server-side or trusted client-side.
*Check:* Request the post-auth resource (`/api/v2/me`, dashboard) directly with a session that has only step-1 completed. A 200 = interstitial is cosmetic.

### 2. Backup-code enumeration with lockout math
Count the code space before brute-forcing. Typical: 8–10 alphanumeric chars with an ambiguous-character-free alphabet (e.g. 16 or 32 chars, no 0/O/1/I).
- Space ≈ alphabet^len, but codes are sampled without replacement from it: expected guesses to hit one of N active codes ≈ space / (2N).
- Compare against the lockout threshold: 10-digit base32 space ≈ 1e15 → infeasible at any sane lockout. **But** 4-digit or 6-digit numeric recovery PINs (space 10^4/10^6) vs lockout=5×/hour is enumerable at ~5–20 req/s from rotating IPs, or unrestricted if lockout only locks the code (not the account).
*Check:* Send 5 wrong codes; observe whether lockout blocks the *account*, only the *code*, or nothing; time the reset. Recompute feasibility: `(rate_limit_bypass_rate × window) vs space/2N`.

### 3. Response tampering — verify the server, not the client
On the verify endpoint, flip success signals in every direction:
- `{"mfa_verified": false}` → true; `"status":"pending"` → `"approved"`; error codes → success codes; HTTP 403 body → 200 with crafted success JSON.
- Test **mfa_state server-side check**: set the field, but also *delete* it, replay it from another session, and re-sign JWT claims `mfa=true` if the token is HS256 with a weak/leaked secret or `alg:none`.
- The discriminating test: does the server consult its own `pending_mfa` row keyed to the session, or just read what you sent?
*Check:* After each tamper, hit a *different* authenticated endpoint (not the one the response was for). Bypass only counts if a fresh server-side check passes.

### 4. Remember-device pre-setting via the stolen initial token
If a "trust this browser for 30 days" checkbox exists, the device cookie is issued at *first* MFA completion. Attack: from a session where you only know the password (no factor), submit the remember-device enrollment request (`POST /mfa/trust` with `device_id`/fingerprint) reusing a captured post-MFA token, or forge/set the trust cookie directly and replay it before the victim completes setup.
*Check:* Log out, log back in with password only → if you land post-auth without a challenge, the trust grant was never re-bound to a verified MFA event.

### 5. Push fatigue + approval-channel abuse
- Spam `POST /mfa/push` in a loop (10–30×) — auto-approve misconfigs and accidental taps. Legacy flows without number matching are the target; note whether the prompt shows location/code (number matching) and whether the request body lets you suppress that.
- Test rate limit on *sending* pushes (often unlimited), not just verifying.
- If the approve endpoint is client-callable (mobile API), send `approve` for a pending challenge ID you never initiated.
*Check:* Loop pushes for 2 min, then check challenge status; also submit `decision: approve` for a challenge created by a second session.

### 6. Replay, reuse, and recovery resets
- **OTP reuse:** submit the same TOTP/OTP code twice in two requests; consume it in one session and replay in another.
- **TOTP step window:** compute the current TOTP, then immediately replay at t+30s — servers that verify against a rolling ±1 window without consuming (HOTP counter) accept it.
- **Skip-URL/state manipulation:** if the interstitial redirects via `/mfa?next=/dashboard&state=xyz`, decode `state` — if it's a client-side base64 blob (not server-issued), rewrite it to `verified` and hit `next` directly.
- **Recovery flows:** "lost your device" paths that email a reset link — complete password+email reset and observe whether MFA is silently *removed* or disabled without re-verifying the old factor or reauth. Same for support-initiated resets and SMS fallback swap.
- **Step-up gap:** enumerate privileged actions (API keys, password change, payout) reachable with just the session cookie when MFA is enrolled — MFA that only guards login is absent everywhere else.
*Check:* For recovery: from a second session with only password+email access, finish the flow and confirm login with no MFA challenge.

## Pitfalls

- Lockouts from step 2 testing can disable your own test account and mask later findings — pace wrong-code attempts or use a throwaway account per code-space test.
- Response tampering wins that only fool the *frontend* (UI shows logged in, but API still 403s) are false positives — always verify with an independent privileged endpoint.
- Replay findings are single-use if the server burns the code on first failed *or* successful attempt — retest 3× before reporting; a one-time fluke may be a race, not a design flaw.
- Push fatigue "success" via your own accidental tap on a test device is not a finding — confirm server-side challenge state was approved without the matching gesture.
- Some MFA state lives in the IdP (SSO/OIDC), not the app — tampering app-side tokens does nothing; test the `amr`/`acr` claims and the callback validation instead.
- Don't conflate "MFA bypassed" with "MFA reset" — a recovery-flow reset requires attacker-controlled email; scope the finding accordingly.

## Verification (MANDATORY)

1. **Fresh reproduce:** reset the target account (unenroll/re-enroll MFA or use a clean account) and rerun the winning technique end-to-end from a new session. One clean pass, not a replay of cached state.
2. **Negative control:** rerun the identical request *without* the tamper/abuse (no modified field, no trust cookie, single push) — it must fail with the normal MFA challenge. If the control also succeeds, the MFA isn't enforced at all and this is an auth-bypass finding, not MFA-specific.
3. **60s artifact check:** within 60s, capture (a) the tampered request/response pair, (b) a second authenticated privileged action succeeding post-bypass (API key created, data exported), (c) server log/audit trail showing the event if visible.
4. **Verdict:** if 1–3 all hold → `CONFIRMED: MFA bypass via <technique>, impact <account takeover / privilege action without factor>`; else `REJECTED` and **delete** captured artifacts, test accounts, and any enrolled trust devices.

## Handoff

- **auth-bypass:** if negative control shows MFA never enforced, escalate there for the primary auth chain.
- **account-recovery-abuse:** recovery flows that drop MFA are usually the same weakness in the reset pipeline — chain findings there.
- **bug-bounty-reporting:** assemble the request/response pairs, lockout math, and impact statement into the report.
