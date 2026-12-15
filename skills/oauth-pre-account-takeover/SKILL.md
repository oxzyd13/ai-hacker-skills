---
name: oauth-pre-account-takeover
description: Pre-ATO OAuth email-merge, signup/verify ordering races, login CSRF
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [web, oauth2, oidc]
tags: [oauth, account-takeover, pre-ato, email-merge, login-csrf, state-parameter, idp-merge, verification-race]
related_skills: [auth-bypass, saml-oidc-deepdive, api-hacking, bug-bounty-reporting]
---

# OAuth Pre-Account Takeover

Takeover via the merge/signup ordering window: attacker occupies the identity slot before the legitimate owner completes verification. This is the pre-ATO class — no victim interaction required, the flaw is server-side ordering and trust logic.

## When to Use

- Target offers OAuth signup (Google/Microsoft/GitHub/Apple) alongside email+password.
- Signup allows an email that is not yet verified, or "verify your email" is a later step.
- Account linking/merge exists (OAuth account added to an email-based account).
- New account flows where `state` may be missing and login CSRF could chain into a merge.
- You own the target emails for your two test accounts (similar controlled addresses, never a real third party's email).

## Procedure

1. Map the identity matrix. For the app, enumerate: signup methods, whether email verification is required before first login, whether OAuth signup with an unverified IdP email is accepted, whether linking exists and whether it re-verifies email. Note the account key (email vs. immutable user id).
   *Check:* table with rows = flows (password signup, OAuth signup, verify, link) and columns = email-verified-at-time? accepted? — every row where accepted=true with verified=false is a candidate.

2. Pre-occupy the identity slot (controlled accounts). Create account A with attacker-side email `victim-sim@yourdomain` (an email YOU control that resembles the target's verification scheme) via OAuth with an IdP account whose email is unverified, or via password signup with the unverified address if allowed. Do NOT complete verification yet. Confirm the account is live and identifies as that email.
   *Check:* app shows a logged-in session bound to the unverified email; record session cookies/user-id/timestamps as pre-ATO baseline evidence.

3. Complete verification as the "legitimate" side. From a second browser profile, verify that same email (you control it — you receive the token). Then log in. Test which identity wins: does the verify step merge into the attacker-held account, create a second account, or rebind ownership?
   *Check:* after verification, log in — if you land in the pre-existing attacker session's account (same user id), the slot was pre-occupied and the merge is attacker-controlled.

4. Race and ordering variants. Repeat step 3 with tight timing: trigger password signup and OAuth signup for the same email near-simultaneously (parallel requests); test verify-token reuse across accounts (request token for email X, attempt use on account Y); test cross-IdP merge (link Google first, then Microsoft, same email, check which connection claims the primary identity); test OAuth-then-password (OAuth signup, then password reset/claim on same email).
   *Check:* for each variant record request order, response pairs (user ids), and whether either path grants a session bound to the merged identity.

5. Login CSRF → merge chain. If the OAuth authorize/callback lacks `state` (or `state` is not bound to the session), build a callback URL that logs the visitor into YOUR attacker account, then send the victim-sim flow to a session that has a pending unverified email — the callback merges or overwrites the identity. Document the exact `state` handling (absent / present but unvalidated / present but replayable).
   *Check:* replayed callback without state in a fresh session yields an authenticated session for the attacker identity; capture request/response pair.

6. Full PoC documentation. For the confirmed merge event: archive the callback request+response, the account screens before/after (emails, user ids, linked IdPs), and a timeline (signup ts → verify ts → merge ts). State precisely which server decision made attacker control possible.
   *Check:* PoC pack reproduces end-to-end from a clean state using only your two controlled accounts.

## Pitfalls

- Using an email resembling a real person's or the target's staff domain — only your own controlled domain/addresses.
- Treating "verify email exists" (proof-of-possession at signup) as the same as "verify before merge" — the flaw is the latter.
- Some apps only merge on password login, not OAuth login; test both login paths post-verify.
- State validation may exist on the login flow but not on the signup flow (or vice versa) — test per-flow.
- IdP-verified vs IdP-unverified email matters: Google may pass `email_verified=false` for workspace aliases; the app must check it, not just read the claim.
- Rate limits / anti-abuse on signup can stall the race; vary timing instead of hammering.

## Verification (MANDATORY)

1. Fresh reproduce: reset both test accounts to clean state, re-run the winning flow start-to-finish, confirm attacker-controlled account ends up owning the merged identity.
2. Negative control: run the same flow with the email fully verified BEFORE signup — should behave correctly (no pre-ATO). If the "safe" ordering also yields attacker control, re-check your analysis; the bug is broader, not narrower.
3. 60-second artifact check: within 60s of the merge, screenshot/export the merged account page showing your controlled emails, user id, linked IdPs, and the session still valid — timestamps visible.
4. Verdict: CONFIRMED (evidence above + exact endpoint + server decision) or REJECTED (safe ordering observed — delete artifacts, do not report).

## Handoff

- auth-bypass — broader authn/authz flaws; OAuth section there is general, this skill owns the pre-ATO ordering class.
- saml-oidc-deepdive — IdP-side trust, assertion handling, OIDC claim validation.
- api-hacking — merge/link endpoints often expose IDOR-able identifiers (`/link?user_id=`).
- bug-bounty-reporting — pre-ATO reports need the ordering timeline front-and-center; no victim, so demonstrate impact via controlled accounts only.
