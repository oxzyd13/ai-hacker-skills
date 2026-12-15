---
name: jwt-deepdive
description: Use when attacking JWT auth - kid, jku, cracking, claims.
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [jwt, auth, token, hashcat, jwt-tool, web]
    related_skills: [auth-bypass, password-attacks, api-hacking, bug-bounty-reporting]
---

# JWT Deep Dive

Goes beyond the surface-level JWT checks (alg none, RS256→HS256, basic kid/jku probing) covered by auth-bypass. Targets server-side verification logic: how the key is *looked up*, how the header is *trusted*, and how claims *after* the signature check are validated.

## When to Use

- A target issues or verifies JWTs and surface checks (alg=none, alg swap) failed.
- Token headers contain non-standard fields: `kid`, `jku`, `x5u`, `x5c`, `jwk`.
- Token lifetimes are long, tokens are replayable, or iat/exp handling looks sloppy.
- You need to forge a token offline and a signing secret may be weak.

## Procedure

1. **Fingerprint the verification stack.** Decode tokens with `jwt_tool <token>` (no args) to dump header/claims and read the library hint (`jwt` vs `jsonwebtoken` vs `PyJWT` from response headers, error messages, or docs). `jsonwebtoken < 9.0.0` accepts `alg=none` and mis-verifies key types; PyJWT < 2.0 has the RS256→HS256 confusion by default. Confirm a library bug before assuming custom logic.
   *Check: jwt_tool reports the algorithm and a library guess; a deliberately mangled signature returns 401 with a library-specific error string you can grep the CVE DB against.*

2. **Attack the key-lookup path (`kid`).** The `kid` header is usually concatenated into a lookup: SQL, file path, or shell command. Test each class:
   - SQLi: `kid: "x' UNION SELECT 'secret' --"` — if the server fetches the key from DB, you set the key, then sign HS256 with `secret` as the secret (make the key equal your chosen secret; set `alg` to HS256 and `kty: oct` if a JWK dict is returned).
   - Path traversal: `kid: "../../../../dev/null"` with empty-string signing key (key = ``) — dev/null is empty, so sign with a zero-length key. Also try `../../proc/sys/kernel/random/boot_id` style reads only if the server echoes verification errors containing the key material.
   - Command substitution: `kid: "key;$(id)"`, backticks, `$(cat /path)` — watch for changed error/timing signatures.
   - Enumeration: vary `kid` values (`0`, `1`, `key1`, `prod-key`, filename guesses) and diff responses — a distinct "unknown kid" error confirms lookup-before-verify and gives you the key store's shape.
   *Check: forged token with injected kid is accepted (200 / admin response) or the error output reveals key-store structure; capture raw request/response pairs.*

3. **Substitute header-based key sources (`jku` / `x5u` / `x5c` / `jwk`).** If the header carries a key URL, host your own JWKS and self-sign:
   - `jku`/`x5u`: point to your JWKS; generate a matching RSA keypair (`openssl genrsa 2048`), serve `{"keys":[{"kty":"RSA","kid":"attacker","n":...,"e":"AQAB"}]}`, sign with jwt_tool.
   - **Caching nuance:** some servers cache the JWKS per-`kid` from the *first* fetch. If your token is rejected after the first request, resend with the original token's `kid` first to prime the cache entry you control, or vary `kid` per attempt. Others pin the JWKS URL to a hostname — test open redirects on the JWKS host and subdomain takeover.
   - `x5c`: embed a full self-signed cert chain in the header; some libs trust the header cert without chain validation.
   - `jwk`: inline JWK in header — same self-sign as jku but no hosting needed; some libs merge it into the keyring directly.
   *Check: server fetches your JWKS (log it) and accepts the self-signed token; note whether acceptance needed cache priming.*

4. **Crack the HS256 secret offline.** Grab a valid token and:
   - `hashcat -a 0 -m 16500 <token> rockyou.txt` — mode 16500 verifies header+payload; hits print the full token with the secret.
   - `python c-jwt-cracker.py <token>` for short alphanumeric secrets when rockyou misses.
   - **Statistical priors first:** inspect claims and app naming. Secrets like `jwt_secret_<appname>`, the site name, `supersecret`, 32-char hex from a truncated UUID, or a timestamp string are common. Prepend a custom wordlist: app name, domain, API path, admin emails, `process.env` var names. Estimate entropy: if the secret is < 12 chars or dictionary-derived, cracking beats header attacks.
   *Check: hashcat output shows a cracked secret; re-verify by signing a modified token (change `sub`/`role`) with jwt_tool -T and confirming server acceptance.*

5. **Probe claim-validation gaps beyond role.** Forge with jwt_tool -T (tamper mode: pick `s` to sign with a known/cracked key, or `i` for injected-kid flows) and test each claim:
   - `jti` replay: capture two in-flight requests replaying the same token; servers that track jti per-session but not globally, or only on password change, still replay.
   - `iat`/`exp` skew: tokens issued by a server with clock drift accept `iat` in the future; send `iat` far past `exp`-adjacent windows and see whether the skew tolerance (leeway) is applied to `exp` too. Some libs apply leeway only to `iat`.
   - `aud` multi-value: send `aud: ["expected", "other-audience"]` — libraries that check `aud in token.aud` (membership) instead of strict equality accept a token minted for a *different* audience, enabling cross-service reuse.
   - Legacy/rotated keys: keep tokens signed with retired keys (capture during key rotation by re-requesting tokens rapidly during a deploy window); servers that accept `kid` matching any key ever published (stale JWKS cache) verify with the old key.
   - Missing-claim acceptance: delete `exp`, `iat`, `iss`, `aud` one at a time — libs that only validate claims *present* in the token mint token-less passports.
   *Check: each accepted forged token yields a concrete privilege or access change in raw HTTP output; rejected ones recorded as controls.*

6. **craftingPoC workflow with jwt_tool.** Use `jwt_tool <token> -T` interactively: `m` to modify claims, `k` to pick key/sign mode, `s` to sign; output is a ready forged token. For repeatable automation, script the pipeline: `jwt_tool -S hs256 -p "<cracked-secret>" -I` (input claims JSON) for bulk forged tokens, or `python3 -c "import jwt; jwt.encode({...}, key, algorithm='HS256')"` for claim matrices. Record every forged token against the endpoint it succeeded on.

## Pitfalls

- HS256 cracked-key forgery fails silently if the server normalizes the secret (UTF-8 BOM, hex-decode). Test both raw and decoded forms.
- `kid` path traversal with `/dev/null` only works when the app opens the file and uses contents verbatim; key-cache servers may store the empty string and then treat it as "no key" — distinguish by error message.
- `jku` attacks break if the server validates the JWKS URL against a whitelist; subdomain takeover on the whitelist host is the pivot, not header editing.
- hashcat -m 16500 on very long tokens can exceed command-line limits on some platforms; strip whitespace and use a file (`hashcat -a 0 -m 16500 token.txt rockyou.txt`).
- `aud` multi-value tests fail if the verifier uses strict equality on a single string; distinguish membership vs equality by which forged audience is accepted.
- Clock-skew claims (`iat` in the future) are often accepted by dev-mode libraries only; production usually hardens `exp`.

## Verification (MANDATORY)

1. **Fresh reproduce:** re-run the winning attack chain from a clean shell/session within 60 seconds — replay the exact forged token raw HTTP request and capture full request + response verbatim.
2. **Negative control:** replay the *unmodified original* token (must succeed normally) and a forged token with a wrong signature (must be rejected with 401). If the wrong-signature token is also accepted, the flaw is deeper than the signing key — document that instead.
3. **Artifact check:** confirm the forged token's base64url header/payload decode to exactly the claims you set (no accidental claim drop), the `kid`/`jku` value used is the one in the raw request, and any JWKS server log shows the fetch. Confirm capture files exist non-empty.
4. **Verdict:** mark the finding CONFIRMED only if fresh reproduce + negative control + artifact check all pass; otherwise REJECTED and delete the rejected capture files before handoff.

## Handoff

- **auth-bypass** — surface JWT checks (alg none, alg confusion, basic kid/jku) and session-level bypass context.
- **password-attacks** — hashcat rule files and wordlist strategy when rockyou misses the secret.
- **api-hacking** — endpoint-level exploitation once the token is forged; IDOR via tampered `sub`.
- **bug-bounty-reporting** — write up the forged-token evidence with raw request/response pairs.
