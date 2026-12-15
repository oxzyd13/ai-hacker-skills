---
name: waf-evasion-methodology
description: General WAF/IPS evasion methodology fingerprint, obfuscation, parser abuse
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
tags: [waf, evasion, fingerprinting, obfuscation, http, parser, cdn, security-testing]
related_skills: [web-exploitation, sqli-deepdive, xss-deepdive]
---

# WAF Evasion Methodology

Engine-agnostic playbook for fingerprinting a WAF and crafting payloads that pass it. Injection-specific payloads live in sqli-deepdive / xss-deepdive; this skill covers the layers around them.

## When to Use

- A request gets blocked (403/406/timeout/RST) by a middlebox you have not identified.
- You need to know which parser chain (WAF → app framework → backend) is mangling your payload.
- Testing whether a "blocked" signal is enforcement or just detection/logging.
- Writing payloads that must survive CDN/WAF normalization before reaching origin.

## Procedure

### 1. Fingerprint the WAF

- Send benign probes and diff responses: bogus path, malformed header, oversized request, and a known-naughty string (`<script>`, `' or 1=1--`, `../../etc/passwd`) in every parameter position.
- Read block-page artifacts: body text, tracking image/pixel, unique error IDs, cookie names, `Server`, `X-Powered-By`, custom headers (`X-WAF`, `CF-Ray`, `X-Sucuri-ID`, `wzws-*`). Compare against wafw00f/identYwaf signatures.
- *Check: classify the block behavior — 403 page (inspectable), connection drop/RST (blind), tarpit/delay (rate-based), or captcha/challenge (bot-mitigation tier). Each implies different evasion budget.*

### 2. Map the parser chain, not just the WAF

- Determine whether WAF and backend decode differently: send double URL-encoding (`%2527`), overlong UTF-8 (`%c0%a7` for `'`), null bytes (`%00`), and unicode lookalikes (`％27` fullwidth). Whichever layer normalizes first defines where your obfuscation must land.
- *Check: `/%252e%252e/` reaching the app = WAF decodes once, backend twice → use double-encoding as your base primitive.*

### 3. Apply obfuscation classes per parser context

- URL layer: percent-encoding case variation, double-encode, path confusion (`/;/`, `/./`, `//`, `%2f`), query-string splitting.
- Unicode/charset: overlong UTF-8, UTF-16/BOM switching, null-byte truncation for legacy parsers.
- Context rewriting: payload is re-crafted per sink — attribute context needs quote-breakout and entity tricks, tag context needs tag-name case/mutation (`<ScRiPt>`, `<svg/onload>`), script/JS context needs comment and newline injection. Never reuse one payload across contexts.
- *Check: decode your final payload the way the backend would ( CyberChef chain: URL-decode ×N → HTML-entity → unicode-normalize) and confirm the decoded form is still the intended injection.*

### 4. Abuse HTTP-layer divergence

- Chunked transfer-encoding (slow chunks split keywords across chunks), `Content-Length` + `Transfer-Encoding` conflicts, H2 lowercase/odd-case `:method`, header folding.
- Content-type switching: submit the same data as JSON vs XML vs multipart — different parsers accept different metacharacters; multipart boundary confusion (duplicate/conflicting boundaries) can desync WAF vs backend.
- Header ordering and duplication: duplicate headers where the WAF takes first and the backend takes last (or vice versa) — test both.
- *Check: confirm the backend actually received the desynced form (response echo, timing, or out-of-band callback), not just that the WAF passed it.*

### 5. Distinguish client-side filters from server-side WAF

- A block that appears without a round-trip (instant, no new request in proxy log, JS-rendered message) is client-side validation — bypass with the proxy/API directly, no obfuscation needed.
- *Check: view the request in your proxy history; if the attack request never left the browser, you were bypassing the UI, not the WAF.*

### 6. Detect logging-not-blocking (detect mode)

- Send escalating probes: clean → borderline → clearly malicious. If requests with obvious attack strings receive normal 200 responses while alerts/IDs appear in a header, cookie, or response delta, the WAF is in detection mode.
- *Check: repeat the same request verbatim 3× and compare status/body hash — consistent 200 with known-malicious content = detect-only monitoring, strong evidence for escalation and safe deeper testing.*

## Pitfalls

- Evading the block page, not the WAF: a 403 with pretty HTML may still be enforcement; a plain 500 may mean your payload broke the backend, not bypassed anything.
- One-shot payload testing: change one variable at a time or you cannot attribute success.
- Assuming encoding happens once: some stacks decode repeatedly (tomcat, PHP `$_GET` chains); test up to triple encoding.
- Forgetting caches: a bypass that works on cache-miss may be irrelevant once the CDN caches the benign version; force cache-bypass with random params.
- Trusting automation (wafw00f) without a manual block-page read — version drift makes signatures stale.
- Breaking the request so the WAF never sees it: some "bypasses" just cause a parse error upstream of the app; the sink is never reached.

## Verification (MANDATORY)

- **Fresh reproduce**: from a clean session (new proxy history, cleared cache), replay the full chain: baseline blocked request → evasion request → sink response showing the payload executed or reached the backend.
- **Negative control**: replay the original unobfuscated payload — it must still be blocked in the same session. If it now passes, the block was rate/session-based, not content-based; re-baseline.
- **60s artifact check**: wait 60 seconds and re-check for WAF-side side effects (new block page on follow-up requests, captcha, IP flag, alert header, ban). If enforcement kicks in delayed, the bypass is not stable — document the window.
- **Verdict**: CONFIRMED only if reproduced fresh, negative control holds, and the sink response proves backend processing of the payload. Otherwise REJECTED. Delete failed payload permutations from notes; keep only the confirmed minimal bypass chain.

## Handoff

- SQL injection contexts and per-DBMS payload trees: `sqli-deepdive`.
- XSS context-breaking and CSP interplay: `xss-deepdive`.
- Command execution once filters pass: `rce-anything`.
- Reporting the WAF bypass with impact framing: `bug-bounty-reporting`.
