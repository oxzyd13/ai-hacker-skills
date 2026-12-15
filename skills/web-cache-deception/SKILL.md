---
name: web-cache-deception
description: Cache deception: path confusion, sensitive data caching
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, burp]
metadata:
  hermes:
    tags: [web-exploitation, cache, cdn, bugbounty]
    related_skills: [cache-poisoning, host-header-attacks, bug-bounty-reporting]
---

# Web Cache Deception (WCD)

Trick a cache into storing a *victim's sensitive response* under a URL the attacker can fetch. Unlike cache **poisoning** (attacker writes content victims read), deception makes the **victim's request** populate the cache: attacker touches no session — the victim's browser does the work. You only need a URL suffix that makes the cache treat an authenticated dynamic page as a cacheable static asset.

## When to Use

- Target behind a CDN/proxy: Cloudflare, Akamai, Fastly, CloudFront, Varnish, Nginx, or app-level caching middleware.
- Detection: `X-Cache: hit/miss`, `CF-Cache-Status`, `Age`, `X-Cacheable`, timing drop on second request.
- Cache keying is extension/suffix-based (default "cache `.css`/`.js`/`.png`" rules on CDN distributions).
- Authenticated pages leak PII/tokens in HTML/JSON (`/account`, `/settings`, `/api/user/me`, inline JWT).

## Deception vs Poisoning

- **Poisoning:** attacker's request *writes* malicious content; victims *read* it. Needs unkeyed inputs reflected.
- **Deception:** victim's request *writes* their own sensitive data; attacker *reads* it. Needs only a cache key/path quirk — no injection.
- Deception impact = PII/token theft per victim, and requires a real lure (victim interaction). Demonstrate with a live victim flow.

## Procedure

1. **Classify response cacheability.**
   For each sensitive endpoint check headers:
   - `Cache-Control: private, no-store` → deception usually dead unless the cache overrides.
   - `public, max-age=N`, or nothing + CDN default rules → cacheable.
   - `Set-Cookie`: many caches skip cookie-bearing responses (Cloudflare default), others ignore it — test per endpoint.
   Use Param Miner's cache buster (unique query param) on every probe so you never poison the target.
   *Check:* Table of sensitive endpoints × cacheability classification.

2. **Map the cache key.**
   Request variants with fresh cache busters and diff `X-Cache`/`Age`/timing:
   - `/profile/.css` then `/profile?cb=B` — if that's a HIT, the key ignores query strings and keys on path prefix → strongest variant.
   - Compare proxy keying vs origin routing: Nginx `proxy_cache_key` (often `$scheme$host$request_uri`) vs app frameworks that strip suffixes before routing.
   *Check:* ≥1 variant returns the real authenticated page (body equality with `/profile`) AND caches (HIT on re-request with a different buster).

3. **Enumerate path confusion variants.**
   - **Suffix:** `/profile/.css`, `/profile.css`, `/profile/index.css`.
   - **Encoded slash:** `/profile%2f.css`, `/profile/%2f.css` — asymmetric decoding (proxy decodes for keying, origin sees `/profile`) is the classic quirk; try double-encode `%252f` with two layers.
   - **Semicolon params:** `/profile;a=.css` — Tomcat/Spring treat `;` as path params; caches may not.
   - **Trailing dot / case:** `/profile./.css`, `/Profile/.css` — origin trims/folds before routing, cache keys on the literal URL.
   Automate with `webcachebruteforcer` or Burp Intruder over suffix/encoding combos, filtering on 200 + body-match with the authenticated page.
   *Check:* ≥10 variants tested; you know which hit the real endpoint vs 404.

4. **Build the lure.**
   - **HTML lure:** hidden tag pointing at the deception URL: `<img src="https://target.com/account/.css">` or `<link rel=stylesheet>`/`<script src>`.
   - **SameSite constraint:** modern `Lax` cookies are NOT sent on cross-site subresources. If the session cookie is Lax, use a **top-level GET**: redirect from your page, or a visible clickbait link to `https://target.com/account/.css`.
   - **Referer lure:** only when a target page itself loads a URL you can influence (open redirect chain into `/account/.css`) — weaker, situational.
   *Check:* Lure produces a cookie-carrying GET given the target's observed SameSite posture.

5. **Execute the chain.**
   1) Attacker requests deception URL → MISS + non-sensitive body (401/302/generic) — **fresh-cache baseline**.
   2) Victim (second account/browser profile) loads the lure → caches their authenticated response.
   3) Attacker re-requests same URL (same cache buster) → HIT containing victim data.
   *Check:* Step 3 body ≠ step 1 body and contains a victim-unique marker (plant one, e.g. a nickname in the victim's profile).

## Pitfalls

- **Self-deception:** your probe caches YOUR data; the later "victim hit" is your own entry. Cache-bust all attacker probes and verify the victim marker string.
- **Cached 403:** apps may reject the suffix before caching — a cached 403 is worthless. Confirm body equality with the real page.
- **`Vary: Cookie`/`User-Agent`:** per-user cache entries — deception dead at that layer.
- **Short TTL:** `< 60s` makes the cross-user read a race; prefer `max-age ≥ 300` or report the window honestly.
- **Origin mismatch:** if the origin 404s the suffix (doesn't normalize away) the trick dies; the good case is origin returning `/account` HTML while the cache keys on the full URL.

## Verification (MANDATORY)

Cache bugs are transient — one request proves nothing. Run all three:

1. **Fresh reproduce:** new cache buster → MISS with non-sensitive body; victim triggers; attacker re-request → HIT with victim marker. Capture full request/response pairs for all three phases with timestamps.
2. **Negative control:** repeat the chain against `/account` (no suffix) — attacker must NOT read victim data there; if they can, it's a different keying bug, not deception.
3. **60s artifact check:** 60s after victim trigger, re-request. Still HIT → note artifact lifetime; expired → note TTL from `Age` deltas. Then bust with new cache params so victim data doesn't linger.

Verdict: **CONFIRMED** only if the attacker-visible response contains a victim-unique marker from a session the attacker never used; otherwise **REJECTED**. Delete the lure page and state in the report whether cached artifacts expired or were purged.

## Handoff

- **cache-poisoning:** flip side — injecting content for victims; combine when key quirks and unkeyed reflections coexist.
- **host-header-attacks:** unkeyed Host can change cache keys or origin routing.
- **xss-deepdive:** a deception-cached page can also be poisoned into stored XSS.
- **bug-bounty-reporting:** include the 3-phase chain + victim marker proof + TTL.
