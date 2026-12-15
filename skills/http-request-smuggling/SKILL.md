---
name: http-request-smuggling
description: "HTTP request smuggling: CL.TE, TE.CL, TE.TE desync, H2 downgrade, cache poisoning, queue theft"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [smuggling, desync, cl-te, te-cl, te-te, http2, cache-poisoning, queue-theft]
    related_skills: [web-exploitation, api-hacking, bug-bounty-reporting]
---

# HTTP Request Smuggling

Exploit discrepancies between front-end and back-end HTTP parsers (Content-Length vs Transfer-Encoding handling) to desync a connection, then hijack the request queue or poison caches. Covers classic CL.TE/TE.CL/TE.TE, HTTP/2 desync and downgrade attacks, and escalation paths. Tools: Burp HTTP Request Smuggler extension, smuggler.py, raw netcat/Python sockets.

## When to Use

- Target has a front-end proxy/CDN/WAF (Cloudflare, Akamai, Varnish, nginx→app, load balancer) in front of a back-end server.
- Ambiguous headers accepted: both `Content-Length` and `Transfer-Encoding` present, or unusual casing/whitespace/duplicate TE headers get through.
- Response queuing, 404s on valid paths, timing anomalies, or mixed-up responses suggest an existing desync.
- HTTP/2 is supported at the edge but origin speaks HTTP/1.1 (downgrade path).

## Procedure

1. **Fingerprint the chain.** Send a normal request, capture exact back-end response headers and timing. Check `Server`, via headers, and whether duplicate CL/TE survive the front-end.
   *Check:* Raw response captured with `nc`/socket; note which ambiguous headers the front-end forwards vs strips.

2. **Timing-based detection (CL.TE / TE.CL).** Probe each direction:
   - CL.TE candidate: `Content-Length: 4` + `Transfer-Encoding: chunked`, body `X\r\n0\r\n\r\n` (smuggled partial prefix). If the pair delays ~5-10s, back-end awaits more body → front-end uses CL, back-end TE.
   - TE.CL candidate: chunked body with CL larger than real body; if it hangs, back-end waits for the missing CL bytes.
   Use the *differential* pair method (send benign probe then malicious probe; only the malicious one must stall) to kill false positives.
   *Check:* Second request on same connection stalls or returns the next victim's response; repeat 3-5× to rule out noise.

3. **Confirm with response interception.** Once direction is known, append a smuggled request and verify the *next* request (yours or a partner's) receives the smuggled path's response.
   *Check:* You send `GET /404check HTTP/1.1` smuggled; subsequent request returns the smuggled response → desync CONFIRMED.

4. **Test TE.TE variants.** Obfuscate TE so the two parsers disagree: `Transfer-Encoding: xchunked`, `Transfer-Encoding : chunked` (space before colon), `Transfer-Encoding: chunked\r\nTransfer-Encoding: x`, mixed case `CHUNKED`, `Transfer-Encoding: 0x`, header folding, CR-only line endings. Repeat step 2 timing probes per variant.
   *Check:* One obfuscation flips which parser honors TE; log the exact payload as the working desync primitive.

5. **HTTP/2 desync and downgrade.** If edge speaks H2: use Burp (Tab «HTTP/2» / Smuggler with `--h2`) to send `content-length: 0` + `transfer-encoding: chunked` pseudo/headers, or duplicate `content-length` pseudo-headers, smuggling `:path`/`:method` of an H2C-downgraded request. Test CRLF injection into header values (`\r\nX-Smuggle: 1`) for TE.CL downgrade at the proxy.
   *Check:* Smuggled H1 request executes against origin even though front-end only saw an H2 request.

6. **Escalate and weaponize.** Pick from Observe results:
   - **Cache poisoning:** smuggle a request whose response gets cached under the *victim's* URL key (e.g. smuggle `GET /poison` then let victim request `/` receive it; or front-end caches on original request while back-end answered the smuggled one).
   - **Request queue theft:** keep a desynced connection open, send a smuggled half-request (no final chunk / short CL), wait for another user's request to complete it, capture their response (session tokens, CSRF, cookies).
   - **Header auth bypass / origin reach:** smuggle requests to internal paths, admin panels, or upgrade smuggled requests to WebSocket (`Connection: upgrade`) or HTTP/2 to origin.
   *Check:* Poisoned cache serves manipulated content to unrelated requests; captured response contains another user's cookie or bearer token.

## Pitfalls

- **False positives from concurrency:** shared connections + load balancers cause natural delays. Always use the differential method and retry; single hit ≠ desync.
- **Connection pooling:** back-end pools mean your desync hits a random user, not your follow-up request. Use Burp Repeater on a pinned connection (`Connection: keep-alive`, set connection ID) and repeat attempts.
- **CL of 0 and empty bodies:** some stacks reject CL+TE silently (400) — that rejection itself is a fingerprint, not a failure.
- **Chunked body formatting:** sizes are hex; forgetting the trailing `\r\n\r\n` leaves the back-end hanging on benign probes too.
- **Cache poisoning requires matching cache key** — Vary headers, query strings, and per-user cache partitions defeat naive attempts; test the cache key first.
- Don't run queue theft against production auth endpoints blindly — captured requests disrupt real users and produce noisy logs.

## Verification (MANDATORY)

Reproduce from zero in a fresh session; do not trust cached Burp history.

1. **Reproduce:** Using a raw socket (Python `socket` or `nc`), send the confirmed desync payload by hand. Quote the raw bytes sent and the raw bytes received, e.g.:
   ```
   POST / HTTP/1.1
   Content-Length: 4
   Transfer-Encoding: chunked

   0

   GET /smuggled404 HTTP/1.1
   X: Y
   ```
   → next request returns `HTTP/1.1 404 Not Found` (raw output quoted in report).
2. **Negative control:** send the same request with only one unambiguous header (CL only, valid CL matching body). Expect normal, non-desynced behavior; if the "control" also desyncs, the primitive is invalid.
3. **Artifact check after 60s:** for cache poisoning, wait ≥60s and request the poisoned URL from a *different connection/client* (curl) to prove persistence and victim reachability. For queue theft, verify the captured token actually authenticates (e.g. replay it once against an innocuous endpoint).
4. **Classify:**
   - **CONFIRMED:** desync reproduced ≥3× from raw sockets, negative control clean, escalation artifact (poisoned cache / stolen valid token) verified.
   - **REJECTED:** only timing anomalies, no response interception, or negative control also desyncs → do not report as smuggling.

## Handoff

- Escalate smuggled RCE/SSRF/internal-admin reach to **rce-anything**.
- Cache poisoning chains: hand off to generic **web-exploitation** (no dedicated cache-poisoning skill exists yet).
- Report writing, severity framing, and bounty appeal: **bug-bounty-reporting**. Include the exact desync direction, the minimal raw payload, and CONFIRMED evidence.
