---
name: rate-limit-bypass
description: Rate limit bypass: headers, IP rotation, proof for triagers
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, hermes]
metadata:
  hermes:
    tags: [rate-limit, 429, bypass, ffuf, api-testing, bug-bounty]
    related_skills: [race-condition, api-hacking, bug-bounty-reporting]
---

# Rate Limit Bypass

Practical methodology for characterizing and bypassing rate limiters on APIs
and web endpoints: identify what the limiter keys
on, enumerate bypass classes, measure reset windows, and produce
triager-ready evidence (throughput numbers, code/time tables) so reports
don't get rejected as "no impact" or "unreproducible".

## When to Use

- An endpoint returns `429 Too Many Requests` or silently throttles/delays
  responses after N requests.
- Login, OTP verification, password reset, coupon redemption, or search
  endpoints cap abusive use and that cap is the only control.
- You need to establish whether the limit is per-IP, per-user, per-session,
  or per-endpoint before testing abuse scenarios.
- A report needs measured numbers, not "I sent a lot of requests".

## Procedure

1. **Detect and fingerprint the limiter.**
   *Check:* Send a controlled burst (e.g. 50 rapid requests) and record
   response codes, `X-RateLimit-Limit` / `X-RateLimit-Remaining` /
   `X-RateLimit-Reset` / `Retry-After` headers, response latency drift, and
   any soft throttling (200s that get slower, empty bodies, challenge pages).
   Silent limiters (slowing without 429) are the most commonly missed.

2. **Determine the rate-limit key.**
   *Check:* Vary one dimension at a time — different IP (X-Forwarded-For),
   different session cookie/token, different account — and see which change
   resets the counter. Header-based resets that work from a single client
   mean the limiter trusts client-supplied identity.

3. **Test the bypass classes.**
   *Check:* Re-run the burst with each variant and confirm the counter
   resets or the 429 disappears:
   - Client-supplied IP trust: `X-Forwarded-For`, `X-Real-IP`,
     `X-Originating-IP`, `True-Client-IP` with arbitrary values.
   - Keying granularity: per-user limit but per-IP enforcement (or vice
     versa) — register/rotate test accounts to fan out.
   - Route normalization: `/api/Login` vs `/api/login`, trailing slash
     `/api/login/`, pluralization `/api/logins`, path traversal
     `/api//login`, `/api/%2e/login`.
   - HTTP method switch: POST limited but PUT/PATCH/GET-with-body not.
   - Content-type switch: JSON body vs form-encoded vs XML parsing the
     same parameters through a different code path.
   - Parameter pollution: duplicate the sensitive parameter
     (`otp=111111&otp=111111`) or split it so the limiter and the handler
     disagree on which value counts.
   - Concurrency: fire the last N allowed requests simultaneously; window
     counters that increment after the check lose. For full race tooling
     follow the race-condition skill.

4. **Rotate egress and measure the reset window.**
   *Check:* When the limit is genuinely per-IP, rotate egress (proxy pool,
   cloud functions, IPv6 ranges you control) and measure: how many requests
   per identity per window succeed, and exactly when the counter resets
   (timestamp the first 429, retry every 10s until it clears). Report the
   reset window precisely — "resets after 60s, allows 5 attempts" is
   evidence; "it was slow" is not.

5. **Automate throughput measurement.**
   *Check:* Use `ffuf -rate -t`, `feroxbuster --rate-limit`, or a Python
   asyncio script to hold a constant requests/second and log
   `(timestamp, code, latency)` per request. Export the log as your
   evidence table instead of hand-rolled curl loops.

6. **Quantify impact.**
   *Check:* Convert bypass into business terms: OTP brute-forced in X
   seconds (6-digit code, Y attempts/min), password spraying at Z accounts
   before lockout triggers, coupon redeemed N times. A bypass with no
   quantified abuse scenario is a rejected report.

## Pitfalls

- Don't rely on a single bypass; limiters often layer IP + user + endpoint
  keys. Find which layer actually blocks.
- `X-Forwarded-For` may be parsed (first IP) but enforced from a different
  header, or ignored at the app but honored by the WAF/CDN layer only.
- Shared egress (corporate proxy, VPN) pollutes measurements — always test
  the negative control from clean egress.
- Some limiters only count successful responses; failed logins are
  unlimited. Confirm which side is counted.
- Bursting can trip WAF blocklists and burn the target's error budget —
  keep request volume proportional to what the proof needs.
- Time-window limiters may be sliding, not fixed; a "reset" observed once
  may not recur at the same interval.

## Verification (MANDATORY)

1. **Fresh reproduce:** Re-run the full bypass from a clean state (new
   session, cleared counters, reset window elapsed) and capture raw output
   (response codes, headers, timestamps) — not your earlier notes.
2. **Negative control:** Repeat the identical burst WITHOUT the bypass and
   confirm the limiter fires (429/throttle). Without this, a flaky limiter
   or friendly-mode target explains the result.
3. **Artifact check (60s):** Confirm the saved evidence files exist and
   match the run: request log with codes/latencies, screenshots of
   `Retry-After` headers, throughput table.
4. **Verdict:** Mark the finding CONFIRMED only if bypass + negative
   control + quantified impact all hold; otherwise REJECTED — delete the
   rejected artifacts and report honestly. Rate-limit findings die as
   "no impact" or "unreproducible" without this discipline.

## Handoff

- **race-condition** — concurrent-request bypasses and last-request-wins
  counters.
- **api-hacking** — auth/IDOR testing on the same endpoints once the limiter
  is characterized.
- **bug-bounty-reporting** — turning measured throughput into a report that
  survives triage.
