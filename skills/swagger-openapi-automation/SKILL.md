---
name: swagger-openapi-automation
version: 0.1.0
author: 0xzyd
license: MIT
description: OpenAPI automation: doc-driven test plans, schema fuzz
platforms: [linux, macos, burp, python]
tags: [openapi, swagger, api-testing, fuzzing, recon, burp]
related_skills: [api-hacking, graphql-deepdive, burp-automation]
---

# Swagger / OpenAPI Automation

Turn machine-readable API specs into systematic test plans: spec discovery, param matrices, auth-gap comparison, schema abuse, mass probing, and version diffing.

## When to Use

- Target exposes or leaks an OpenAPI/Swagger document (public, guessed, or referenced in JS bundles).
- You need repeatable coverage across many endpoints instead of manual per-route poking.
- Versioned APIs (`/api/v1`, `/api/v2`) where old versions may expose removed routes.
- Pair with `api-hacking` (manual deep-dive on findings) and `burp-automation` (proxy orchestration).

## Procedure

### 1. Spec discovery
- Standard paths: `/openapi.json`, `/openapi.yaml`, `/swagger.json`, `/swagger/v1/swagger.json`, `/api-docs`, `/api-docs/v1`, `/api/swagger.json`, `/api/v1/openapi.json`.
- Framework defaults: FastAPI `/docs` + `/openapi.json`; Springdoc `/v3/api-docs`; DRF `/api/schema/?format=openapi`; Rails rswag; .NET Swashbuckle `/swagger/v1/swagger.json`.
- Well-known/infra: `/.well-known/openapi.json`, Grafana `/api/swagger.json`, Kubernetes-side docs, Kong `/openapi.json`, Tyk, Konga, Apifox/Swagger-UI static assets.
- JS bundles: fetch `*.js` app chunks and grep for `openapi`, `swagger`, `api-docs`, `.json` spec URLs, `"paths"`, `"openapi": "3` strings.
- *Check:* record every spec URL + version found; note which are publicly reachable vs behind auth.

### 2. Parse -> test plan generation
- Load spec with `openapi-core` or `prance`; enumerate every path x method.
- Build a param matrix per operation: required params, auth flag (security/ 401 probe), data types, min/max, enum sets, format hints (uuid, email, datetime), nested object schemas.
- Generate variations: boundary values (0, -1, 2^63, empty, max+1), type swaps (int->string, string->int), enum -> arbitrary value, null/missing/extra keys.
- *Check:* plan is a machine-readable file (JSON/YAML), one entry per operation with auth + variation list — not ad-hoc curl notes.

### 3. Auth comparison testing
- Run the same request set three ways: anonymous, low-priv user token, admin token.
- Gap detection: any endpoint that returns data/2xx for anonymous or user where spec declares admin-only security is an authz gap (BOLA/BFLA).
- Also compare spec-declared params vs accepted-but-undocumented params (mass assignment) per role.
- *Check:* diff table endpoint x role -> status code; flag role-inconsistent rows.

### 4. Schema abuse
- `additionalProperties: true` or absent on request bodies -> inject extra privileged fields (`role`, `is_admin`, `owner_id`).
- Enum fields -> send values outside the enum; servers often validate only client-side.
- Type confusion: send string where int declared and vice versa, arrays where scalars, objects where arrays — catches weak validation layers behind a proxy.
- Recursive/nested payloads with deep arrays for DoS-adjacent parser stress (only in authorized scope).
- *Check:* each abused schema field produces a saved request + response pair, not just a hypothesis.

### 5. Mass endpoint probing
- Import spec into Burp (OpenAPI Parser BApp / built-in OpenAPI support) to populate site map, then run Burp Intruder/Scanner on the full matrix.
- Or drive `schemathesis run --checks all http://target/openapi.json` (Hypothesis-based fuzzing); enable stateful testing (`--stateful=links`) when the spec declares links.
- Use `--dry-run`/base-url overrides and `-w` wordlists for path variants; capture 5xx as automatic validation bugs.
- *Check:* schemathesis/Burp output saved; every Falsifying example reproduced manually once before trusting it.

### 6. Version diffing
- Fetch specs for all versions (`v1..vN`); script a diff of path sets and schemas (e.g. `deepdiff` on normalized paths).
- Endpoints present in v1 but absent in v2 are prime targets: old routes often skip new authz checks.
- Diff security sections too: params that lost `required`, fields that gained restricted enums, schemas that dropped properties.
- *Check:* diff report lists added/removed/changed operations with the version that owns each.

## Pitfalls

- Specs lie: documented auth is often stricter than the implementation, and undocumented routes exist. Never treat the spec as the complete surface — it is the minimum surface.
- Schemathesis Falsifying examples are frequently just strict-schema noise; triage each against business impact before reporting.
- FastAPI `/docs` and Springdoc often require auth for the spec but the JSON itself leaks via cached/CDN copies or JS bundles — check the bundle first.
- Don't brute-force admin endpoints with admin tokens when testing for BOLA; you must use the low-priv token to prove the gap.
- Rate limits: mass probing across hundreds of generated requests can flood targets; pace with delays and stay in authorized scope.
- Case sensitivity: `/api/V1/Users` vs `/api/v1/users` — enumerate case variants for endpoints found in specs but 404ing.

## Verification (MANDATORY)

1. **Fresh reproduce:** from a clean session, rerun discovery + one representative test per phase; each finding must reproduce with the exact saved request.
2. **Negative control:** send the finding request with the privileged token (or without the abused field) — it should NOT trigger; if it triggers for everyone it's not an authz gap.
3. **60s artifact check:** within 60s of claiming a finding, confirm the artifacts exist on disk: spec file, test-plan matrix, request/response log, diff report.
4. **Verdict:** mark each candidate CONFIRMED (reproduced + negative control passes) or REJECTED (noise/false positive) and delete rejected noise from the report. Never leave untriaged Falsifying examples in the deliverable.

## Handoff

- `api-hacking` — manual exploitation depth for confirmed gaps (IDOR chains, auth bypass logic).
- `graphql-deepdive` — if the target also exposes GraphQL, apply the same auth-comparison methodology there.
- `bug-bounty-reporting` — write up CONFIRMED findings with repro steps and impact.
