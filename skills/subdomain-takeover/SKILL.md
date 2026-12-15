---
name: subdomain-takeover
description: "Dangling CNAME/subdomain takeover: dig, fingerprints, nuclei, proof"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [dns, recon, takeover, cname, cloud, bug-bounty]
    related_skills: [osint-deepdive, cloud-sec, bug-bounty-recon, bug-bounty-reporting]
---

# Subdomain Takeover

A subdomain takeover happens when a DNS record (usually CNAME) points to a decommissioned service that anyone can re-register — the attacker claims the hostname and serves content on the victim's domain. High impact: cookie scope, OAuth callback allowlists, CSP origins, email SPF/DMARC.

## When to Use
- Large attack surface recon produced many hostnames; checking which point at cloud services that no longer exist (dangling CNAME / orphaned A records / NS delegations).
- Works with output from subfinder, amass, crt.sh, bruteforce lists.

## Procedure

1. **Collect hostname inventory.** Merge subfinder/amass/crt.sh results into one list, resolve everything.
   *Check:* `dig +short CNAME <host>` per host; list of records pointing to a third-party service (`*.s3.amazonaws.com`, `*.herokuapp.com`, `*.cloudapp.azure.com`, `*.cloudfront.net`, `*.github.io`, `*.myshopify.com`, `*.fastly.net`, `*.zendesk.com`, `*.gitlab.io`).

2. **Detect dangling records.** A CNAME is dangling when the record resolves but the target service returns "unclaimed" — the resource was deleted. Cross-check: resolve the host AND its target with the same resolver; wildcard-resolving corporate DNS can fake this.
   *Check:* `curl -sI https://<host>` shows the provider's not-found page; compare against the fingerprint table below.

3. **Fingerprint per provider.**
   | Provider | Response signature |
   |---|---|
   | S3 | XML `NoSuchBucket` / `The specified bucket does not exist` |
   | Heroku | `No such app` / 404 herokuapp page |
   | Azure | 404 with `404 Web Site not found.` |
   | CloudFront | `Bad request` / `ERROR: The request could not be satisfied` |
   | GitHub Pages | `404 There isn't a GitHub Pages site here.` |
   | Shopify | `Sorry, this shop is currently unavailable` |
   | Fastly | `Fastly error: unknown domain:` |
   | Zendesk | `Help Center Closed` |
   *Check:* signature body string quoted verbatim in notes, not inferred from a 404 alone.

4. **Prove takeover per provider.** Register/claim the dangling resource with the exact name: create S3 bucket `name`, Heroku app `name`, Azure resource `name` matching the CNAME, GitHub repo `<user>.github.io` / `<repo>` page, claim Shopify/Fastly domain where supported. Re-deploy after DNS TTL passes.
   *Check:* `curl https://<host>` returns YOUR content; screenshot + raw output as evidence.

5. **Automation pass.** `nuclei -l subs.txt -t takeovers/ -severity info,medium,high` (projectdiscovery takeover templates) covers ~30 providers; every template hit still needs manual verification (step 4) — templates match fingerprints, not actual claimability.
   *Check:* each nuclei "takeover" candidate confirmed or rejected by an actual claim attempt.

6. **Record DNS variants.** Check NS delegation takeovers (expired nameserver hosts on Namecheap/etc.), A-record takeovers (EC2 EIP rotation), MX takeovers (mail capture on the domain). Note wildcard-cert limitations: the subdomain may sit under `*.victim.com` SAN — cookie scoping still applies to the parent.
   *Check:* DNS rebinding note: a claimed subdomain can serve content from victim-origin, test DNS rebinding consequences (browser SameSite, CORS origin reflection) with an explicit allowlist check.

## Pitfalls
- 404 ≠ takeover. Only a claimable resource proves it; many 404s are internal app pages.
- S3 buckets are regional — a `NoSuchBucket` for `bucket.s3.amazonaws.com` may still exist in another region; verify with the region endpoint.
- CloudFront distributions with `Origin` set to an existing domain return Bad Request but are NOT claimable by you.
- CNAME record removed but A record cached / CDN cache may show stale content for hours (TTL artifact check below).
- Azure requires the exact `custom domain` mapping, not just a matching cloudapp name.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: quote raw `dig` + `curl` output for the dangling record and the takeover claim.
2. Negative control: run the same check against a subdomain with a healthy/claimed service — the fingerprint check must return "not vulnerable", not a false positive.
3. Artifact check after 60s: re-`curl` the claimed subdomain (DNS TTL / CDN cache can show stale victim content) — re-login and confirm your content persists.
4. Classify every finding CONFIRMED (raw evidence quoted) or REJECTED (reason), and delete rejected items from the report draft before handoff.

## Handoff
- Findings feed `cloud-sec` for the specific provider's claim mechanics.
- Recon phase output pairs with `osint-deepdive` / `bug-bounty-recon` for hostname inventory.
- Confirmed takeover → `bug-bounty-reporting` for severity framing (cookie scope, OAuth callback, CSP origins as impact).

## Scripts
### scripts/dangling_check.py
Bulk dangling-CNAME / takeover-candidate checker (python3, stdlib only).

- Usage: `python3 dangling_check.py sub1.com sub2.com ...` or `cat subs.txt | python3 dangling_check.py`.
- Resolves each host via `socket.gethostbyname_ex` (CNAME chain walk, max 10 hops), then issues HTTP GET (urllib, https then http fallback, 10s timeout) against the host and its final CNAME target.
- Fingerprint table (body match): S3 `NoSuchBucket`, Heroku `No such app`, Azure `404 Web Site not found`, CloudFront `ERROR: The request could not be satisfied`, GitHub Pages `There isn't a GitHub Pages site here`, Shopify `Sorry, this shop is currently unavailable`, Fastly `Fastly error: unknown domain`, Zendesk `Help Center Closed` / `this help center no longer exists`.
- S3 header-aware: `Server: AmazonS3` + `NoSuchBucket` in body → match; `Server: AmazonS3` + `AccessDenied` → NO-DANGLING (bucket may exist as private; not a body signature).
- Output per host: `[TAKEOVER-CANDIDATE]` (with provider name, status code, matching signature text), `[NO-DANGLING]` (no fingerprint match), or `[DANGLING-NXDOMAIN]` (DNS/HTTP resolution failure — graceful, no crash).
- Verified: negative control `github.com` → NO-DANGLING (HTTP 200, no fingerprint match); `nonexistent.example.invalid` → DANGLING-NXDOMAIN; nonexistent S3 bucket endpoint → NO-DANGLING (AWS now returns AccessDenied, not NoSuchBucket, for anonymous GETs).
