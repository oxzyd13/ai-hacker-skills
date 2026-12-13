---
name: osint-deepdive
description: "Deep OSINT: people, domains, breach data correlation, social pivots."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [osint, reconnaissance, breach-data, shodan]
    related_skills: [recon-passive]
---

# OSINT Deep-Dive Skill

## When to Use
- Pre-engagement intelligence on a target org, domain investigation, or CTF OSINT challenges. (For investigating a single named person, `osint-person` skill may already cover it — check it first.)

## Domain & infra OSINT
1. **Passive DNS & history**: crt.sh (dedupe `name_value`), SecurityTrails/ViewDNS historical A-records, `web.archive.org` CDX via web_extract (rate-limited — never curl). Old DNS = forgotten assets = takeover candidates. *Done = asset list with first/last seen dates.*
2. **Subdomain takeover candidates**: for each dead subdomain (NXDOMAIN or dangling CNAME), fingerprint the dangling service (Azure `*.cloudapp.azure.com`, S3 `*.s3.amazonaws.com`, Heroku, GitHub pages). A takeover claim requires the exact vulnerable service fingerprint + a benign canary TXT/404 proof, never an actual page takeover.
3. **Shodan/Censys**: search org name, ASN, and `org:"<name>"` for exposed services, open databases, default creds banners, misconfigured management panels. Note ports/IPs for later (in-scope only).
4. **Email & people**: hunter.io patterns, LinkedIn structure (via web_search, not logged-in scraping), GitHub org members → their repos → secrets in commits (`web_search 'site:github.com <org> password'`), leaked `.env`/config in public repos. *Done = email-format hypothesis + repo/secret candidates.*
5. **Tech stack**: Wappalyzer-style checks via response headers, favicon hash (`mmh3` of `/favicon.ico` matched on Shodan `http.favicon.hash:`), known public paths. *Done = stack profile.*

## CTF-style OSINT (challenges)
- Image challenges: `exiftool` GPS/author first, reverse image search (Google Lens/Bing), decode steganography only after metadata is exhausted (`zsteg`, `steghide` with empty/derived password).
- Username challenges: check the name on the standard matrix (GitHub, X, Instagram, Reddit, keybase) via unauthenticated URL patterns; look for cross-posted photos to correlate location.
- Audio: view spectrogram (flag hidden in spectrogram is a classic), not just listening.

## Verification (MANDATORY)
1. Every OSINT claim carries its source URL + quoted snippet; no "I believe" — unsourced claims are deleted from notes.
2. Cross-check person identity claims with at least 2 independent artifacts (e.g. same username + same avatar hash on two platforms) before asserting "same person".
3. Re-verify any time-sensitive intel (DNS, Shodan) on the day it's used — records go stale within hours.
4. Tag `CONFIRMED` (source quoted) / `REJECTED` in `osint_notes.md`.

## Pitfalls
- web.archive.org rate-limits the workenv IP hard — route CDX and snapshots through web_extract, keep queries broad (`matchType=domain&collapse=urlkey`).
- Rate-limit your own probing: many OSINT APIs (hunter, SecurityTrails) need keys — check env vars before assuming 401 = service down.
- Cloudflare/managed-challenge pages block curl AND headless browser; web_extract usually passes — 2 attempts max per page.

## Handoff
- Asset list built → `recon-passive` for surface mapping, then its handoff chain.
- Exposed buckets/keys → `cloud-sec`. Repo secrets → verify liveness, then report.
