---
name: idor-methodology
version: 0.1.0
author: 0xzyd
license: MIT
description: IDOR methodology: enumeration, GUID prediction, bulk test
platforms: [linux, macos, windows]
tags: [idor, api, authorization, enumeration, web]
related_skills: [api-hacking, auth-bypass, websocket-realtime]
---

# IDOR Methodology

## When to Use
- Endpoint accepts an identifier (path, body, header, cookie, GraphQL node ID) and returns/updates/deletes a resource — test whether authorization is enforced per-object, not just per-route.
- Testing with a second low-privilege account to detect cross-user or cross-tenant object access.
- API responses contain references to other users' objects; need systematic enumeration instead of one-off manual swaps.

## Procedure

1. **Inventory every identifier.** Capture the whole app: path params (`/api/orders/123`), body/query fields (`user_id`, `invoiceId`, `account`), headers/cookies (`X-UserId`, session fields), file IDs in download URLs, WebSocket message payloads, and GraphQL `id` / Relay global IDs (`base64("User:4521")` — decode, tamper, re-encode). Use a proxy history dump (Burp/ mitmproxy) and grep for `[a-zA-Z_]*(id|Id|ID|uuid|guid|key)[a-zA-Z_]*\s*[:=]`. Build a table: field -> endpoint -> object type -> appears in request? response? *Check:* list covers endpoints reachable without auth tokens, not just authenticated UI paths.

2. **Classify ID space and pick a strategy.**
   - Sequential/numeric: scan `n-1`, `n+1`, wide ranges with rate limiting (1-5 req/s, respect 429s); compare response codes and body shape, not just status.
   - UUID v4: don't brute-force — check predictability: timestamps embedded (Snowflake IDs — decode epoch), sequential UUID v1 (MAC address + timestamp recoverable — tools like `uuid1` decoders), base62/base64 hashid decode (test `hashids` with common salts or the app's leaked salt), base64-encoded JSON (`{"user_id": 1}`).
   - *Check:* for every non-sequential ID, you attempted decode before concluding "unguessable".

3. **Set up two-account diffing.** Register attacker account (lowest privilege) + victim account or use leaked reference IDs. Automate: replay each captured request as attacker with victim's ID substituted; diff response against the victim-owned original (status code, key fields, byte length). Use Autorize/AutorWize-style proxy plugins to do this inline across every request, or script it: save baseline responses, replay, compare with `difflib`. *Check:* automation ran across the full proxy history, not the 3 endpoints you remembered.

4. **Test role and tenant chaining.** Swap role fields (`role: "admin"`, `isAdmin`, `org_id`) in body and JWT claims; try accessing admin endpoints with admin object IDs; cross-tenant: attacker org A requesting object of org B (`tenant_id` in header, subdomain, or token claim). Also test authorization via method confusion: GET forbidden but `POST` with `_method=DELETE` or `PATCH` on same resource. *Check:* for each confirmed IDOR read, test whether write/delete also works.

5. **Hunt non-HTTP and reference leaks.** WebSocket: send stale/foreign session IDs in subscribe messages; GraphQL: query sibling objects via `node(id:)`, introspect for fields returning other users' lists. Grep every API response for object IDs belonging to other users (reference-pattern leak) — often the response to a permitted request discloses identifiers that then work in unpermitted endpoints. *Check:* harvested IDs are retried against every endpoint accepting that object type.

## Pitfalls
- Confirming on your own second account only: cross-account works but cross-tenant may differ — test both axes.
- Replacing only the path param; ID also duplicated in body/JWT claim overrides path in some frameworks.
- Rate-limiting blast: a wide sequential scan can WAF-ban you mid-test and corrupt results — throttle and rotate if authorized.
- Treating 403 as a negative: some APIs return 403 but still mutate state (or leak via timing/error text). Verify with a fresh read.
- Cached/CDN responses masking real behavior — send cache-busting params.
- GUID endpoints: giving up after one decode attempt; try base64 of JSON, UUID v1, Snowflake decode before calling it secure.

## Verification (MANDATORY)
1. **Fresh reproduce:** repeat the winning request in a clean session (new proxy tab, fresh token) — no reliance on replay tooling state.
2. **Negative control:** same request with a nonexistent ID and with attacker's own ID — must differ clearly from the victim-ID result (404/own-data) to prove authorization, not authn, caused access.
3. **60s artifact check:** within 60 seconds, export the exact raw request + response pair to a timestamped file (`idor_<endpoint>_<id>.har` or `.txt`) proving the object you accessed: contents must show victim-specific data, not generic success.
4. **Verdict:** mark `CONFIRMED` only if fresh reproduce + negative control + artifact all hold; otherwise `REJECTED`. Delete the workspace files and any test objects created in the target after capture.

## Handoff
- Escalate to **api-hacking** for API-wide authz testing (mass assignment, BOLA vs BOPLA scoping).
- If access requires role manipulation beyond ID swap, hand to **auth-bypass**.
- Cross-user object access found in live-scope programs: write up with **bug-bounty-reporting** — report must state exactly which records were readable (fields + count), not "access possible".
- Realtime vectors found: continue with **websocket-realtime**.
