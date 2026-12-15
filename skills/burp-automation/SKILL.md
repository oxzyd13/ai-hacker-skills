---
name: burp-automation
description: "Burp Suite Pro workflows, extensions, Intruder, macros; mitmproxy scripts."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [burp, mitmproxy, proxy, automation]
    related_skills: [web-exploitation, api-hacking]
---

# Burp Automation Skill

## When to Use
- Proxying and automating manual web/API testing through Burp Suite Pro (or mitmproxy when Burp is unavailable), after recon produced candidate endpoints worth deep manual testing.

## Burp workflow
1. **Project setup**: new project + config with upstream proxy if needed; add the target to Scope (target > scope) so passive scanner noise stays relevant. Turn on "Add items to scope" from proxy history prompt. *Done = scope list set.*
2. **Proxy history triage**: walk the app in the browser, then filter history by file type (`css|js|png` out) and by parameters (filter "has params"). Unique requests get annotated and queued for Repeater. *Done = Repeater tab list with intent labels.*
3. **Repeater discipline**: one test intent per tab (rename tabs — "idor-123-to-124", "sqli-orderby"). Always copy the raw request to notes before modifying, so the baseline is reproducible. *Done = baseline + modified pair per test.*
4. **Intruder (targeted, not spray)**: use Sniper for single-param payload sets (ID ranges, payload lists), Pitchfork for paired positions. Add payload processing (match/replace prefix) instead of hand-editing lists. Grep-extract a response marker (e.g. account email) as the attack's diff column. *Check = attack table shows the marker appearing in the wrong context.*
5. **Match/Replace rules** (proxy > options): auto-strip security headers (CSP, HSTS) during testing, auto-append test markers, or normalize tokens — but log every active rule; a forgotten match/replace poisons later findings.
6. **Macros + session handling**: record a macro that re-fetches a fresh token, chain it in a session handling rule for requests where the token expires mid-test. *Check = a 20-minute idle Repeater tab still replays successfully.*
7. **Extensions worth having**: Logger++ (search all logged traffic), Autorize (IDOR automation: replay every request as a low-priv user and diff), Turbo Intruder (fast scripted attacks via Python), JWT Editor (forge/retoken), Param Miner (discover hidden params via guessing, wordlist-driven).
   - Autorize results need manual review: identical-length responses can still differ in content — enable the diff check, not just status-code compare.
8. **Scanner use**: active scan ONLY the endpoints you already vetted manually; unvetted active scans on large apps produce noise and burn time — triage findings, every scanner finding re-proven by hand (see Verification).

## mitmproxy fallback / scripting
- `mitmproxy -p 8080` + browser proxy config, cert install from `mitm.it`.
- Scripted automation: `mitmdump -s script.py` with an `http_connect`/`response` hook — e.g. auto-log all requests matching `/api/` with bodies to a file, or rewrite responses (strip headers, inject canaries). Python API: `ctx.log`, `flow.request/flow.response`.
- *Done = script runs, `ctx.log` output quoted.*

## Verification (MANDATORY)
1. Every Burp-derived finding re-proven with a raw standalone `curl` reproduction (same request, quoted output) — Burp UI state is not evidence.
2. Match/Replace and session rules OFF (or documented) when final evidence is captured: a finding that only exists while a rewrite rule is active is a rule artifact, not a bug.
3. Intruder/Autorize hits get a manual single-request confirmation (one request, one response, quoted) before classification.
4. Tag `CONFIRMED` (curl repro quoted) / `REJECTED` (reason) in notes.

## Pitfalls
- Java TLS issues on some setups: point Burp at a matching JRE, or JVM args `-Djsse.enableSNIExtension=false` when SNI causes handshake failures.
- Embedded devices/mobile apps with pinning: use the `mobile-reversing` bypass flow first; Burp alone won't see the traffic.
- Turbo Intruder at full speed looks exactly like an attack on the wire — use modest concurrency and one connection when testing real programs.
- Burp's built-in scanner flags "issues" that are informational (headers, cookie flags) — triage against the program's excluded list before writing anything up.

## Handoff
- Burp findings on APIs → `skills/api-hacking` for deeper logic testing.
- Auth issues surfaced via Autorize → `skills/auth-bypass`.
- Report → `skills/bug-bounty-reporting`.
