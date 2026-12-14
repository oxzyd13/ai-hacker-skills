---
name: auth-bypass
description: "Auth bypass: OAuth, SAML, reset poisoning, JWT confusion, session logic"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, security, auth, oauth, jwt]
    related_skills: [api-hacking, web-exploitation, osint-deepdive, bug-bounty-reporting]
---

# Auth Bypass

Adaptive authentication/authorization flaw playbook: OAuth/OIDC misconfig, SAML issues, password-reset and magic-link logic, JWT algorithm confusion, session fixations, and IDOR-adjacent role checks. Pick the flow recon actually found, chain to impact (account takeover of a specific user).

## When to Use
- The app has login/signup/OAuth/magic-link/password-reset flows, SSO (SAML/LDAP), JWT or opaque session tokens, role-based UI hiding, or API endpoints that trust a client-supplied identity field.

## Procedure

1. **Map the auth surface.** From verified notes: every auth endpoint (login, register, reset, verify, refresh, logout), each OAuth provider + redirect_uri value, token format (JWT with visible header, opaque), cookie flags (HttpOnly/Secure/SameSite), and which pages/APIs hide behind "login required" client checks only.
   *Check:* flow diagram table — each endpoint → its token/cookie → what it authorizes.

2. **Password reset & magic-link logic.** Host-header poisoning to inject attacker domain into reset links (`Host: attacker.com` / `X-Forwarded-Host`, the link lands in the email), reset-token reuse/no-expiry/guessability (entropy check, sequential IDs), response-disclosure of the token (`{"reset_token":"..."}` in API response), user enumeration via response diff (email exists vs not), mass reset of one user from another's flow (email param tampering in the request body — a classic ATO), and post-reset session handling (all sessions invalidated?).
   *Check:* a fresh reset email shows the poisoned link OR the token reset works for user A while the request came from user B's session — quote the email/request pair.

3. **OAuth/OIDC misconfig.** Test `redirect_uri` variations (subdomain, path traversal, open-redirect on a subdomain for code theft), `state` missing/fixed (CSRF login), code reuse, PKCE downgraded (`code_challenge_method=plain` or absent), implicit flow returning tokens in fragment, and id_token validation (`aud`/`iss` not checked, `alg` accepted from header). Pre-account-takeover: victim signs up with email X via password, attacker verifies email X through their own OAuth signup — check whether the app merges accounts without confirmation.
   *Check:* a code/token reaches an attacker-controlled URL, or a takeover scenario completes on a TEST account pair the tester owns — quote both accounts' states.

4. **JWT & token confusion.** `alg:none` acceptance, RS256→HS256 confusion (sign with the public key as HMAC secret), `kid` injection (SQLi/path traversal in the key lookup), `jku`/`x5u` header pointing to attacker-hosted JWKS, missing `exp`/`nbf` validation, weak HMAC secret (crack with `skills/password-attacks` wordlists), and claim tampering (`role:admin`, `user_id` swap) when the backend reads claims without re-verification.
   *Check:* tampered token accepted by a privileged endpoint — quote the raw request/response, not just jwt.io highlight.

5. **Session & MFA logic.** Session fixation (set cookie before login, survives auth), logout not invalidating server-side (replay old cookie after logout), MFA bypass via response tampering (`{"mfa_required":false}` rewrite, backup-code brute force without lockout, skip-parameter, remember-device pre-setting), change-email flows that drop re-auth requirement, and `SameSite=None` cookies combined with a cross-site action for CSRF-on-privileged-endpoints.
   *Check:* the bypass completes a privileged action from an unauthenticated/low-priv session — evidence is the action's server-side effect (new email visible, data changed).

6. **Privilege boundaries in APIs.** Client-side-only UI hiding (call the endpoint directly), mass-assignment `role:admin` in register/update bodies, tenant ID in body/URL tampering (IDOR chain per `skills/api-hacking`), JWT from one tenant replayed on another tenant's endpoint, and auth headers accepted over plain HTTP or on stale subdomains (dev/staging found in `skills/osint-deepdive`).
   *Check:* one reproducible ATO or privilege-escalation chain documented end-to-end with both accounts.

## Pitfalls
- "Response says mfa_required:false" is client-side theater — the finding is only real if a SERVER-side privileged call succeeds after the tamper.
- OAuth code interception needs the victim's flow actually redirecting to your redirect_uri; a self-registered client on a different provider instance doesn't transfer — test on the exact client_id in use.
- Reset-link host poisoning shows in the email only if the app builds absolute URLs from headers — plain-text vs HTML email renders differ, check both parts.
- JWT confusion fails silently on servers that cache keys — re-run after token expiry/refresh; a one-time success that never repeats may be cache state, not a flaw.
- Account takeover of YOUR OWN two test accounts proves the logic; never claim it generalizes to arbitrary users without the same flow working for a second pair.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session (new incognito browser, new tokens): the full flow replays and the privileged action lands — tool-UI summaries don't count.
2. Negative control: the same flow with a legit/untampered token must be denied or must NOT yield the privileged action — proves the check detects the flaw, not the feature.
3. Artifact check: re-run after 60s and re-login — cached responses, pre-issued codes, and lingering sessions fake success; the takeover state is verified by re-reading the target account with an independent request.
4. Classify every finding CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected items from the report draft.

## Handoff
- Cracked JWT secret / reset tokens are guessable → `skills/password-attacks`.
- Account takeover → enumerate the victim's APIs with `skills/api-hacking` for impact depth.
- Session/SSO server internals reachable → `skills/infra-pentest`.
- Report → `skills/bug-bounty-reporting`.
