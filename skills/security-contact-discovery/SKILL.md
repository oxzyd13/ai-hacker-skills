---
name: security-contact-discovery
description: "Find target security contacts: security.txt, CSIRT, abuse@ reporting"
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [recon, security.txt, csirt, reporting, contacts]
    related_skills: [bug-bounty-reporting, recon-passive, osint-deepdive, report-writing-mastery]
---

# Security Contact Discovery

Locate the target's official security-reporting channels: security.txt (RFC 9116), CSIRT/CERT teams, abuse@/security@ mailboxes, and vendor disclosure portals. Every confirmed finding gets a destination — a finding without a reporting route stalls at triage. This skill runs at recon time AND at report time.

## When to Use
- Starting engagement on a target: resolve the disclosure route before any finding exists.
- A finding is CONFIRMED and needs a destination (chain from bug-bounty-reporting or a no-program target).

## Procedure

1. **security.txt sweep.** Fetch `https://<domain>/.well-known/security.txt` and `https://<domain>/security.txt` per apex domain and each subdomain found in recon (multi-national orgs host one per country domain). Parse fields: `Contact:` (mailto/URL), `Policy:`, `Encryption:`, `Preferred-Languages:`, `CSAF:`. Validate the contact resolves (DNS + MX for mailto).
   *Check:* every security.txt found is saved raw; each Contact field's resolvability is verified (MX lookup or HTTP HEAD).

2. **CSIRT/CERT mapping.** Identify the target's national CSIRT (e.g. idCERT/BSSN for .id, NCSC, CISA for .gov/.us, CERT-EU) via the FIRST.org members directory and national CERT registries. If the target runs a PSIRT (product-security team, common for vendors: psirt@vendor.com, <vendor>.com/security), capture it. Vendor-specific portals (HackerOne/Bugcrowd/Syncrony program pages, intigriti) count as official channels too.
   *Check:* for the target's org, a named CSIRT/PSIRT entity exists in notes with a real contact URL — "could not find one" must be stated explicitly rather than assumed.

3. **Mailbox heuristics.** Probe standard aliases without sending: security@, abuse@, cert@, psirt@, soc@, vulnerability@ on the apex domain — verify existence via MX validation and, for abuse@, WHOIS abuse-contact field (registrar abuse contacts are an official channel by ICANN policy). Never email before a finding is classified CONFIRMED.
   *Check:* alias existence table with evidence source (WHOIS field, MX roundtrip).

4. **Build the reporting route card.** One entry per finding class: contact address, encryption key location (PGP from security.txt/Encryption field), disclosure policy URL, expected response SLA, language. Store in the verified-notes file as the reporting contract.
   *Check:* route card exists for every CONFIRMED finding; PGP key fetched and fingerprint recorded when Encryption is present.

5. **Route findings.** CONFIRMED findings go to the route card destination with the report per report-writing-mastery structure. If multiple channels (bug bounty program AND CSIRT), the program takes precedence; CSIRT is the fallback when no program covers the asset. Track sent-report state and follow up per the route card SLA — one polite follow-up after the SLA window, not spam.
   *Check:* each report has a send receipt/ticket ID recorded; SLA follow-up date noted.

## Pitfalls
- security.txt Contact pointing to a web form that requires login — capture the form URL, not just the field; the form may be the actual intake.
- National CSIRT ≠ the org's team: country CERTs accept reports about assets in their jurisdiction, but vendor PSIRT responds faster for product bugs.
- abuse@ is registrar-mandated but routed to hosting/abuse desks, not security engineering — wrong desk for code-level findings.
- Expired PGP keys on security.txt are common — verify the key's expiry and fetch the updated one before sending encrypted reports.
- Multi-tenant targets (SaaS) may host third-party assets on their domain — the contact for app.target.com may differ from target.com; resolve per subdomain.

## Verification (MANDATORY)
1. Reproduce from zero in a fresh session: re-run the sweep and re-derive the route card, quoting raw security.txt/WHOIS output — tool-UI summaries don't count.
2. Negative control: a domain known to have no security.txt (verify 404 on both well-known paths) must produce "no channel" — proves the check detects absence, not presence-by-assumption.
3. Artifact check: re-fetch security.txt after 60s and before actually sending a report — contacts rotate (staff leaving, program migrations); the route card is re-validated at send time.
4. Classify every contact CONFIRMED (resolvable, evidence quoted) or REJECTED (dead address, wrong desk) and delete rejected routes from the notes.

## Handoff
- Findings ready → `skills/report-writing-mastery` (report craft) then this skill's route card (destination).
- No reporting route found at all → `skills/bug-bounty-reporting` for the no-program disclosure workflow.
- Contact intel feeds org OSINT → `skills/osint-deepdive`.
