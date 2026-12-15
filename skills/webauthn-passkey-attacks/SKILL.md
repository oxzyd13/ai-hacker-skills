---
name: webauthn-passkey-attacks
description: WebAuthn/passkey edge cases: origin binding, attestation, RP ID
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, web]
tags: [webauthn, passkeys, fido2, authentication, rp-id, attestation, webauthn-clients]
related_skills: [auth-bypass, session-management-deepdive, bug-bounty-reporting]
---

# WebAuthn/Passkey Attacks

## When to Use
- Auditing passkey/WebAuthn/FIDO2 deployments (login, registration, step-up auth).
- Testing whether server-side validation matches client-side ceremony guarantees.
- Bounty targets that rolled out passkeys, hybrid (caBLE) flows, or attestation requirements.

## Procedure
1. **Map the WebAuthn surface.** Capture registration and assertion ceremonies (browser devtools, proxy). Extract `challenge`, `rpId`, `origin`, `allowCredentials`, `userVerification`, `attestation` params from requests, and the full `credential`/`authenticatorData` payloads returned. Decode `authenticatorData` (rpIdHash, flags, signCount) offline.
   *Check:* Does the server return/store `origin`, `rpId`, `challenge`, `signCount`? Any debug flags (`debug=true`, `skipUvCheck`)?
2. **RP ID and origin binding abuse.** Register/attack from subdomains: RP ID `example.com` from `evil.example.com` (legit subdomain takeover or attacker-registered sibling like `notexample.com` vs `example.com` — test eTLD+1 confusion, public-suffix gaps). Replay/forge assertion with `origin` set to a non-browser origin (app deep link, custom scheme, `https://attacker.tld`) — some server libs trust client-supplied `origin`/`rpId` JSON instead of recomputing the rpIdHash from authenticator data.
   *Check:* Assert with rpIdHash computed over an attacker-controlled domain; submit assertion where JSON `origin` ≠ origin hashed in authenticatorData. Server must reject both.
3. **Challenge entropy, replay and TOCTOU.** Inspect challenge generation: static/empty/low-entropy challenge, challenge reuse across ceremonies, challenge accepted before authentication completes (TOCTOU — challenge validated at session creation but assertion checked against a stale/attacker-influenced challenge), no binding of challenge to session ID.
   *Check:* Replay the same assertion twice; submit assertion with a challenge from a different session; observe `counter`/nonce state.
4. **Attestation and user-verification bypass.** Request `attestation=direct` server-side but accept `none` attestation (verify `fmt` and attestation statement validation path). Check attestation CA/chain validation: self-signed or untrusted AAGUID accepted, AAGUID allowlist not enforced. For UV: send flags byte with UV=0 on a server claiming `userVerification=required` — PIN-less auth means any malware on the unlocked device (or a software authenticator) can sign.
   *Check:* Craft assertions via a software authenticator library (python-fido2, @simplewebauthn/server helpers) flipping flag bits: UV=0, AT=0, signCount unchanged.
5. **Credential cloning & cross-device flows.** Clone a credential (software authenticator with copied key material) and keep `signCount` frozen at the original value — if the server never compares counter > stored counter, clone detection is absent. Exercise hybrid/caBLE flows: relay/mediation issues, `mediation=conditional` downgrade paths, and fallback UI that offers password reset when a passkey exists (passkey existence → password downgrade).
   *Check:* Submit assertion with signCount == stored value repeatedly; attempt password login/reset on a passkey-only account.
6. **Downgrade & enrollment logic.** Check whether passkey enrollment can be added by an attacker from a hijacked session without re-auth/UV, whether passkeys can be deleted to force password fallback, and whether email-based recovery bypasses the passkey entirely.

## Pitfalls
- Browsers enforce RP ID/origin locally; attacks live server-side — never conclude "browser blocked it, so safe". Test with a software authenticator.
- `signCount` is 0 for many platform authenticators (Apple/Google sync passkeys); a 0→0 comparison isn't a clone indicator there — check how the server distinguishes counter-supporting keys.
- Synced passkeys (multi-device credentials) are not hardware-bound; attestation signals user intent, not possession of a specific device.
- Hybrid (caBLE) QR flows involve a second origin/relay server — validate the relayed origin too, not just the browser tab origin.
- Some frameworks validate `credential.rawId` presence but not that it belongs to the authenticated user (IDOR across credentials — test another account's credential ID).
- Don't lock users out: never delete the target's real passkey or credential during testing; use your own test account.

## Verification (MANDATORY)
1. **Fresh reproduce:** In a clean environment (new browser profile/incognito, fresh test account), rerun the winning assertion/symbol script end-to-end. Capture raw output — decoded authenticatorData flags/rpIdHash/signCount, the HTTP request/response pair, and server response code proving acceptance (e.g. 200 + session cookie).
2. **Negative control:** Re-run with the tampered field reverted (correct rpIdHash, incremented signCount, UV=1, matching origin) and confirm the request is also accepted — then flip ONE field at a time to isolate which exact check is missing. A control that also fails means your harness is broken, not the server.
3. **60s artifact check:** Screenshot/log the full evidence chain within 60s: original assertion (JSON), tampered assertion, both server responses, session state showing authenticated access to a protected resource. Store decoded authenticatorData as text, not a screenshot alone.
4. Verdict: **CONFIRMED** only if the tampered assertion authenticates and the negative control isolates the missing check; otherwise **REJECTED**. Delete all generated credentials, test accounts, assertion artifacts, and screenshots after recording the verdict.

## Handoff
- Accepted-forbidden flags/origins → `auth-bypass` for chaining into account takeover.
- Post-assertion session handling (session fixation, no re-binding after login) → `session-management-deepdive`.
- Confirmed, reproducible findings with impact narrative → `bug-bounty-reporting`.
