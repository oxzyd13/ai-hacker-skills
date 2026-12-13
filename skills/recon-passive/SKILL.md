---
name: recon-passive
description: "Passive recon and attack-surface mapping."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [recon, osint, bug-bounty, security]
    related_skills: [web-exploitation, infra-pentest]
---

# Passive Recon Skill

## When to Use
- Starting a bug bounty engagement or pentest.
- Mapping a target's attack surface before any active testing.


## Procedure
Run steps 1-4 in PARALLEL where possible (batch curl + fetcher + browser calls in one round) — recon speed comes from parallelism, not from pre-reading paperwork.
1. **Target set → go straight to work.** The target is the domain(s) given. Do NOT spend time hunting for or validating a program brief/scope doc first — it can be read later while recon already runs. If a brief URL is known, save it in notes as a link and move on. *Done = notes file started and recon commands already firing.*
2. **Certificate transparency.** `curl -s 'https://crt.sh/?q=%25.<domain>&output=json'`, dedupe `name_value`. Also extract SANs from the live TLS cert via Python `ssl.getpeercert()`. *Done = deduped subdomain list saved to notes.*
3. **Archive & live JS mining (highest yield).** Fetch first-party JS bundles from web.archive.org (`/web/<year>id_/<url>`) and from the live site via `performance.getEntriesByType('resource')`. Grep for `https?://` hosts, `/api/` paths, config keys (`ServiceUrl`, `ApiDomain`, `{{tenant}}`), JWT-like cookies. Decode any JWT set on anonymous visitors (base64url header/payload) — entitlement claims are top-value targets. *Done = concrete endpoint/parameter candidate list.*
4. **OSINT (target-focused).** `web_search` for the target's own footprint: tech stack (StackShare/job posts), past incidents/writeups mentioning the domain, employee emails/roles, leaked configs in public repos. No time wasted on bounty-platform lookups. *Done = links + pattern notes saved.*
5. **Notes file.** Maintain `recon_notes.md`: subdomains, endpoints, candidates, open questions. Every session appends, never overwrites. *Done = file exists and matches everything above.*

## Pitfalls
- Cloudflare/Turnstile: curl AND headless browser both fail on managed challenges. Route page fetches through a third-party fetcher (web_extract); give up after 2 rounds per path.
- web.archive.org 429s aggressively — never retry CDX from curl, use the fetcher.
- `dig` may be missing; use `python3 -c "import socket; print(socket.gethostbyname(h))"`.
- CDN-fronted sites may return ~50-byte bodies to curl — that's CDN routing, not an empty site.

## Verification (MANDATORY before reporting anything)
Every claim must pass this loop before it goes in the report:
1. Re-run the discovery command yourself in a fresh call; quote the raw output.
2. Cross-check with a second independent source (cert vs DNS vs archive) when possible.
3. Mark each claim in notes as `verified` (source + output quoted) or `unverified`. Only `verified` items may feed into active testing or reports.

## Handoff → exploitation phase
When recon produces a `verified` candidate list, hand off DIRECTLY — no gap, no re-planning:
- **Web app found** → load `web-exploitation`, feed it the endpoint/parameter candidates from JS mining. Start with IDOR/authz on every object ID found.
- **API endpoints found** → load `api-hacking`; JWTs/entitlement tokens found in step 3 are its first targets.
- **Mobile app is part of the target** → load `mobile-reversing` for the APK, whose output endpoints feed `api-hacking`.
- **Infra hosts/ports found** → load `infra-pentest` on the service table.
- **Cloud storage/URLs found** → load `cloud-sec` on the bucket candidates.
The verified-notes file IS the contract between phases: exploitation starts from it, never from scratch.
