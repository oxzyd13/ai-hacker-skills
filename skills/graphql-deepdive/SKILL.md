---
name: graphql-deepdive
description: "GraphQL attacks: introspection abuse, batching, alias overloading, IDOR"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, api, graphql]
    related_skills: [api-hacking, web-exploitation, bug-bounty-reporting]
---

# GraphQL Deepdive

Beyond generic API testing: introspection abuse, batching/alias overloading for rate-limit & 2FA bypass, field-level authorization gaps, mutation IDOR, and depth/DoS. Use when a target exposes `/graphql`, `/api/graphql`, `/v1/graphql`, or a client bundle containing `__schema`.

## When to Use
- Any GraphQL endpoint; also Apollo/Relay clients in JS bundles, or mobile apps hitting a GraphQL gateway.

## Procedure
1. **Discover & fingerprint.** POST `{"query":"{__typename}"}` — GraphQL errors leak the server ("Cannot query field..." vs "Query root type must be provided"). Try introspection `{__schema{types{name}}}`; if disabled, fall back to field-suggestion errors and the client bundle (extract persisted queries from `apollo`/`.graphql` in the JS).
   Check: schema (or partial type list) obtained; note whether introspection is only blocked at the gateway.
2. **Map authorization per field, not per endpoint.** With two accounts, request every object field for the other user's ID (`user(id:"VICTIM"){email,phone,role,ssn}`). GraphQL commonly authorizes the query but not each resolver.
   Check: at least one field returning another user's data, or a role escalation mutation accepted.
3. **Abuse batching & aliases.** Send one operation with N aliases (`a0:login(...) a1:login(...)`) or a JSON array of operations to bypass per-request rate limits: 2FA brute force, password reset token guessing, coupon enumeration.
   Check: more than `limit` attempts accepted in a single HTTP request (quote the response containing the success).
4. **Test mutations for business-logic gaps:** mass assignment in `input` (send `role:"admin"`, `isVerified:true`, `balance:999999`), IDOR on `updateX(id:)`, and nested mutations on relationships.
   Check: a mutation accepts a field the UI never sends and the state changes.
5. **DoS surface (low priority, report only if cheap):** circular fragment / deeply nested query (`{a{a{a{...}}}}`) and field duplication; measure with a single request and stop after confirming one slow response — don't loop.
   Check: response time blowup from one query, documented.

## Pitfalls
- Introspection "disabled" often means only a query-cost filter at the proxy — error-based suggestions still reconstruct the schema.
- Aliases in one request may be executed in parallel only when the server skips cost analysis; a 400 "query too complex" is a real guard, so lower N and retry.
- `__typename` on unions can leak types not present in the public schema.
- Never brute force 2FA/coupons beyond the proof-of-bypass — one successful overrun proves it; stop.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote the raw GraphQL request and response body for every claim (schema, cross-user data, bypass).
2. Negative control: run the same aliased batch against a REST sibling endpoint or a mutation with a genuine per-request guard — it must be throttled; and query your own account's fields with your own token — must succeed, proving the tool works, not the bug.
3. Artifact check: re-request the leaked data 60s later and re-login (tokens expire); a cached gateway response is not proof.
4. Classify each finding CONFIRMED (response body quoted) or REJECTED (reason: field was public, data came from your own account, error was generic). Delete rejected items.

## Handoff
Auth/session issues found in resolvers → `web-exploitation`. REST sibling abuse → `api-hacking`. Impact write-up → `bug-bounty-reporting`.
