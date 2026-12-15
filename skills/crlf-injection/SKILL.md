---
name: crlf-injection
description: CRLF injection: header injection, response splitting, log injection
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [crlf, header-injection, response-splitting, log-injection, http-smuggling, cache-poisoning]
    related_skills: [host-header-attacks, cache-poisoning, web-exploitation]
---

# CRLF Injection

CRLF injection exploits unfiltered carriage return (`%0d`, `\r`) and line feed (`%0a`, `\n`) characters accepted by an application and echoed into HTTP response headers, Set-Cookie attributes, redirect targets, or log files. One injected CRLF breaks out of the intended header/value/log-line context; a second starts attacker-controlled content — enabling header injection, full response splitting, cookie poisoning, and forged log lines that mislead log analysis and SIEM tooling.

## When to Use

- A URL parameter or redirect target is reflected into a `Location`, `Refresh`, or custom header (`X-Forwarded-*`, `Referer`-based redirects, `?next=`, `?url=`, `?returnTo=`).
- Any input is reflected into `Set-Cookie` values or attributes (domain, path, flags).
- Input is written to access logs, application logs, or a user-agent-derived log line (log poisoning / SIEM pollution).
- Testing behavior differences across nginx, Apache, and Node/Express backends, which sanitize CRLF differently.

## Procedure

1. **Map reflection points.** Crawl for parameters that redirect (`next`, `url`, `redirect`, `returnTo`, `goto`), set cookies, or appear in headers and logs. Send `%0d%0a` and raw `\r\n` variants and compare the raw HTTP response with `curl -i` or a raw socket, not just the browser.
   *Check:* Raw response shows an attacker-controlled header line, or the body contains attacker content separated from the legitimate body.

2. **Attempt header injection.** Inject `https://target.com/next=%0d%0aX-Injected: 1` into redirect parameters and reflection surfaces. Try encodings: `%0d%0a`, `%0a`, `\r\n`, `%250d%250a` (double-encoded), and unicode `\u010d\u010a` for languages that normalize to CRLF.
   *Check:* `curl -si` output contains `X-Injected: 1` in the response headers.

3. **Attempt response splitting.** Inject two full CRLF pairs to terminate the header block: `%0d%0a%0d%0aHTTP/1.1 200 OK%0d%0a...` or simply `%0d%0aContent-Length: 0%0d%0a%0d%0aHTTP/1.1 200 OK...`. If the backend treats the remainder as a second response, following requests get the attacker's body — inject `Set-Cookie` plus an XSS payload in the split body.
   *Check:* A second request (same session/proxy) receives the attacker's forged response or the injected `Set-Cookie`.

4. **Test cookie CRLF injection.** Inject `%0d%0aSet-Cookie: session=attacker; Path=/` into values that land in a `Set-Cookie` header, achieving session fixation: the victim's next request reuses the attacker-known session ID. Also inject extra attributes (`Domain=`, `HttpOnly` removal).
   *Check:* Response contains two `Set-Cookie` headers or the cookie value/attributes match the injected payload.

5. **Test log injection.** Inject `%0d%0a2026-01-01 INFO admin login from 10.0.0.1` into user-agent, username, or any logged field. Forged lines can fake audit trails, break log parsers, or plant strings later parsed by SIEM rules or consumed by log-based shells (`;` in shell-run logs).
   *Check:* Server logs (or response to a log-viewing endpoint) contain a forged line that a parser would treat as a separate, legitimate entry.

6. **Fingerprint server behavior.** Compare nginx (strips/hardens injected headers in some configs, passes through in others), Apache (historically strips CR, keeps LF variants), and Node/Express/Play (often blocks or encodes CRLF differently by version). Proxy through each server in front of the app if headers are sanitized at the edge.
   *Check:* The same payload yields different raw responses per server/version — record which accepts which encoding.

## Pitfalls

- Browsers and curl hide the difference between header injection and body injection; always read raw responses with `curl -si` or a socket client.
- Frameworks auto-encode or reject `\r\n` in some parameters but not others — test each parameter independently, and re-test after double URL-encoding.
- HTTP/2 and HTTP/1.1 differ: HTTP/2 headers are length-prefixed binary, so classic splitting often dies at the edge while the origin behind an h2c/h1 downgrade may still accept it.
- Cache layers (CDN, Varnish, Squid) may sanitize injected headers on the way in but still cache a poisoned response — injection succeeded but is invisible on direct requests.
- Multiple proxy hops can normalize `%0d%0a` before the app sees it; craft payloads that survive each hop (e.g. `%250d%250a` for one decoding layer).

## Verification (MANDATORY)

1. Reproduce from zero in a fresh session: re-run the full payload chain (inject → observe raw response → trigger split/forged behavior) and quote the raw `curl -i` / socket output verbatim in the report. Tool-UI summaries or browser screenshots alone do not count.
2. Negative control: send the same request with `%0d%0a` replaced by harmless text (`zzz`). The harmless request must produce a clean response — proving the effect comes from the CRLF, not the reflection.
3. Artifact check: re-run the artifact/receiver check (cached response, log line, fixed session cookie) after 60 seconds and after a fresh login/session — persistence must hold without the original request.
4. Classify every finding as CONFIRMED (raw output + persisted artifact reproduced) or REJECTED, and delete REJECTED findings from the report draft before handoff.

## Handoff

- If injected headers reach a cache, escalate to cache poisoning — see cache-poisoning.
- If the injection relied on redirect/host handling, pair findings with host-header-attacks.
- For broader exploitation chains and raw HTTP manipulation, hand off to web-exploitation.
- For reporting validated findings, see bug-bounty-reporting.
