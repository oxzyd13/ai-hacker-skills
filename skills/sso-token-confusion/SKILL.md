---
name: sso-token-confusion
description: Cross-IdP SSO token confusion: replay, audience, SAML
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
tags: [sso, oauth, saml, oidc, jwt, token-exchange, idp, multi-tenant, authz]
related_skills: [auth-bypass, saml-oidc-deepdive, api-hacking, bug-bounty-reporting]
---

# SSO Token Confusion

When an app accepts tokens from multiple IdPs, the trust boundary is the issuer — and most apps never test it. Every validation shortcut (skip `iss`, skip `aud`, trust the `email` claim, accept unsolicited SAML) becomes an account-takeover primitive when two IdPs serve the same email or one token serves two apps. This skill targets the cross-IdP and cross-app confusion classes that generic auth-bypass checks never reach.

## When to Use

- More than one IdP on the login page or SSO settings in a tenant admin panel.
- Multi-tenant SaaS with a `tenant=`/`workspace=`/org-slug param riding along with SSO login.
- OAuth servers under the target's own domain (client_id sprawl: mobile app, marketing site, dashboard).
- SAML product with IdP-initiated SSO or a metadata upload endpoint.
- Token endpoints mentioning grant types beyond `authorization_code` (RFC 8693, JWT bearer).

## Procedure

### 1. Enumerate issuers, audiences, and email overlap
Matrix every login option: issuer URL, redirect URI, client_id, consuming apps. Register the **same email** on two IdPs (personal Google + trial Azure/Okta) — the core primitive for everything below.

*Check:* Token minted by IdP-B — does the app log into the account originally created via IdP-A? Log account_id before/after; a match with a different issuer is issuer-confusion ATO.

### 2. Audience and resource confusion
Replay a valid app-A token (correct iss, valid signature) against app B's API — same IdP, different client_id/audience. Also self-mint a JWT with swapped `aud`/`client_id` and observe.

*Check:* Does app B accept a token whose `aud` points at app A? Does the resource server check `azp`/`client_id` or only the signature? Multi-API products often validate the signature once and skip audience per-service.

### 3. IdP-initiated SAML abuse
Capture an SP-initiated flow, then replay the Response as **unsolicited** (POST directly to the ACS URL, no `RelayState`/InResponseTo). If accepted, test account linking: set the NameID to a victim email when the SP links identities on first SAML login.

*Check:* Unsolicited Response accepted = login CSRF. Account link on email match = full ATO via a SAML tenant you control. Does the ACS validate `Recipient`, `Destination`, `InResponseTo`? Each skipped check is a finding.

### 4. Token interchange (RFC 8693) abuse
POST to the token endpoint with `grant_type=token-exchange` (or `jwt-bearer`), `subject_token` from a *different* issuer or low-trust app, `requested_token_type`=access_token, `audience`=the admin API's client_id.

*Check:* Does the exchange validate `subject_iss` against an allowlist or accept any verifiable JWT? Can `audience` widening mint a dashboard token from a telemetry-app token? Capture the issued claims.

### 5. Email-verification trust mismatch
The SP trusts the IdP-asserted `email`/`email_verified` claim and links accounts. Test (a) an IdP that lets you set an email with `email_verified: true` without owning it, (b) plus-addressing/unicode confusables, (c) pre-signup squatting — register attacker's account on IdP-B with the victim's email *before* the victim signs up via IdP-A.

*Check:* Does IdP-asserted verification equal the app's own confirmation flow? Pre-signup squatting that silently binds on the victim's first login is a silent ATO.

### 6. Multi-tenant / workspace isolation
Tamper only the tenant routing param (`tenant=acme` → `tenant=acme2`) keeping your token/assertion, or mint a token in tenant A's IdP and replay it in tenant B's app sharing the same global user namespace.

*Check:* Does tenant resolution come from the token (verified) or the URL/cookie/body (spoofable)? Same-issuer, different-tenant token reaching cross-tenant data = isolation break.

## Pitfalls

- Replay JWTs with invalid signatures to distinguish "signature checked, claims not" from "nothing checked" — the errors differ.
- IdP-initiated SAML is often a supported feature; the finding is the missing `InResponseTo`/account-linking behavior, not acceptance alone.
- Enumerate `client_id` values from JS bundles and mobile app configs before touching token-exchange; grants are usually gated per client.
- Don't conflate audience vs scope confusion — `aud` picks the app, `scope` the rights within it.
- Multi-tenant apps often resolve tenant from subdomain: test `acme2.target.com` with acme's session before parameter tampering.

## Verification (MANDATORY)

1. **Fresh reproduce:** redo the winning test in a clean profile with newly minted tokens/assertions — cached sessions and SAML replay windows mask real behavior.
2. **Negative control:** identical request with a token from an unrelated email or wrong tenant must be rejected. If both succeed you found "auth not checked", not confusion — retest.
3. **60s artifact check:** within 60s of success, export the accepted token's decoded claims (`iss`, `aud`, `email`), request/response pairs, and the account_id/tenant_id proving the cross-boundary effect — tokens expire.
4. **Verdict:** CONFIRMED only if the negative control fails and artifacts show the issuer/audience/tenant mismatch accepted; otherwise REJECTED. Delete test accounts, custom SAML tenants, and minted tokens after the verdict; note remaining artifacts in the report.

## Handoff

- `saml-oidc-deepdive` — SAML/OIDC protocol mechanics: signature wrapping, XML tricks, flow instrumentation for steps 3–4.
- `auth-bypass` — same-app auth flaws (JWT alg confusion, sessions); start there with a single IdP.
- `api-hacking` — IDOR and authz testing on the APIs the confused token unlocked.
- `bug-bounty-reporting` — report issuer/audience confusion with claim-table evidence; severity hinges on demonstrated ATO or cross-tenant access.
