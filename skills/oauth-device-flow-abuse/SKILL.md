---
name: oauth-device-flow-abuse
description: OAuth device flow abuse - code phishing, polling race, consent confusion
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [oauth, device-flow, device-code, rfc8628, token-polling, consent-phishing, client-id, mfa-fatigue, azuread, google-oauth]
    related_skills: [auth-bypass, saml-oidc-deepdive, api-hacking, bug-bounty-reporting]
---

# OAuth Device Flow Abuse

Attacking RFC 8628 device authorization grants: exploit the human-in-the-loop step (code entry), the polling channel, and consent-screen trust signals. All testing against attacker-owned test accounts only.

## When to Use

- Target apps/CLI tools expose the device flow (`/device/code` endpoints, "enter code at URL" prompts) or the IdP (Microsoft Entra, Google) enables device grants for arbitrary client_ids.
- A program requires proof that device-code phishing, polling races, cross-device takeover, or consent-screen confusion is exploitable.
- Auditing whether consent screens leak client identity/origin or allow silent re-approval of hijacked sessions.

## Procedure

1. **Capture the real flow with a CLI client.** Register/obtain a public client_id, run `curl -X POST https://login.microsoftonline.com/<tenant>/oauth2/v2.0/devicecode -d "client_id=<ID>&scope=user.read"` (or Google's `https://oauth2.googleapis.com/device/code`). Record verification_uri, user_code, device_code, interval, expires_in. On TEST accounts only, complete the entry at verification_uri with a logged-in attacker account and poll `POST /oauth2/v2.0/token` with grant_type=urn:ietf:params:oauth:grant-type:device_code. *Check:* full transcript of code issuance, user entry, and successful token poll saved with timestamps.
2. **Build the polling race harness.** Loop the token endpoint at the advertised interval with curl; log every response (pending / authorization_pending, slow_down, expired_token, 200 + tokens). Test whether the server enforces `slow_down` backoff and whether issuing the device_code to a second poller (victim scenario simulated with a second TEST account) yields tokens to whichever polls after approval. *Check:* a raw response log showing exact poll timing, at least one 200 token body redacted to access token prefix.
3. **Test code-entry and cross-device abuse.** Verify user_code space entropy and whether device_code/user_code pairs are predictable (sequence, short charset); attempt submitting an attacker-issued code on a device where a *different* TEST user is signed in (cross-device takeover pattern) and document what identity the approval binds to. Only against accounts you own. *Check:* measured code entropy + a recorded case of the approval binding to the signed-in user, not the requester.
4. **Audit the consent screen for confusion.** For your registered client, observe whether the consent page shows redirect origin, publisher verification, requested scopes plainly, or only a friendly app name; check whether benign-looking client_id reuse (display-name impersonation of a known app) is blocked. *Check:* screenshot + notes listing what trust signals the consent screen did/did not display.
5. **Test approved-session persistence.** After approval, poll repeatedly until expires_in; determine if tokens keep issuing after the user "cancels" or if re-poll with the same device_code succeeds post-revocation. *Check:* explicit pass/fail note on post-revocation token issuance with raw status codes.

## Pitfalls

- Polling faster than `interval` triggers `slow_down` and can lock your client_id out for the window — back off exactly as specified.
- Microsoft requires the correct tenant in the devicecode endpoint; `common` vs a specific tenant changes which user codes are accepted.
- Google's device flow is restricted to specific client types; a "no device flow" result may be policy, not a finding.
- Refreshing or re-issuing codes mid-test invalidates the prior device_code silently — log code↔device_code pairs to avoid correlating the wrong transcript.
- Testing with accounts you do not own is out of scope — every code-entry step must use attacker-owned TEST account pairs.

## Verification (MANDATORY)

1. **Fresh reproduce:** re-run the full chain (code issuance → curl polling loop → token) in a new session on fresh TEST accounts; every quoted transcript must come from this run.
2. **Negative control:** repeat one step with the flow's precondition removed (wrong client_id, or poll before user entry until expiry) and confirm only the expected error (`invalid_client` / `expired_token`), proving positive results are not tool noise.
3. **Artifact check:** 60 seconds after the run, re-open the transcript/log files and confirm responses, hashes of token prefixes, and screenshots still exist and match; drop anything that fails re-check.
4. **Classify:** mark each abuse scenario CONFIRMED only with reproduce + negative control + stable artifacts; REJECTED otherwise — delete REJECTED scenarios from the notes before handoff.

## Handoff

- **auth-bypass** — chain issued tokens into session/authz testing of the target app.
- **saml-oidc-deepdive** — deeper IdP-level OIDC/SAML protocol abuse and trust analysis.
- **api-hacking** — API-side abuse of the endpoints and scopes the tokens unlock.
- **bug-bounty-reporting** — write up CONFIRMED device-flow findings with full reproduction chains.
