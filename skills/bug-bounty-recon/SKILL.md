---
name: bug-bounty-recon
description: "Hunting a bug bounty program: passive recon, surface mapping."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [recon, bug-bounty, crt.sh, wayback, surface]
    related_skills: [recon-passive, osint-deepdive, security-contact-discovery]
---

# Bug Bounty Recon

## Standing rules
- Recon in the user's casual register (Indonesian gw/lu ok), conclusion first, then evidence. Keep findings in a `redstorm_recon.md`-style notes file in the workspace so they survive sessions.
- Track the program's Scope table as a data field: tag every discovered asset `listed` / `unlisted` in notes so report coverage is explicit. Unlisted subdomains are still mapped — they are often where the bugs are.
- Passive recon first (crt.sh, DNS, OSINT, public pages); anything active waits until a registered test account exists. Never create accounts on the hunter's behalf — registration requires their real email/verification.
- Read the Excluded Submissions list before planning anything: a target with good headers/flags makes most surface-noise findings (missing headers, clickjacking, login CSRF, username enumeration, robots.txt, scanner output) automatically invalid. Aim at access control (IDOR across roles/objects), OAuth flows, rate-limited business logic, and file uploads.

## Procedure

> Every step below ends with a checkable criterion (*Check:*). Steps failing their check are recorded REJECTED with the raw output, never assumed.
1. **Fetch the program brief** — `web_extract` the program URL for scope, rewards, rules, excluded list. The default extract window can truncate mid-page and silently drop the Targets/scope tables — if the output lacks the scope table, re-fetch the same URL with a raised `char_limit` before planning anything. Note report-submission mechanics (platform, first-in-first-served) and account requirements. *Check:* step output saved to the verified-notes file.
2. **Certificate transparency** — `curl 'https://crt.sh/?q=%25.<domain>&output=json'` and dedupe `name_value`. Record subdomains; mark non-scope ones out of bounds. *Check:* step output saved to the verified-notes file.
3. **Probe the surface** — `curl -sI` for headers/tech, robots.txt, sitemap.xml, key paths (login/register/program pages). Batch alive-checks of subdomains in one loop with `-w '%{http_code} %{redirect_url}'`. `dig` may be absent in the workenv — resolve with `python3 -c "import socket; print(socket.gethostbyname(h))"` instead, and read SANs from the TLS cert (`ssl.getpeercert()`) for a free subdomain list (a wildcard cert like `*.domain` means every subdomain shares the CDN edge). *Check:* step output saved to the verified-notes file.
4. **Mine archived JavaScript (highest-yield passive step)** — once the CDX URL list exists (step 5), pick the target's own first-party JS files (`/javascripts/*.js`, app-authored ones, not vendored libs) and fetch each as `https://web.archive.org/web/<year>id_/<js-url>` **through web_extract**. Old app JS reveals: internal API route patterns (`/api/<id>/...`), hidden areas (admin dashboards, debug paths), upload-path conventions (usernames/folders in file names), websocket usage, and client-side logic that shows what the server trusts. Extract these as concrete test candidates for the authenticated phase. *Check:* step output saved to the verified-notes file.
5. **Mine LIVE frontend JS (do this before/independent of archive mining)** — open the site in the real browser, then collect bundle URLs with `performance.getEntriesByType('resource')` (navigate to a couple of page types: homepage, article, login) and download each bundle with `curl -s --compressed` (bundlers serve gzip; plain curl saves binary and grep finds nothing — check with `od -c | head` for `\037\213` gzip magic). Grep every bundle for `https?://` hosts, `/api/`-style paths, and config keys (`ServiceUrl`, `ApiDomain`, `{{tenant}}`). Config/bundle files leak: full endpoint maps, dev/staging gateway domains, feature flags, and token flows. Decode any JWT-looking cookie the site sets (base64url the header/payload segments of `set-cookie` values) — anonymous entitlement tokens often carry role/entitlement claims that are the top paywall-bypass candidate. *Check:* step output saved to the verified-notes file.
6. **Probe the mapped API paths** — probe ONE endpoint at a time, GET then POST with `{}`. An Express/Node `Cannot GET /path` 404 body means the router is live at that prefix — try other methods and required params rather than concluding the route is dead. The reliable way to learn the real request shape is to trigger the feature in the browser (e.g. load a paywalled article) and read the actual XHR from `performance.getEntriesByType('resource')` — blind guessing burns rounds and may look like scanning (many programs ban aggressive scanning; AWS-fronted targets will lock out the IP). *Check:* step output saved to the verified-notes file.
7. **OSINT** — web_search for the platform on disclose.io/bug-bounty-platforms lists, past Hall-of-Fame entries (they prove the target was findable-bug territory and reveal URL patterns), and email addresses. *Check:* step output saved to the verified-notes file.
8. **Save notes**, then hand the account-registration step to the user before any authenticated work. Some programs (no-account/API-scope-only, IoT device programs) never reach authenticated testing — read the brief for that gate before planning steps that assume it. *Check:* step output saved to the verified-notes file.

## CDN-fronted targets
- If plain `curl` to the site returns a tiny body (~50 bytes) or a bare redirect while the real page renders, that is CDN-level routing/bot handling, not an empty site — switch to the real browser instead of re-curling with more headers.

## Cloudflare-protected targets
- A managed challenge + Turnstile blocks both raw curl AND an automated headless browser; clicking the Turnstile checkbox in the browser does not reliably pass it — headless fingerprints get looped. Do not burn many rounds retrying.
- A third-party page-fetch service (web_extract) often passes where curl and the local browser fail — route content recon through it. Raw files (robots.txt, sitemap.xml) may still 403 from the fetcher; accept and move on.
- web.archive.org rate-limits the workenv's IP (429 on CDX and snapshots even with sleeps) — do NOT retry from curl; instead pass the CDX query or snapshot URL itself through web_extract, whose fetcher has a different IP. Keep the query broad (`url=<domain>&matchType=domain&collapse=urlkey`); the plain URL list returns every asset, so filter for .js/.json/api/admin/upload paths.
- Don't burn rounds on generic fetch proxies: r.jina.ai needs an API key (401), and allorigins/codetabs get 5xx through the target's own bot protection. If curl, the browser, and web_extract all fail for a path, note it and move to the next source — repeat attempts cost time and change nothing.
- web_extract passes content pages, but a target may still 403 its `/api/*` JSON endpoints from any server-side fetcher (bot rule keyed to API paths). Unauthenticated API probing on such targets must wait for the logged-in browser session — which is also the legitimate way to test.

## Handoff
- Scope confirmed + candidates gathered → `web-exploitation` (start with IDOR) and `api-hacking` for the API surface.
- Confirmed findings → `bug-bounty-reporting` for the write-up and severity negotiation.

## Scripts
- `scripts/surface_map.py` — probe a subdomain list (one per line): DNS resolve, https/http on common web ports, TCP check on ssh/ftp/mail/DB ports, tech hints from Server/X-Powered-By headers and body signatures. Writes findings CSV (host,kind,detail,status,tech). Usage: `python3 scripts/surface_map.py subs.txt -o findings.csv` (stdlib only, threaded; `-w` for worker count). Tested live against github.com and example.com.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session quoting raw tool output — tool-UI summaries don't count. *Check:* step output saved to the verified-notes file.
2. Negative control: a domain with no bounty program must yield an empty (not assumed) result. *Check:* step output saved to the verified-notes file.
3. Artifact check: re-run discovery after 60s — CDNs and archives update; stale results fake success. *Check:* step output saved to the verified-notes file.
4. Classify every asset CONFIRMED (evidence quoted) or REJECTED (reason quoted) and delete rejected from the report draft. *Check:* step output saved to the verified-notes file.
