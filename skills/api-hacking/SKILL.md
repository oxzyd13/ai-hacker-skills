---
name: api-hacking
description: "REST/GraphQL/gRPC API testing: auth flows, injection, logic abuse."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [api-security, rest, graphql, jwt]
    related_skills: [web-exploitation, recon-passive]
---

# API Hacking Skill

## When to Use
- Testing API endpoints beyond the browser UI (mobile backends, /api/*, GraphQL, websockets).

## Recon
1. Map endpoints from every source first: web JS bundles, mobile APK (see `mobile-reversing`), Swagger/OpenAPI files (`/swagger.json`, `/openapi.yaml`, `/api-docs`, `/graphql` introspection), historical archives.
2. GraphQL: run introspection query first. If disabled, try method suggestions (a typo'd field returns "Did you mean...") and field-level brute force of common names.
3. Document every endpoint with method, params, auth requirement in `api_notes.md` before testing. *Done = endpoint table.*

## Playbooks
- **Auth/token**: decode every JWT (header/payload base64url). Test `alg:none`, `alg:HS256` with public key as secret, missing signature verification, `kid` path injection, expired/unsigned tokens, token confusion between services. *Check = forged token accepted, response quoted.*
- **IDOR/API**: replay each endpoint across two accounts; also test on unversioned vs versioned paths (`/api/v1` vs `/api/v2` — old versions often skip checks), and on non-HTTP verb variants (`GET` where app uses `POST`).
- **Mass assignment**: add privileged fields to update/create bodies (`"role":"admin"`, `"isVerified":true`, `"price":0`) and see if the API adopts them. *Check = subsequent read shows the injected value.*
- **Injection via structured bodies**: SQLi/NoSQL/SSRF payloads inside JSON/XML parameters (WAFs often miss JSON bodies). NoSQL: `{"$ne": null}` in login fields; regex injection in search endpoints.
- **Rate limiting / logic**: check for limit headers, then test whether limits are per-IP/per-token/per-endpoint; abuse flows (sequential steps) — skip steps, replay steps out of order, duplicate steps.
- **WebSocket**: connect with your own client, replay/skip protocol messages, test whether server re-validates on every frame or only on connect.

## Verification (MANDATORY)
1. Reproduce every finding via raw curl/HTTP request quoted in notes — no Postman/Burp screenshot-only evidence.
2. Negative control: same request with valid ownership/correct input must behave safely; if not distinguishable, false positive.
3. Rate-limit findings need 3+ controlled replays showing the accepted-above-limit response, timestamped.
4. Tag each `CONFIRMED` (raw req/resp quoted) or `REJECTED` (reason). Rejected items leave the report.

## Pitfalls
- `Cannot GET /path` in a Node 404 = router live at that prefix; vary methods and params.
- API gateways often 403 server-side fetchers on `/api/*` paths — use a real logged-in browser session to capture legitimate XHR shapes first.
- Chunked/gzip bodies: always `curl -s --compressed`, else you grep gzip bytes.

## Handoff
- Mobile API surfaced from an APK → `mobile-reversing` first for endpoint discovery.
- JWT/token abuse findings → `web-exploitation` for the frontend equivalents.
- Confirmed vulns → `bug-bounty-reporting`.
- Complex multi-step testing → `burp-automation`.

## Scripts
- `scripts/jwt_analyzer.py` — stdlib-only JWT triage: `python3 scripts/jwt_analyzer.py <token>`.
  - Decodes base64url header/payload, prints alg and claims.
  - Risk detection: alg=none / stripped signature, HS (symmetric) vs RS/ES/PS (key-confusion downgrade), missing exp/aud/iss/jti, privileged sub values, attacker-controlled `jku`/`jwk`/`x5u` header keys, weak/path-like/SQLi-suspicious `kid`.
  - For HS256 tokens, signs with a builtin weak-secret wordlist via hmac and reports a crack verdict (e.g. `WEAK SECRET FOUND: 'secret'`).
  - Exit verdict line: `RISKY` when CRITICAL/HIGH findings exist, else `looks OK (review manually)`. Exit code 2 on bad usage, 1 on decode error.
