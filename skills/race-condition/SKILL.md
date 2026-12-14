---
name: race-condition
description: "Race conditions: TOCTOU, limit overrun in payments, coupons, API quotas"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, web, api, logic]
    related_skills: [api-hacking, web-exploitation, bug-bounty-reporting]
---

# Race Conditions & TOCTOU

Exploiting check-then-act windows: coupon reuse, payment double-spend, withdrawal over-balance, vote/OTP/2FA limit overrun, multi-threaded redemption. Use when a feature has a state change gated by a check (balance, quota, single-use token, rate limit).

## When to Use
- Payments, coupons, transfers, redemption codes, OTP verification, email-change confirmations, any `if (check) { update }` server logic.

## Procedure
1. **Map stateful endpoints.** From the request history, list endpoints that mutate state with a pre-check: apply coupon, transfer funds, redeem code, vote, confirm email (token), claim reward.
   Check: each candidate has a documented request + the check it bypasses.
2. **Prove the window exists cheaply.** Send N identical requests with a tight client (single raw socket, last-byte-sent technique: open N connections, send all but the final byte, then release together). Native parallelism beats thread.sleep jitter; `last-byte` sync works best on HTTP/1.1 keep-alive; for HTTP/2 use single-packet attack (many headers/streams in one frame burst).
   Check: at least one run shows responses timestamped within ~50ms of each other.
3. **Pick the payload per goal:** coupon — apply 30x, then cart total shows 30 discounts; withdrawal — N concurrent withdrawals totaling > balance; single-use token — confirm email/2FA reset with token used twice (one on your session, one on a victim-crafted session if reporting account takeover); limit overrun — send limit+1 votes/OTP guesses and count accepted.
   Check: final state contradicts the intended invariant (negative balance, double discount, token reuse accepted).
4. **Handle variable-latency defenses:** if responses serialize, target the DB write, not the handler — add tiny randomized padding so requests land inside one DB transaction window; retry the burst 10-20x, timing varies per run.
   Check: reproduced at least twice, or reproduced once with server logs proving concurrency.
5. **Quantify impact:** compute money/units gained in a single burst; state worst-case per-burst loss × automation. Account-takeover paths (token reuse, password-reset race) outrank money paths in severity.

## Pitfalls
- Idempotency keys, DB row locks (`SELECT FOR UPDATE`), or queue-based processing kill the race — check responses for `idempotency` headers before concluding "not vulnerable".
- Sending from one HTTP client with connection pooling silently serializes your own requests; use raw sockets.
- An accepted-but-failed business response (200 with `success:false`) is not a hit; count only invariant violations.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote raw request/response pairs and the resulting server state (balance, order total, count) — not client-side claims.
2. Negative control: run the same burst against an endpoint with a genuine mutex/idempotency guard; accepted-request count must stay at 1, proving your method measures real concurrency, not retry noise.
3. Artifact check: re-check the account state after 60s (async settlement can silently revert the exploit) and re-login before finalizing totals.
4. Classify each finding CONFIRMED (invariant violation quoted from server state) or REJECTED (reason: retries succeeded only on the first request, state reverted, responses serialized). Delete rejected items.

## Handoff
Chained to auth flows → `web-exploitation`. API quota abuse at scale → `api-hacking`. Report with the burst timeline as evidence → `bug-bounty-reporting`.
