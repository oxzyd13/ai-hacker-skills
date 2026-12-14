---
name: ssrf-cloud-deepdive
description: "Deep SSRF: cloud metadata (169.254.169.254), filter bypass, RCE chaining"
version: 0.2.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [security, web, cloud, ssrf]
    related_skills: [web-exploitation, cloud-sec, api-hacking]
---

# SSRF & Cloud Metadata Deepdive

Advanced SSRF playbook: cloud metadata endpoints (169.254.169.254, metadata.google.internal), filter bypass, and chaining SSRF into RCE / data exfiltration. Extends the SSRF section of web-exploitation — use when recon found URL-fetching features (webhooks, importers, PDF generators, avatar fetch, preview bots) or when cloud-sec surfaced metadata-access hints.

## When to Use
- Any server-side URL fetch primitive; IAM-cred targets on AWS/GCP/Azure/DigitalOcean/Alibaba metadata services.

## Procedure
1. **Enumerate fetch primitives.** Grep JS/parameters for `url=`, `host=`, `path=`, `callback=`, `webhook`, `import`, `render`, `proxy`. Test each with a DNS/HTTP callback (Burp Collaborator, webhooks.site, oast.fun).
   Check: at least one primitive confirmed server-side (callback hit shows server IP, not yours).
2. **Read cloud metadata.** Probe per-provider:
   - AWS: `http://169.254.169.254/latest/meta-data/` and `/latest/meta-data/iam/security-credentials/`; IMDSv2 needs header `X-aws-ec2-metadata-token` from a PUT to `/latest/api/token` — replay that PUT via the SSRF.
   - GCP: `http://metadata.google.internal/computeMetadata/v1/` with header `Metadata-Flavor: Google` (headers often pass filters that block IPs).
   - Azure: `http://169.254.169.254/metadata/instance?api-version=2021-02-01` with header `Metadata: true`.
   - DigitalOcean/Alibaba: `169.254.169.254` paths `v1/` and `latest/meta-data/`.
   Check: response contains instance data or an access token (quote it).
3. **Bypass filters** (apply in order until one lands): decimal/hex/octal/shortened IP (`2852039166`), DNS rebinding (rebind domain → metadata IP), redirect chain (your 302 → 169.254.169.254; many parsers follow redirects), URL parsing quirks (`http://1.1.1.1&@169.254.169.254/`, `http://169.254.169.254@1.1.1.1`, `http://169.254.169.254#@evil`), IPv6 `[::ffff:169.254.169.254]`, `0.0.0.0`, `0169.254.0169.0254`, DNS pinning via 302, `gopher://` for full request control, case/header tricks for header-gated metadata.
   Check: one bypass documented with raw request + response pair.
4. **Escalate token → real impact.** With cloud creds: enumerate via CLI/SDK (`aws sts get-caller-identity`, then list S3, read secrets), or hit internal-only services (127.0.0.1 admin panels, `http://localhost:8500` Consul, Redis on 6379 via gopher to set keys / write webroot = RCE).
   Check: impact is concrete (an object read, an internal page, or code exec) — "reached metadata" alone is info-level.
5. **Exfiltrate.** Stage data out through the SSRF itself (POST body via gopher/http) or the found token's API calls; log every request.
   Check: exfil path demonstrated once end-to-end, then flagged for rotation/containment note in the report.

## Pitfalls
- IMDSv2: sending only GET fails silently; the token PUT must be SSRF'd first.
- GCP metadata requires the exact header `Metadata-Flavor: Google`; `X-google-metadata` doesn't work.
- A blocked 169.254.169.254 doesn't mean dead — localhost and RFC1918 internal targets usually survive the same filter.
- Some parsers resolve DNS then pin the IP; redirects fail there, rebinding still works.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session; quote raw requests/responses (not tool-UI summaries) for the fetch primitive, bypass, and impact.
2. Negative control: run the same probe against an endpoint that does NOT fetch URLs — it must return no callback hit; verify the callback infrastructure itself is live.
3. Artifact check: re-fetch the metadata/token after 60s (tokens are short-lived and may look valid in cache); re-auth any cloud session before trusting enumeration output.
4. Classify each finding CONFIRMED (evidence quoted) or REJECTED (reason: e.g. response was the app's own error page, callback was client-side only). Delete rejected items from the report draft.

## Handoff
Creds/objects found → `cloud-sec`. Internal service foothold → `network-pivot`. Write the impact chain into `bug-bounty-reporting` format.
